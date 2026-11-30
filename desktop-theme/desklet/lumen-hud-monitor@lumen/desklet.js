// Lumen HUD Monitor: a HUD-style system readout for the Cinnamon desktop.
//
// Everything is drawn with cairo into one St.DrawingArea, which is repainted
// once per update (every 2 s by default). There are no St box-shadows or
// Clutter animations, so between updates it costs nothing. Data comes from
// /proc and /sys, read synchronously: they are kernel files and answer at once.

const Gio = imports.gi.Gio;
const GLib = imports.gi.GLib;
const Pango = imports.gi.Pango;
const PangoCairo = imports.gi.PangoCairo;
const St = imports.gi.St;
const Cairo = imports.cairo;
const Desklet = imports.ui.desklet;
const Settings = imports.ui.settings;

const HISTORY = 60;          // samples kept for the graphs
const W = 300;               // panel width at size 1.0
const PAD = 16;              // inner side padding
const MARGIN = 5;            // room around the panel for the glow
const DISK_EVERY_US = 15e6;  // disk usage changes slowly: check every 15 s

// Sections, top to bottom: [setting, height]
const SECTIONS = [
    ["header", 34],
    ["show_clock", 62],
    ["show_gauges", 112],
    ["show_graphs", 128],
    ["show_footer", 38],
];
const BOTTOM = 6;

// Lumen HUD palette (see CLAUDE.md). The accent comes from the settings.
const C = {
    panel: [6, 13, 20],
    panel2: [11, 22, 34],
    border: [0x16, 0x32, 0x46],
    frame: [0x2b, 0x55, 0x68],
    text: [0xd4, 0xf1, 0xfb],
    dim: [0x7f, 0xa9, 0xb8],
    warn: [0xff, 0xb0, 0x20],
    err: [0xff, 0x4d, 0x5e],
    violet: [0xb9, 0x8a, 0xff],
};

const decoder = new TextDecoder();

function readText(path) {
    try {
        let [ok, data] = GLib.file_get_contents(path);
        return ok ? decoder.decode(data) : null;
    } catch (e) {
        return null;
    }
}

function readNumber(path) {
    let t = readText(path);
    let n = t === null ? NaN : parseFloat(t);
    return isNaN(n) ? null : n;
}

function listDir(path) {
    let names = [];
    try {
        let en = Gio.File.new_for_path(path).enumerate_children("standard::name", Gio.FileQueryInfoFlags.NONE, null);
        let info;
        while ((info = en.next_file(null)) !== null) names.push(info.get_name());
        en.close(null);
    } catch (e) { /* missing folder: nothing to list */ }
    return names.sort();
}

// "rgb(0,200,240)", "rgba(...)" or "#00c8f0" -> [r, g, b]
function parseColor(s) {
    let m = /rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/.exec(s || "");
    if (m) return [+m[1], +m[2], +m[3]];
    m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})/i.exec(s || "");
    if (m) return [parseInt(m[1], 16), parseInt(m[2], 16), parseInt(m[3], 16)];
    return [0, 200, 240];
}

function mix(a, b, k) {
    return a.map((v, i) => Math.round(v + (b[i] - v) * k));
}

function fmtRate(bps) {
    if (bps < 1000) return `${Math.round(bps)} B/s`;
    if (bps < 1e6) return `${(bps / 1e3).toFixed(bps < 1e4 ? 1 : 0)} kB/s`;
    if (bps < 1e9) return `${(bps / 1e6).toFixed(bps < 1e7 ? 1 : 0)} MB/s`;
    return `${(bps / 1e9).toFixed(1)} GB/s`;
}

function fmtSize(bytes) {
    let g = bytes / 1024 ** 3;
    if (g >= 1000) return `${(g / 1024).toFixed(1)}T`;
    return `${g.toFixed(g < 10 ? 1 : 0)}G`;
}

function fmtUptime(sec) {
    let d = Math.floor(sec / 86400), h = Math.floor(sec % 86400 / 3600), m = Math.floor(sec % 3600 / 60);
    if (d > 0) return `${d}D ${String(h).padStart(2, "0")}H`;
    return `${h}H ${String(m).padStart(2, "0")}M`;
}

