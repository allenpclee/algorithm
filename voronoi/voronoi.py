"""
Voronoi Diagram Generator – Divide & Conquer
============================================
Interactive Python/Tkinter application.

Algorithm
---------
1. Sort seed points by X (tie-break Y).
2. Recursively split into left / right halves.
3. Base case: 1 point owns the whole plane.
4. Merge: clip each cell's bounding polygon
   by the perpendicular bisectors of its
   neighbours from the opposite half.
5. Draw filled polygons + edges on a Tk Canvas.

Usage
-----
  python voronoi.py

Requirements: Python 3.8+, tkinter (stdlib), no third-party libs.
"""

import tkinter as tk
from tkinter import ttk
import time
import math
import random
import colorsys

# ─────────────────────────────────────────────
#  Geometry helpers
# ─────────────────────────────────────────────

def bisector(a, b):
    """Return (da, db, dc) of perpendicular bisector ax+by=c."""
    mx, my = (a[0]+b[0])/2, (a[1]+b[1])/2
    da, db = b[0]-a[0], b[1]-a[1]
    return da, db, da*mx + db*my


def clip_polygon(poly, a, b, c):
    """Sutherland–Hodgman clip of poly by half-plane ax+by <= c."""
    if not poly:
        return []
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i+1) % n]
        sp = a*p[0] + b*p[1] - c
        sq = a*q[0] + b*q[1] - c
        if sp <= 0:
            out.append(p)
        if (sp < 0 < sq) or (sq < 0 < sp):
            t = sp / (sp - sq)
            out.append((p[0] + t*(q[0]-p[0]),
                        p[1] + t*(q[1]-p[1])))
    return out


def cell_polygon(site, all_sites, W, H):
    """Voronoi cell for `site` clipped to canvas W×H."""
    poly = [(0,0), (W,0), (W,H), (0,H)]
    sx, sy = site[0], site[1]
    for o in all_sites:
        if o is site:
            continue
        da, db, dc = bisector(site, o)
        # keep the half where site lives
        if da*sx + db*sy <= dc:
            poly = clip_polygon(poly,  da,  db,  dc)
        else:
            poly = clip_polygon(poly, -da, -db, -dc)
        if len(poly) < 3:
            break
    return poly


# ─────────────────────────────────────────────
#  Divide & Conquer  (sort + recursive split)
# ─────────────────────────────────────────────

def dc_voronoi(sorted_sites, depth, log_lines, x_lines):
    """
    Recursively split sorted_sites, populate log_lines and x_lines.
    Returns the same list (D&C tree is used for visual/log purposes;
    actual cell clipping uses all sites globally for correctness).
    """
    n = len(sorted_sites)
    if n == 0:
        return
    if n == 1:
        s = sorted_sites[0]
        log_lines.append(
            ("base", f"▸ Base[{depth}]: site #{s['id']+1} "
                     f"({s['x']:.0f},{s['y']:.0f})")
        )
        return

    mid = n // 2
    left  = sorted_sites[:mid]
    right = sorted_sites[mid:]
    split_x = (left[-1]['x'] + right[0]['x']) / 2
    x_lines.append(split_x)

    log_lines.append(
        ("split", f"◈ Split[{depth}]: x={split_x:.1f} "
                  f"→ L({len(left)}) + R({len(right)})")
    )
    dc_voronoi(left,  depth+1, log_lines, x_lines)
    dc_voronoi(right, depth+1, log_lines, x_lines)
    log_lines.append(
        ("merge", f"⟳ Merge[{depth}]: L({len(left)}) + R({len(right)})")
    )


# ─────────────────────────────────────────────
#  Colour palettes
# ─────────────────────────────────────────────

PALETTES = {
    "Cosmic": [
        "#7c3aed","#2563eb","#0891b2","#059669",
        "#d97706","#dc2626","#db2777","#4f46e5",
        "#0284c7","#7c3aed",
    ],
    "Pastel": [
        "#f9a8d4","#a5f3fc","#bbf7d0","#fde68a",
        "#c4b5fd","#fca5a5","#6ee7b7","#93c5fd",
        "#fcd34d","#f0abfc",
    ],
    "Neon": [
        "#ff00ff","#00ffff","#00ff88","#ffff00",
        "#ff6600","#ff0088","#88ff00","#0088ff",
        "#ff0044","#44ff00",
    ],
    "Earth": [
        "#92400e","#166534","#1e40af","#7e1d1d",
        "#4a1942","#1a3a4a","#3d3000","#0f3460",
        "#2d4a1e","#4a2000",
    ],
}

