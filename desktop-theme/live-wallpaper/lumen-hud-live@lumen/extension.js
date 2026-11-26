// Lumen HUD Live Wallpaper: an animated version of the Lumen HUD wallpaper.
//
// The scene is built from SVG layers (made by src/make_live_layers.py) and
// added on top of Cinnamon's own background actor, so it sits under the
// desktop icons and all windows. Rotation and pulsing are plain actor
// transforms, so the GPU does the work and the SVGs are rasterised only once.

const Clutter = imports.gi.Clutter;
const Cogl = imports.gi.Cogl;
const GdkPixbuf = imports.gi.GdkPixbuf;
const GLib = imports.gi.GLib;
const Meta = imports.gi.Meta;
const St = imports.gi.St;
const Main = imports.ui.main;
const Settings = imports.ui.settings;

// Design space of the wallpaper SVG.
const W = 2560, H = 1440, CX = 1720, CY = 640;

// name, half-size of its square viewBox, seconds per turn (negative = anticlockwise)
const RINGS = [
    ["ring400", 420, 140],
    ["ring360", 380, -95],
    ["dash300", 320, 70],
    ["arc250", 275, -48],
    ["arc180", 200, 30],
];

// The readout bars at the left: [y, max length, opacity]
const BARS = [
    [300, 220, 0.12], [334, 160, 0.16], [368, 260, 0.2],
    [402, 90, 0.12], [436, 200, 0.16], [470, 140, 0.2],
    [504, 240, 0.12], [538, 110, 0.16], [572, 180, 0.2],
];

let ext = null;

function LiveWallpaper(metadata) {
    this._init(metadata);
}