function pushHistory(arr, v) {
    arr.push(v);
    if (arr.length > HISTORY) arr.shift();
}

// CPU temperature: the first hwmon that is a known CPU driver, else the
// x86_pkg_temp thermal zone. Returns a path to a millidegree file, or null.
function findTempSensor() {
    const CPU_DRIVERS = ["coretemp", "k10temp", "zenpower", "cpu_thermal", "acpitz"];
    let found = {};
    for (let h of listDir("/sys/class/hwmon")) {
        let name = (readText(`/sys/class/hwmon/${h}/name`) || "").trim();
        if (CPU_DRIVERS.includes(name) && !found[name]) {
            let p = `/sys/class/hwmon/${h}/temp1_input`;
            if (readNumber(p) !== null) found[name] = p;
        }
    }
    for (let n of CPU_DRIVERS) if (found[n] && n !== "acpitz") return found[n];
    for (let z of listDir("/sys/class/thermal")) {
        if (!z.startsWith("thermal_zone")) continue;
        if ((readText(`/sys/class/thermal/${z}/type`) || "").trim() === "x86_pkg_temp")
            return `/sys/class/thermal/${z}/temp`;
    }
    return found.acpitz || null;
}

function findBattery() {
    for (let p of listDir("/sys/class/power_supply")) {
        let base = `/sys/class/power_supply/${p}`;
        if ((readText(`${base}/type`) || "").trim() === "Battery" && readNumber(`${base}/capacity`) !== null
            && (readText(`${base}/scope`) || "System").trim() === "System")
            return base;
    }
    return null;
}

class LumenHudMonitor extends Desklet.Desklet {
    constructor(metadata, deskletId) {
        super(metadata, deskletId);
        this.setHeader("Lumen HUD Monitor");

        this.cpu = 0; this.mem = 0; this.memUsed = 0; this.memTotal = 0;
        this.disk = null; this.diskFree = 0;
        this.rx = 0; this.tx = 0;
        this.temp = null; this.battery = null; this.charging = false;
        this.uptime = 0; this.load = 0;
        this.cpuHist = []; this.rxHist = []; this.txHist = [];
        this._prevCpu = null; this._prevNet = null; this._lastDisk = 0;
        this._physical = new Map();
        this._ticks = 0;
        this.cores = (readText("/proc/cpuinfo") || "").split("\n").filter(l => l.startsWith("processor")).length;
        this.host = GLib.get_host_name();
        this._tempPath = findTempSensor();
        this._batteryPath = findBattery();

        this.settings = new Settings.DeskletSettings(this, metadata.uuid, deskletId);
        for (let key of ["scale", "bg-opacity", "accent", "font",
                         "show-clock", "show-gauges", "show-graphs", "show-footer",
                         "interval", "disk-path"])
            this.settings.bind(key, key.replace(/-/g, "_"), () => this._onSettingsChanged(key));

        this._iface = new Gio.Settings({ schema_id: "org.cinnamon.desktop.interface" });
        this._ifaceId = this._iface.connect("changed::clock-use-24h", () => this._area.queue_repaint());

        this._area = new St.DrawingArea({ reactive: false });
        this._area.connect("repaint", (area) => {
            try {
                this._paint(area);
            } catch (e) {
                global.logError(`lumen-hud-monitor: ${e}\n${e.stack}`);
            }
        });
        this.setContent(this._area);
        this._onSettingsChanged();
    }

    on_desklet_added_to_desktop() {
        this._sample();
        this._startTimer();
    }

    on_desklet_removed() {
        this._stopTimer();
        if (this._ifaceId) this._iface.disconnect(this._ifaceId);
        this._ifaceId = 0;
        this.settings.finalize();
    }

    // ---------- settings and timer ----------

    _onSettingsChanged(key) {
        this.accentRGB = parseColor(this.accent);
        this.brightRGB = mix(this.accentRGB, [255, 255, 255], 0.3);
        let fd = Pango.FontDescription.from_string(this.font || "Ubuntu 10");
        this.family = fd.get_family() || "Ubuntu";

        this.u = this.scale * (global.ui_scale || 1);
        this.panelH = SECTIONS.reduce((h, [k, sh]) => h + (k === "header" || this[k] ? sh : 0), 0) + BOTTOM;
        this._area.set_size(Math.ceil((W + 2 * MARGIN) * this.u), Math.ceil((this.panelH + 2 * MARGIN) * this.u));

        if (key === "interval" && this._timerId) { this._stopTimer(); this._startTimer(); }
        if (key === "disk-path") { this._lastDisk = 0; this._sample(); }
        this._area.queue_repaint();
    }