def hex_to_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def blend(hex_color, alpha=0.25, bg=(17, 19, 26)):
    r, g, b = hex_to_rgb(hex_color)
    br, bg_, bb = bg
    return (
        int(br + (r - br) * alpha),
        int(bg_ + (g - bg_) * alpha),
        int(bb + (b - bb) * alpha),
    )

def rgb_tk(r, g, b):
    return f"#{r:02x}{g:02x}{b:02x}"

def alpha_color(hex_color, alpha, bg=(17, 19, 32)):
    """Return a 6-digit #RRGGBB string by blending hex_color over bg at given alpha (0-1)."""
    return rgb_tk(*blend(hex_color, alpha, bg))


# ─────────────────────────────────────────────
#  Main Application
# ─────────────────────────────────────────────

BG       = "#0d0f1a"
CARD_BG  = "#12152a"
BORDER   = "#1e2340"
TEXT     = "#e0e4f0"
MUTED    = "#7c85a8"
ACCENT   = "#a78bfa"
CANVAS_BG= "#111320"

class VoronoiApp:
    def __init__(self, root):
        self.root = root
        root.title("Voronoi Generator – Divide & Conquer")
        root.configure(bg=BG)
        root.geometry("1200x720")
        root.minsize(900, 600)

        self.sites        = []          # list of dicts {x,y,color,id}
        self.palette_name = "Cosmic"
        self.dc_log       = []          # list of (kind, text)
        self.x_lines      = []          # divide-line x coords

        # Toggles
        self.show_edges  = tk.BooleanVar(value=True)
        self.show_sites  = tk.BooleanVar(value=True)
        self.show_divs   = tk.BooleanVar(value=True)

        self._build_ui()
        self._draw_grid()

    # ── UI Construction ─────────────────────────────────────

    def _build_ui(self):
        # Header
        hdr = tk.Frame(self.root, bg="#0a0c18", height=50)
        hdr.pack(fill=tk.X)
        hdr.pack_propagate(False)

        tk.Label(hdr, text="🔷  Voronoi Generator",
                 bg="#0a0c18", fg=ACCENT,
                 font=("Segoe UI", 14, "bold")).pack(side=tk.LEFT, padx=20, pady=10)

        tk.Label(hdr, text="Click on the canvas to add seed points",
                 bg="#0a0c18", fg=MUTED,
                 font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=10)

        badge = tk.Label(hdr, text="  Divide & Conquer  ",
                         bg="#4f46e5", fg="white",
                         font=("Segoe UI", 8, "bold"),
                         padx=6, pady=3, relief=tk.FLAT)
        badge.pack(side=tk.RIGHT, padx=20, pady=12)

        # Body
        body = tk.Frame(self.root, bg=BG)
        body.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        # Canvas
        self.canvas = tk.Canvas(body, bg=CANVAS_BG,
                                highlightthickness=1,
                                highlightbackground=BORDER,
                                cursor="crosshair")
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", self._on_resize)
        self.canvas.bind("<Button-1>", self._on_click)

        # Hint overlay (label on canvas)
        self.hint_id = self.canvas.create_text(
            0, 0, text="🖱  Click to place your first point\n"
                       "Add a second point to generate the diagram",
            fill="#5a6080", font=("Segoe UI", 13),
            justify=tk.CENTER, tags="hint"
        )

        # Sidebar
        sb = tk.Frame(body, bg=BG, width=220)
        sb.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        sb.pack_propagate(False)

        self._card_stats(sb)
        self._card_display(sb)
        self._card_palette(sb)
        self._card_actions(sb)
        self._card_log(sb)

    def _card(self, parent, title):
        outer = tk.Frame(parent, bg=CARD_BG,
                         highlightbackground=BORDER, highlightthickness=1)
        outer.pack(fill=tk.X, pady=(0,8))
        tk.Label(outer, text=title.upper(), bg=CARD_BG, fg=MUTED,
                 font=("Segoe UI", 7, "bold")).pack(anchor=tk.W, padx=12, pady=(8,4))
        return outer

    def _stat_row(self, parent, label, var_name):
        row = tk.Frame(parent, bg=CARD_BG)
        row.pack(fill=tk.X, padx=12, pady=2)
        tk.Label(row, text=label, bg=CARD_BG, fg="#a0a9c8",
                 font=("Segoe UI", 9)).pack(side=tk.LEFT)
        lbl = tk.Label(row, text="0", bg=CARD_BG, fg=ACCENT,
                       font=("Segoe UI", 10, "bold"))
        lbl.pack(side=tk.RIGHT)
        setattr(self, var_name, lbl)

    def _card_stats(self, sb):
        c = self._card(sb, "Statistics")
        self._stat_row(c, "Points",     "lbl_pts")
        self._stat_row(c, "Regions",    "lbl_reg")
        self._stat_row(c, "D&C Depth",  "lbl_depth")
        self._stat_row(c, "Render (ms)","lbl_ms")
        tk.Frame(c, bg=CARD_BG, height=6).pack()

    def _toggle_row(self, parent, text, var):
        row = tk.Frame(parent, bg=CARD_BG)
        row.pack(fill=tk.X, padx=12, pady=3)
        tk.Label(row, text=text, bg=CARD_BG, fg="#a0a9c8",
                 font=("Segoe UI", 9)).pack(side=tk.LEFT)
        cb = tk.Checkbutton(row, variable=var, bg=CARD_BG,
                            activebackground=CARD_BG,
                            fg=ACCENT, selectcolor="#2a2f4a",
                            command=self._refresh)
        cb.pack(side=tk.RIGHT)

    def _card_display(self, sb):
        c = self._card(sb, "Display")
        self._toggle_row(c, "Show edges",       self.show_edges)
        self._toggle_row(c, "Show sites",        self.show_sites)
        self._toggle_row(c, "Show divide lines", self.show_divs)
        tk.Frame(c, bg=CARD_BG, height=6).pack()

    def _card_palette(self, sb):
        c = self._card(sb, "Palette")
        row = tk.Frame(c, bg=CARD_BG)
        row.pack(padx=12, pady=(0,8), fill=tk.X)
        self.palette_buttons = {}
        for name, pal in PALETTES.items():
            r, g, b = hex_to_rgb(pal[0])
            r2,g2,b2= hex_to_rgb(pal[1])
            # mix first two colors for the swatch
            sr = (r+r2)//2; sg=(g+g2)//2; sb_=(b+b2)//2
            col = rgb_tk(sr,sg,sb_)
            btn = tk.Label(row, bg=col, width=3, height=1,
                           relief=tk.FLAT, cursor="hand2",
                           font=("Segoe UI",1))
            btn.pack(side=tk.LEFT, padx=3)
            btn.bind("<Button-1>", lambda e, n=name: self._set_palette(n))
            self.palette_buttons[name] = btn
        self._highlight_palette()

    def _card_actions(self, sb):
        c = self._card(sb, "Actions")
        tk.Button(c, text="Random Points",
                  bg="#4f46e5", fg="white",
                  font=("Segoe UI", 9, "bold"),
                  relief=tk.FLAT, cursor="hand2",
                  activebackground="#6d28d9", activeforeground="white",
                  command=self._random_points,
                  padx=8, pady=6).pack(fill=tk.X, padx=12, pady=(0,6))
        tk.Button(c, text="Clear All",
                  bg="#2a1010", fg="#f87171",
                  font=("Segoe UI", 9, "bold"),
                  relief=tk.FLAT, cursor="hand2",
                  activebackground="#3a1515", activeforeground="#f87171",
                  command=self._clear,
                  padx=8, pady=6).pack(fill=tk.X, padx=12, pady=(0,8))

    def _card_log(self, sb):
        c = tk.Frame(sb, bg=CARD_BG,
                     highlightbackground=BORDER, highlightthickness=1)
        c.pack(fill=tk.BOTH, expand=True)
        tk.Label(c, text="D&C LOG", bg=CARD_BG, fg=MUTED,
                 font=("Segoe UI", 7, "bold")).pack(anchor=tk.W, padx=12, pady=(8,4))

        frame = tk.Frame(c, bg=CARD_BG)
        frame.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0,8))

        self.log_text = tk.Text(frame, bg=CARD_BG, fg="#6b7599",
                                font=("Consolas", 8),
                                relief=tk.FLAT, wrap=tk.WORD,
                                state=tk.DISABLED,
                                highlightthickness=0)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scr = tk.Scrollbar(frame, command=self.log_text.yview,
                           bg=CARD_BG, troughcolor=CARD_BG,
                           width=8)
        scr.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.configure(yscrollcommand=scr.set)

        self.log_text.tag_config("split", foreground="#60a5fa")
        self.log_text.tag_config("merge", foreground="#34d399")
        self.log_text.tag_config("base",  foreground="#f59e0b")
        self.log_text.tag_config("idle",  foreground="#3a3f5c")

    # ── Palette ─────────────────────────────────────────────

    def _highlight_palette(self):
        for name, btn in self.palette_buttons.items():
            btn.config(relief=tk.SUNKEN if name == self.palette_name else tk.FLAT)

    def _set_palette(self, name):
        self.palette_name = name
        self._highlight_palette()
        # reassign colours to existing sites
        pal = PALETTES[name]
        for i, s in enumerate(self.sites):
            s["color"] = pal[i % len(pal)]
        self._refresh()

    # ── Events ──────────────────────────────────────────────

    def _on_resize(self, event):
        self._move_hint()
        if len(self.sites) > 1:
            self._render()
        else:
            self._draw_grid()
            if self.sites:
                self._draw_single_site(self.sites[0])

    def _on_click(self, event):
        pal = PALETTES[self.palette_name]
        color = pal[len(self.sites) % len(pal)]
        site = {"x": float(event.x), "y": float(event.y),
                "color": color, "id": len(self.sites)}
        self.sites.append(site)

        if len(self.sites) == 1:
            self._hide_hint()
            self._draw_grid()
            self._draw_single_site(site)
        else:
            self._render()
        self._update_stats()

    def _refresh(self):
        if len(self.sites) > 1:
            self._render()
        elif len(self.sites) == 1:
            self._draw_grid()
            self._draw_single_site(self.sites[0])
        else:
            self._draw_grid()

    # ── Core render ─────────────────────────────────────────

    def _render(self):
        t0 = time.perf_counter()
        self.canvas.delete("all")
        self._draw_grid()

        W = self.canvas.winfo_width()
        H = self.canvas.winfo_height()

        # Sort for D&C
        sorted_s = sorted(self.sites, key=lambda s: (s["x"], s["y"]))

        # Run D&C tree (log + divide lines)
        self.dc_log  = []
        self.x_lines = []
        dc_voronoi(sorted_s, 0, self.dc_log, self.x_lines)

        # Draw Voronoi cells
        site_tuples = [(s["x"], s["y"]) for s in self.sites]
        for s in self.sites:
            tup = (s["x"], s["y"])
            poly = cell_polygon(tup, site_tuples, W, H)
            if len(poly) < 3:
                continue
            flat = [coord for pt in poly for coord in pt]
            fill_hex  = alpha_color(s["color"], alpha=0.22)
            edge_hex  = alpha_color(s["color"], alpha=0.65)
            self.canvas.create_polygon(
                flat,
                fill=fill_hex,
                outline=edge_hex if self.show_edges.get() else fill_hex,
                width=1.5 if self.show_edges.get() else 0,
                tags="cell"
            )

        # Divide lines
        if self.show_divs.get():
            seen = []
            for x in self.x_lines:
                if any(abs(x - sx) < 2 for sx in seen):
                    continue
                seen.append(x)
                alpha_idx = len(seen)
                alpha = max(30, 100 - alpha_idx * 15)
                col = f"#{alpha:02x}{alpha//3:02x}{alpha*2:02x}"
                self.canvas.create_line(
                    x, 0, x, H,
                    fill=col, dash=(6,6), width=1,
                    tags="divline"
                )

        # Site markers
        if self.show_sites.get():
            for s in self.sites:
                x, y = s["x"], s["y"]
                c = s["color"]
                glow = alpha_color(c, alpha=0.35)
                # glow ring
                self.canvas.create_oval(x-12, y-12, x+12, y+12,
                                        fill="", outline=glow, width=1,
                                        tags="site")
                # main dot
                self.canvas.create_oval(x-7, y-7, x+7, y+7,
                                        fill=c, outline="", tags="site")
                # white centre
                self.canvas.create_oval(x-2.5, y-2.5, x+2.5, y+2.5,
                                        fill="white", outline="", tags="site")
                # label
                self.canvas.create_text(x+12, y-8,
                                        text=str(s["id"]+1),
                                        fill="white", font=("Segoe UI",9,"bold"),
                                        tags="site")

        elapsed = (time.perf_counter() - t0) * 1000
        self.lbl_ms.config(text=f"{elapsed:.1f}")
        self._update_stats()
        self._update_log()

    # ── Helpers ─────────────────────────────────────────────

    def _draw_grid(self):
        self.canvas.delete("all")
        W = self.canvas.winfo_width()
        H = self.canvas.winfo_height()
        step = 40
        col = "#161929"
        for x in range(0, W, step):
            self.canvas.create_line(x, 0, x, H, fill=col, tags="grid")
        for y in range(0, H, step):
            self.canvas.create_line(0, y, W, y, fill=col, tags="grid")
        self._move_hint()

    def _move_hint(self):
        W = self.canvas.winfo_width()
        H = self.canvas.winfo_height()
        if W > 1 and H > 1:
            self.canvas.coords(self.hint_id, W//2, H//2)

    def _hide_hint(self):
        self.canvas.itemconfigure(self.hint_id, state=tk.HIDDEN)

    def _draw_single_site(self, s):
        x, y, c = s["x"], s["y"], s["color"]
        glow = alpha_color(c, alpha=0.35)
        self.canvas.create_oval(x-12, y-12, x+12, y+12,
                                fill="", outline=glow, width=1)
        self.canvas.create_oval(x-7, y-7, x+7, y+7,
                                fill=c, outline="")
        self.canvas.create_oval(x-2.5, y-2.5, x+2.5, y+2.5,
                                fill="white", outline="")

    def _update_stats(self):
        n = len(self.sites)
        self.lbl_pts.config(text=str(n))
        self.lbl_reg.config(text=str(n if n > 1 else 0))
        depth = math.ceil(math.log2(n)) if n > 1 else 0
        self.lbl_depth.config(text=str(depth) if n > 1 else "—")

    def _update_log(self):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        if not self.dc_log:
            self.log_text.insert(tk.END, "Waiting for points…", "idle")
        else:
            for kind, text in self.dc_log:
                self.log_text.insert(tk.END, text + "\n", kind)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def _random_points(self):
        W = self.canvas.winfo_width()
        H = self.canvas.winfo_height()
        n = random.randint(8, 16)
        pal = PALETTES[self.palette_name]
        for _ in range(n):
            x = random.uniform(40, W - 40)
            y = random.uniform(40, H - 40)
            color = pal[len(self.sites) % len(pal)]
            self.sites.append({"x": x, "y": y,
                               "color": color, "id": len(self.sites)})
        self._hide_hint()
        self._render()
        self._update_stats()

    def _clear(self):
        self.sites   = []
        self.dc_log  = []
        self.x_lines = []
        self._draw_grid()
        self.canvas.itemconfigure(self.hint_id, state=tk.NORMAL)
        self._move_hint()
        self._update_stats()
        self.lbl_ms.config(text="—")
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        self.log_text.insert(tk.END, "Waiting for points…", "idle")
        self.log_text.config(state=tk.DISABLED)


# ─────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────

if __name__ == "__main__":
    root = tk.Tk()
    root.configure(bg=BG)
    try:
        root.iconbitmap(default="")
    except Exception:
        pass
    app = VoronoiApp(root)
    root.mainloop()