LiveWallpaper.prototype = {
    _init(metadata) {
        this.path = metadata.path;
        this.settings = new Settings.ExtensionSettings(this, metadata.uuid);
        for (let key of ["speed", "fps", "pause-when-covered", "show-sweep", "animate-bars"])
            this.settings.bind(key, key.replace(/-/g, "_"), () => this._rebuild());

        this.scenes = [];
        this.elapsed = 0;          // animation time in seconds; only advances while running
        this.lastPaint = 0;

        this._monitorsId = Main.layoutManager.connect("monitors-changed", () => this._rebuild());
        this._coverCheckId = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 2, () => {
            this._updateCovered();
            return GLib.SOURCE_CONTINUE;
        });
        this._rebuild();
    },

    // ---------- scene construction ----------

    _layer(name, vx, vy, vw, vh, s, ox, oy) {
        let w = Math.ceil(vw * s), h = Math.ceil(vh * s);
        let pb = GdkPixbuf.Pixbuf.new_from_file_at_size(`${this.path}/layers/${name}.svg`, w, h);
        let img = new Clutter.Image();
        img.set_data(pb.get_pixels(),
                     pb.get_has_alpha() ? Cogl.PixelFormat.RGBA_8888 : Cogl.PixelFormat.RGB_888,
                     pb.get_width(), pb.get_height(), pb.get_rowstride());
        let actor = new Clutter.Actor({
            content: img, reactive: false,
            x: Math.round(ox + vx * s), y: Math.round(oy + vy * s),
            width: pb.get_width(), height: pb.get_height(),
        });
        actor.set_pivot_point(0.5, 0.5);
        return actor;
    },

    _sweep(r) {
        // Faint radar sweep: a fading wedge trailing a bright edge, drawn once and then rotated.
        let size = Math.ceil(2 * r);
        let area = new St.DrawingArea({ width: size, height: size, reactive: false });
        area.connect("repaint", (a) => {
            let cr = a.get_context();
            let c = size / 2, steps = 48, span = Math.PI / 3;
            for (let i = 0; i < steps; i++) {
                let a0 = -span * (i + 1) / steps, a1 = -span * i / steps;
                cr.moveTo(c, c);
                cr.arc(c, c, r, a0 - Math.PI / 2, a1 - Math.PI / 2);
                cr.closePath();
                cr.setSourceRGBA(0, 0.784, 0.941, 0.07 * (1 - i / steps));
                cr.fill();
            }
            cr.setLineWidth(1.5);
            cr.setSourceRGBA(0.31, 0.89, 1, 0.35);
            cr.moveTo(c, c);
            cr.lineTo(c, c - r);
            cr.stroke();
            cr.$dispose();
        });
        area.set_pivot_point(0.5, 0.5);
        return area;
    },

    _buildScene(monitor) {
        let s = Math.max(monitor.width / W, monitor.height / H);   // "zoom": cover the monitor
        let ox = (monitor.width - W * s) / 2, oy = (monitor.height - H * s) / 2;
        let px = (x) => ox + x * s, py = (y) => oy + y * s;

        let root = new Clutter.Actor({
            x: monitor.x, y: monitor.y, width: monitor.width, height: monitor.height,
            clip_to_allocation: true, reactive: false,
        });
        root._lumenHud = true;
        let scene = { root, spinners: [], core: null, bars: [], covered: false, nextBar: 0 };

        root.add_child(this._layer("base", 0, 0, W, H, s, ox, oy));

        scene.core = this._layer("core", CX - 520, CY - 520, 1040, 1040, s, ox, oy);
        root.add_child(scene.core);

        if (this.show_sweep) {
            let r = 425 * s, sw = this._sweep(r);
            sw.set_position(Math.round(px(CX) - sw.width / 2), Math.round(py(CY) - sw.height / 2));
            root.add_child(sw);
            scene.spinners.push([sw, 9]);
        }

        for (let [name, half, period] of RINGS) {
            let a = this._layer(name, CX - half, CY - half, 2 * half, 2 * half, s, ox, oy);
            root.add_child(a);
            scene.spinners.push([a, period]);
        }

        // A small bright dot orbiting the outer ring.
        let orbitR = 430 * s, dotSize = Math.max(4, Math.round(7 * s));
        let orbit = new Clutter.Actor({ width: 2 * orbitR, height: 2 * orbitR, reactive: false });
        orbit.set_position(Math.round(px(CX) - orbitR), Math.round(py(CY) - orbitR));
        orbit.set_pivot_point(0.5, 0.5);
        // Glowing dot, drawn once with cairo (St box-shadows are costly to repaint).
        let glow = 3 * dotSize;
        let dot = new St.DrawingArea({ width: 2 * glow, height: 2 * glow, reactive: false,
                                       x: orbitR - glow, y: -glow });
        dot.connect("repaint", (a) => {
            let cr = a.get_context();
            let g = new imports.gi.cairo.RadialGradient(glow, glow, 0, glow, glow, glow);
            g.addColorStopRGBA(0, 0.31, 0.89, 1, 1);
            g.addColorStopRGBA(dotSize / 2 / glow, 0.31, 0.89, 1, 0.95);
            g.addColorStopRGBA(dotSize / glow, 0, 0.78, 0.94, 0.35);
            g.addColorStopRGBA(1, 0, 0.78, 0.94, 0);
            cr.setSource(g);
            cr.arc(glow, glow, glow, 0, 2 * Math.PI);
            cr.fill();
            cr.$dispose();
        });
        orbit.add_child(dot);
        root.add_child(orbit);
        scene.spinners.push([orbit, -36]);

        for (let [y, len, alpha] of BARS) {
            let bar = new Clutter.Actor({
                background_color: new Clutter.Color({ red: 0, green: 200, blue: 240,
                                                      alpha: Math.round(255 * alpha * 1.8) }),
                x: Math.round(px(180)), y: Math.round(py(y) - s),
                width: Math.round(len * s), height: Math.max(1, Math.round(2 * s)),
                reactive: false,
            });
            bar.set_pivot_point(0, 0.5);
            bar.scale_x = 0.4 + 0.6 * Math.random();
            root.add_child(bar);
            scene.bars.push(bar);
        }
        return scene;
    },

    _destroyScenes() {
        this._stopClock();
        for (let sc of this.scenes) sc.root.destroy();
        this.scenes = [];
    },

    _rebuild() {
        this._destroyScenes();
        // Children of the background actor paint over the wallpaper image but stay
        // below desktop icons and windows. (Siblings in window_group get restacked.)
        let bg = global.background_actor;
        for (let m of Main.layoutManager.monitors) {
            let sc = this._buildScene(m);
            bg.add_child(sc.root);
            this.scenes.push(sc);
        }
        if (!this._bgChildId)
            this._bgChildId = bg.connect("actor-added", (actor, child) => {
                if (this.scenes.some(sc => sc.root === child)) return;
                for (let sc of this.scenes) bg.set_child_above_sibling(sc.root, null);
            });

        this.lastPaint = GLib.get_monotonic_time();
        this._tick(true);
        this._updateCovered();
    },

    // ---------- animation ----------

    // A plain timer at the chosen frame rate. (A Clutter.Timeline would wake up on
    // every display refresh even when frames are skipped.)
    _startClock() {
        if (this._clockId) return;
        this.lastPaint = GLib.get_monotonic_time();
        this._clockId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, Math.round(1000 / this.fps), () => {
            this._tick();
            return GLib.SOURCE_CONTINUE;
        });
    },

    _stopClock() {
        if (this._clockId) GLib.source_remove(this._clockId);
        this._clockId = 0;
    },

    _tick(force) {
        let now = GLib.get_monotonic_time();
        // Cap the step so a pause or a stall never makes the scene jump.
        this.elapsed += Math.min((now - this.lastPaint) / 1e6, 0.25) * this.speed;
        this.lastPaint = now;
        let t = this.elapsed;

        for (let sc of this.scenes) {
            if (sc.covered && !force) continue;
            for (let [actor, period] of sc.spinners)
                actor.rotation_angle_z = ((t / period) * 360) % 360;

            let pulse = 0.5 + 0.5 * Math.sin(t * 2 * Math.PI / 6);
            sc.core.opacity = Math.round(150 + 105 * pulse);
            sc.core.set_scale(0.97 + 0.05 * pulse, 0.97 + 0.05 * pulse);

            // Readout bars glide to new lengths, on the same clock as everything else
            // (Clutter's own easing would repaint at the full display rate).
            if (this.animate_bars) {
                if (t > sc.nextBar) {
                    let bar = sc.bars[Math.floor(Math.random() * sc.bars.length)];
                    bar._anim = { from: bar.scale_x, to: 0.25 + 0.75 * Math.random(), start: t };
                    sc.nextBar = t + 0.4 + Math.random() * 1.6;
                }
                for (let bar of sc.bars) {
                    if (!bar._anim) continue;
                    let k = Math.min((t - bar._anim.start) / 0.9, 1);
                    k = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;   // ease in-out cubic
                    bar.scale_x = bar._anim.from + (bar._anim.to - bar._anim.from) * k;
                    if (k >= 1) bar._anim = null;
                }
            }
        }
    },

    // Pause a monitor's animation while a fullscreen or maximized window hides it.
    _updateCovered() {
        let ws = global.workspace_manager.get_active_workspace();
        let covered = new Set();
        if (this.pause_when_covered) {
            for (let wa of global.get_window_actors()) {
                let w = wa.get_meta_window();
                if (!w || w.minimized || !w.showing_on_its_workspace() || w.get_workspace() !== ws && !w.is_on_all_workspaces())
                    continue;
                if (w.is_fullscreen() || w.get_maximized() === Meta.MaximizeFlags.BOTH)
                    covered.add(w.get_monitor());
            }
        }
        this.scenes.forEach((sc, i) => sc.covered = covered.has(i));

        // Stop the clock entirely when nothing is visible.
        if (this.scenes.length && this.scenes.every(sc => sc.covered)) this._stopClock();
        else if (this.scenes.length) this._startClock();
    },

    destroy() {
        if (this._coverCheckId) GLib.source_remove(this._coverCheckId);
        if (this._monitorsId) Main.layoutManager.disconnect(this._monitorsId);
        if (this._bgChildId) global.background_actor.disconnect(this._bgChildId);
        this._destroyScenes();
        this.settings.finalize();
    },
};

function init(metadata) {
    this.metadata = metadata;
}

function enable() {
    try {
        ext = new LiveWallpaper(this.metadata);
    } catch (e) {
        // Never leave half-built scenes on screen.
        for (let c of global.background_actor.get_children())
            if (c._lumenHud) c.destroy();
        ext = null;
        throw e;
    }
}

function disable() {
    if (ext) ext.destroy();
    ext = null;
}