    _startTimer() {
        if (this._timerId) return;
        this._timerId = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, Math.max(1, this.interval), () => {
            this._sample();
            this._area.queue_repaint();
            return GLib.SOURCE_CONTINUE;
        });
    }

    _stopTimer() {
        if (this._timerId) GLib.source_remove(this._timerId);
        this._timerId = 0;
    }

    // ---------- data ----------

    _isPhysical(name) {
        // Real network cards have a "device" link; lo, docker, bridges, VPNs don't.
        // (VPN traffic also goes through a real card, so it would count twice.)
        if (!this._physical.has(name))
            this._physical.set(name, GLib.file_test(`/sys/class/net/${name}/device`, GLib.FileTest.EXISTS));
        return this._physical.get(name);
    }

    _sample() {
        this._ticks++;
        let now = GLib.get_monotonic_time();

        // CPU: share of non-idle time since the last sample (first line of /proc/stat).
        let stat = readText("/proc/stat");
        if (stat) {
            let f = stat.slice(0, stat.indexOf("\n")).trim().split(/\s+/).slice(1, 9).map(Number);
            let idle = f[3] + (f[4] || 0), total = f.reduce((a, b) => a + b, 0);
            if (this._prevCpu) {
                let dt = total - this._prevCpu.total, di = idle - this._prevCpu.idle;
                if (dt > 0) this.cpu = Math.min(1, Math.max(0, 1 - di / dt));
                pushHistory(this.cpuHist, this.cpu);
            }
            this._prevCpu = { total, idle };
        }

        // Memory: what's not available counts as used (like the System Monitor).
        let mi = readText("/proc/meminfo");
        if (mi) {
            let get = (k) => { let m = new RegExp(`^${k}:\\s+(\\d+)`, "m").exec(mi); return m ? +m[1] * 1024 : 0; };
            this.memTotal = get("MemTotal");
            this.memUsed = this.memTotal - get("MemAvailable");
            this.mem = this.memTotal ? this.memUsed / this.memTotal : 0;
        }

        // Network: bytes per second over all physical interfaces.
        let nd = readText("/proc/net/dev");
        if (nd) {
            let rx = 0, tx = 0;
            for (let line of nd.split("\n").slice(2)) {
                let i = line.indexOf(":");
                if (i < 0) continue;
                let name = line.slice(0, i).trim();
                if (!this._isPhysical(name)) continue;
                let v = line.slice(i + 1).trim().split(/\s+/).map(Number);
                rx += v[0]; tx += v[8];
            }
            if (this._prevNet) {
                let secs = (now - this._prevNet.t) / 1e6;
                if (secs > 0) {
                    // A card that disappears makes the totals drop: count that as 0, not negative.
                    this.rx = Math.max(0, rx - this._prevNet.rx) / secs;
                    this.tx = Math.max(0, tx - this._prevNet.tx) / secs;
                }
                pushHistory(this.rxHist, this.rx);
                pushHistory(this.txHist, this.tx);
            }
            this._prevNet = { rx, tx, t: now };
        }

        if (!this._lastDisk || now - this._lastDisk > DISK_EVERY_US) {
            this._lastDisk = now;
            try {
                let info = Gio.File.new_for_path(this.disk_path || "/")
                    .query_filesystem_info("filesystem::size,filesystem::free", null);
                let size = info.get_attribute_uint64("filesystem::size");
                this.diskFree = info.get_attribute_uint64("filesystem::free");
                this.disk = size ? 1 - this.diskFree / size : null;
            } catch (e) {
                this.disk = null;
            }
        }

        let t = this._tempPath ? readNumber(this._tempPath) : null;
        this.temp = t === null ? null : t / 1000;

        if (this._batteryPath) {
            this.battery = readNumber(`${this._batteryPath}/capacity`);
            let st = (readText(`${this._batteryPath}/status`) || "").trim();
            this.charging = st === "Charging" || st === "Full";
        }

        this.uptime = parseFloat(readText("/proc/uptime") || "0");
        this.load = parseFloat(readText("/proc/loadavg") || "0");
    }

    // ---------- drawing helpers ----------

    _rgba(cr, c, a = 1) {
        cr.setSourceRGBA(c[0] / 255, c[1] / 255, c[2] / 255, a);
    }

    // Draw text with its baseline at y. align: "left" | "center" | "right".
    // spacing is extra space between letters in px (Pango wants 1024ths of a point).
    // Returns the text's width.
    _text(cr, str, x, y, { size = 10, color = C.text, alpha = 1, weight = "normal",
                           align = "left", spacing = 0, markup = null, measure = false } = {}) {
        let layout = PangoCairo.create_layout(cr);
        let fd = Pango.FontDescription.from_string(this.family);
        fd.set_absolute_size(size * Pango.SCALE);
        layout.set_font_description(fd);
        let body = markup !== null ? markup : GLib.markup_escape_text(str, -1);
        layout.set_markup(`<span font_weight="${weight}" letter_spacing="${Math.round(spacing * 1024 * 0.75)}"` +
                          ` font_features="tnum=1">${body}</span>`, -1);
        let [, logical] = layout.get_pixel_extents();
        // Letter spacing also adds space after the last letter; leave it out of the width.
        let w = logical.width - spacing;
        if (measure) return w;
        let ox = align === "center" ? -w / 2 : align === "right" ? -w : 0;
        cr.moveTo(x + ox, y - layout.get_baseline() / Pango.SCALE);
        this._rgba(cr, color, alpha);
        PangoCairo.show_layout(cr, layout);
        cr.newPath();
        return w;
    }

    // A line with a soft glow under it.
    _glowLine(cr, pts, color, width = 1.5) {
        for (let [w, a] of [[width + 5, 0.12], [width + 2, 0.25], [width, 1]]) {
            cr.setLineWidth(w);
            this._rgba(cr, color, a);
            cr.moveTo(pts[0][0], pts[0][1]);
            for (let p of pts.slice(1)) cr.lineTo(p[0], p[1]);
            cr.stroke();
        }
    }

    _levelColor(v) {
        return v >= 0.9 ? C.err : v >= 0.75 ? C.warn : this.accentRGB;
    }

    _divider(cr, y) {
        cr.setLineWidth(1);
        this._rgba(cr, C.border, 0.9);
        cr.moveTo(PAD, y + 0.5); cr.lineTo(W - PAD, y + 0.5); cr.stroke();
        this._rgba(cr, this.accentRGB, 0.8);
        cr.moveTo(PAD, y + 0.5); cr.lineTo(PAD + 28, y + 0.5); cr.stroke();
    }

    // ---------- painting ----------

    _paint(area) {
        let cr = area.get_context();
        cr.scale(this.u, this.u);
        cr.translate(MARGIN, MARGIN);
        this._drawPanel(cr);

        let y = 0;
        for (let [key, h] of SECTIONS) {
            if (key !== "header" && !this[key]) continue;
            cr.save();
            cr.translate(0, y);
            if (key === "header") this._drawHeader(cr);
            else if (key === "show_clock") this._drawClock(cr);
            else if (key === "show_gauges") this._drawGauges(cr);
            else if (key === "show_graphs") this._drawGraphs(cr);
            else if (key === "show_footer") this._drawFooter(cr);
            cr.restore();
            y += h;
        }
        cr.$dispose();
    }

    _drawPanel(cr) {
        let w = W, h = this.panelH, c = 14;
        let outline = () => {
            cr.moveTo(c, 0.5); cr.lineTo(w - 0.5, 0.5); cr.lineTo(w - 0.5, h - c);
            cr.lineTo(w - c, h - 0.5); cr.lineTo(0.5, h - 0.5); cr.lineTo(0.5, c); cr.closePath();
        };

        // Fill: panel colour, a little lighter at the top.
        let g = new Cairo.LinearGradient(0, 0, 0, h);
        g.addColorStopRGBA(0, C.panel2[0] / 255, C.panel2[1] / 255, C.panel2[2] / 255, this.bg_opacity);
        g.addColorStopRGBA(1, C.panel[0] / 255, C.panel[1] / 255, C.panel[2] / 255, this.bg_opacity);
        outline();
        cr.setSource(g);
        cr.fill();

        // Faint accent haze along the top edge.
        let a = this.accentRGB;
        let haze = new Cairo.LinearGradient(0, 0, 0, 40);
        haze.addColorStopRGBA(0, a[0] / 255, a[1] / 255, a[2] / 255, 0.08);
        haze.addColorStopRGBA(1, a[0] / 255, a[1] / 255, a[2] / 255, 0);
        outline();
        cr.setSource(haze);
        cr.fill();

        // Frame line.
        cr.setLineWidth(1);
        this._rgba(cr, C.frame, 0.85);
        outline();
        cr.stroke();

        // Bright brackets on the two cut corners.
        this._glowLine(cr, [[0.5, c + 26], [0.5, c], [c, 0.5], [c + 40, 0.5]], this.brightRGB);
        this._glowLine(cr, [[w - 0.5, h - c - 26], [w - 0.5, h - c], [w - c, h - 0.5], [w - c - 40, h - 0.5]], this.brightRGB);

        // Small square corner marks on the other two corners.
        this._rgba(cr, a, 0.9);
        cr.setLineWidth(1.5);
        cr.moveTo(w - 12, 0.75); cr.lineTo(w - 0.75, 0.75); cr.lineTo(w - 0.75, 12); cr.stroke();
        cr.moveTo(0.75, h - 12); cr.lineTo(0.75, h - 0.75); cr.lineTo(12, h - 0.75); cr.stroke();

        // Three tick marks on the top edge.
        for (let i = 0; i < 3; i++) {
            this._rgba(cr, a, 0.35 + 0.2 * i);
            cr.rectangle(w - 62 + i * 10, -2, 6, 2);
            cr.fill();
        }
    }

    _drawHeader(cr) {
        // "Live" dot: bright on even updates, dim on odd ones.
        let on = this._ticks % 2 === 0;
        let a = this.accentRGB;
        let g = new Cairo.RadialGradient(PAD + 3, 18, 0, PAD + 3, 18, 7);
        g.addColorStopRGBA(0, a[0] / 255, a[1] / 255, a[2] / 255, on ? 0.6 : 0.2);
        g.addColorStopRGBA(1, a[0] / 255, a[1] / 255, a[2] / 255, 0);
        cr.setSource(g);
        cr.arc(PAD + 3, 18, 7, 0, 2 * Math.PI);
        cr.fill();
        this._rgba(cr, this.brightRGB, on ? 1 : 0.45);
        cr.arc(PAD + 3, 18, 2.5, 0, 2 * Math.PI);
        cr.fill();

        this._text(cr, "SYSTEM MONITOR", PAD + 14, 22, { size: 9, color: C.dim, spacing: 2.5, weight: "500" });
        this._text(cr, this.host.toUpperCase(), W - PAD, 22,
                   { size: 9, color: a, alpha: 0.85, spacing: 1.5, align: "right" });
        this._divider(cr, 32);
    }

    _drawClock(cr) {
        let now = GLib.DateTime.new_now_local();
        let h24 = this._iface.get_boolean("clock-use-24h");
        let w = this._text(cr, now.format(h24 ? "%H:%M" : "%l:%M").trim(), PAD - 2, 50,
                           { size: 42, weight: "300", color: C.text });
        if (!h24) this._text(cr, now.format("%p"), PAD + w + 4, 50, { size: 11, color: C.dim, spacing: 1 });
        this._text(cr, now.format("%A").toUpperCase(), W - PAD, 30,
                   { size: 10, color: this.accentRGB, spacing: 3, align: "right", weight: "500" });
        this._text(cr, now.format("%d %b %Y").toUpperCase(), W - PAD, 48,
                   { size: 10, color: C.dim, spacing: 2, align: "right" });
    }

    _drawGauges(cr) {
        let colW = (W - 2 * PAD) / 3;
        let items = [
            ["CPU", this.cpu, this.temp !== null ? `${Math.round(this.temp)}°C` : `${this.cores} CORES`],
            ["MEM", this.mem, `${fmtSize(this.memUsed)} / ${fmtSize(this.memTotal)}`],
            ["DISK", this.disk, this.disk === null ? "N/A" : `${fmtSize(this.diskFree)} FREE`],
        ];
        items.forEach(([label, v, detail], i) => {
            let cx = PAD + colW * (i + 0.5), cy = 42;
            this._drawRing(cr, cx, cy, 29, v);
            let pct = v === null ? "--" : String(Math.round(v * 100));
            this._text(cr, "", cx, cy + 6, {
                size: 17, align: "center", weight: "500",
                markup: `${pct}<span size="${8 * Pango.SCALE}" foreground="#7fa9b8">%</span>`,
            });
            this._text(cr, label, cx, 90, { size: 9, color: C.dim, spacing: 2.5, align: "center", weight: "500" });
            let tempHot = label === "CPU" && this.temp !== null && this.temp >= 80;
            this._text(cr, detail, cx, 104, { size: 9, color: tempHot ? C.warn : C.text, alpha: 0.8, align: "center", spacing: 0.5 });
        });
    }

    _drawRing(cr, cx, cy, r, v) {
        // Tick marks around the outside; every sixth is longer.
        for (let i = 0; i < 48; i++) {
            let ang = i / 48 * 2 * Math.PI - Math.PI / 2, long = i % 6 === 0;
            let r0 = r + 5, r1 = r + (long ? 9 : 7);
            this._rgba(cr, long ? this.accentRGB : C.frame, long ? 0.5 : 0.45);
            cr.setLineWidth(1);
            cr.moveTo(cx + r0 * Math.cos(ang), cy + r0 * Math.sin(ang));
            cr.lineTo(cx + r1 * Math.cos(ang), cy + r1 * Math.sin(ang));
            cr.stroke();
        }
        // Track.
        cr.setLineWidth(4);
        this._rgba(cr, C.border, 1);
        cr.arc(cx, cy, r, 0, 2 * Math.PI);
        cr.stroke();
        // Inner hairline.
        cr.setLineWidth(1);
        this._rgba(cr, C.frame, 0.5);
        cr.arc(cx, cy, r - 7, 0, 2 * Math.PI);
        cr.stroke();
        if (v === null) return;

        // Value arc with glow, plus a bright cap at its end.
        let col = this._levelColor(v), start = -Math.PI / 2, end = start + Math.max(0.01, v) * 2 * Math.PI;
        for (let [w, a] of [[10, 0.12], [6, 0.25], [4, 1]]) {
            cr.setLineWidth(w);
            this._rgba(cr, col, a);
            cr.arc(cx, cy, r, start, end);
            cr.stroke();
        }
        cr.setLineWidth(2);
        this._rgba(cr, mix(col, [255, 255, 255], 0.5), 1);
        cr.moveTo(cx + (r - 4) * Math.cos(end), cy + (r - 4) * Math.sin(end));
        cr.lineTo(cx + (r + 4) * Math.cos(end), cy + (r + 4) * Math.sin(end));
        cr.stroke();
    }

    _drawGraphs(cr) {
        this._divider(cr, 0);

        // CPU history.
        this._text(cr, "CPU LOAD", PAD, 18, { size: 9, color: C.dim, spacing: 2.5, weight: "500" });
        this._text(cr, `${Math.round(this.cpu * 100)}%`, W - PAD, 18,
                   { size: 10, color: this._levelColor(this.cpu), align: "right", weight: "500" });
        this._drawGraph(cr, 24, 34, [[this.cpuHist, this.accentRGB, true]], 1);

        // Network history: download filled, upload as a violet line.
        this._text(cr, "NETWORK", PAD, 80, { size: 9, color: C.dim, spacing: 2.5, weight: "500" });
        let up = this._text(cr, `▲ ${fmtRate(this.tx)}`, W - PAD, 80, { size: 9.5, color: C.violet, align: "right" });
        this._text(cr, `▼ ${fmtRate(this.rx)}`, W - PAD - up - 12, 80, { size: 9.5, color: this.brightRGB, align: "right" });
        let peak = Math.max(64 * 1024, ...this.rxHist, ...this.txHist) * 1.15;
        this._drawGraph(cr, 86, 34, [[this.rxHist, this.accentRGB, true], [this.txHist, C.violet, false]], peak);
    }

    // series: [[values, colour, filled]], drawn right-aligned (newest at the right).
    _drawGraph(cr, top, h, series, max) {
        let x0 = PAD, x1 = W - PAD, w = x1 - x0;

        this._rgba(cr, this.accentRGB, 0.035);
        cr.rectangle(x0, top, w, h);
        cr.fill();
        cr.setLineWidth(1);
        this._rgba(cr, C.border, 0.9);
        cr.rectangle(x0 + 0.5, top + 0.5, w - 1, h - 1);
        cr.stroke();
        // Grid: a dashed middle line and a vertical line every 10 samples.
        cr.setDash([2, 3], 0);
        this._rgba(cr, C.frame, 0.45);
        cr.moveTo(x0, top + h / 2 + 0.5); cr.lineTo(x1, top + h / 2 + 0.5); cr.stroke();
        for (let i = 1; i < HISTORY / 10; i++) {
            let x = Math.round(x0 + w * i * 10 / (HISTORY - 1)) + 0.5;
            cr.moveTo(x, top); cr.lineTo(x, top + h); cr.stroke();
        }
        cr.setDash([], 0);

        let step = w / (HISTORY - 1);
        for (let [vals, col, filled] of series) {
            if (vals.length < 2) continue;
            let pts = vals.map((v, i) => [x1 - (vals.length - 1 - i) * step,
                                          top + h - 1 - Math.min(1, v / max) * (h - 3)]);
            if (filled) {
                cr.moveTo(pts[0][0], top + h);
                for (let p of pts) cr.lineTo(p[0], p[1]);
                cr.lineTo(pts[pts.length - 1][0], top + h);
                cr.closePath();
                let g = new Cairo.LinearGradient(0, top, 0, top + h);
                g.addColorStopRGBA(0, col[0] / 255, col[1] / 255, col[2] / 255, 0.35);
                g.addColorStopRGBA(1, col[0] / 255, col[1] / 255, col[2] / 255, 0.02);
                cr.setSource(g);
                cr.fill();
            }
            cr.setLineJoin(Cairo.LineJoin.ROUND);
            this._glowLine(cr, pts, filled ? mix(col, [255, 255, 255], 0.3) : col, 1.2);
            let last = pts[pts.length - 1];
            this._rgba(cr, [255, 255, 255], 0.9);
            cr.arc(last[0] - 1, last[1], 1.8, 0, 2 * Math.PI);
            cr.fill();
        }
    }

    _drawFooter(cr) {
        this._divider(cr, 4);
        let base = 26;
        if (this.battery !== null) {
            let v = this.battery / 100;
            let col = v <= 0.1 ? C.err : v <= 0.2 ? C.warn : this.accentRGB;
            let x = PAD + this._text(cr, "PWR", PAD, base, { size: 9, color: C.dim, spacing: 2.5, weight: "500" }) + 10;
            let filled = Math.round(v * 10);
            for (let i = 0; i < 10; i++) {
                this._rgba(cr, i < filled ? col : C.border, i < filled ? 0.95 : 1);
                cr.rectangle(x + i * 7, base - 8, 5, 9);
                cr.fill();
            }
            x += 10 * 7 + 6;
            let tw = this._text(cr, `${Math.round(this.battery)}%`, x, base, { size: 10, color: C.text, weight: "500" });
            if (this.charging)
                this._text(cr, "⚡", x + tw + 4, base, { size: 10, color: this.brightRGB });
        } else {
            let x = PAD + this._text(cr, "LOAD", PAD, base, { size: 9, color: C.dim, spacing: 2.5, weight: "500" }) + 10;
            this._text(cr, this.load.toFixed(2), x, base, { size: 10, color: C.text, weight: "500" });
        }
        let uw = this._text(cr, fmtUptime(this.uptime), W - PAD, base, { size: 10, color: C.text, align: "right", weight: "500" });
        this._text(cr, "UP", W - PAD - uw - 8, base, { size: 9, color: C.dim, spacing: 2.5, align: "right", weight: "500" });
    }
}

function main(metadata, deskletId) {
    return new LumenHudMonitor(metadata, deskletId);
}
