# Voronoi Diagram — Divide & Conquer Algorithm

> Documentation for `index.html` (browser) and `voronoi.py` (Python/Tkinter)

---

## Table of Contents

1. [What Is a Voronoi Diagram?](#1-what-is-a-voronoi-diagram)
2. [Algorithm Overview](#2-algorithm-overview)
3. [Step-by-Step Breakdown](#3-step-by-step-breakdown)
   - [Step 0 — Input](#step-0--input)
   - [Step 1 — Sort](#step-1--sort)
   - [Step 2 — Divide (Recursive Split)](#step-2--divide-recursive-split)
   - [Step 3 — Base Cases](#step-3--base-cases)
   - [Step 4 — Merge (Half-Plane Clipping)](#step-4--merge-half-plane-clipping)
   - [Step 5 — Render](#step-5--render)
4. [Key Geometric Primitives](#4-key-geometric-primitives)
   - [Perpendicular Bisector](#perpendicular-bisector)
   - [Half-Plane Clipping (Sutherland–Hodgman)](#half-plane-clipping-sutherlandhodgman)
   - [Voronoi Cell Polygon](#voronoi-cell-polygon)
5. [Complexity Analysis](#5-complexity-analysis)
6. [Pseudocode](#6-pseudocode)
7. [Implementation Notes](#7-implementation-notes)
   - [JavaScript (index.html)](#javascript-indexhtml)
   - [Python (voronoi.py)](#python-voronoipy)
8. [Visual Guide](#8-visual-guide)
9. [Limitations & Known Edge Cases](#9-limitations--known-edge-cases)
10. [References](#10-references)

---

## 1. What Is a Voronoi Diagram?

A **Voronoi diagram** partitions a plane into regions based on proximity to a set of **seed points** (called *sites*).

> For each site **p**, its Voronoi region is the set of all points in the plane that are **closer to p than to any other site**.

Formally, given a set of sites `S = {p₁, p₂, …, pₙ}`, the Voronoi region of `pᵢ` is:

```
V(pᵢ) = { x ∈ ℝ² | dist(x, pᵢ) ≤ dist(x, pⱼ) for all j ≠ i }
```

The boundaries between adjacent regions form **Voronoi edges** — they lie exactly on the perpendicular bisector between the two neighbouring sites.

---

## 2. Algorithm Overview

This tool uses the classic **Divide and Conquer** strategy, whose high-level structure mirrors merge sort:

```
voronoi(sites):
    if |sites| == 1:  return trivial region
    if |sites| == 2:  return bisected plane

    left  ← voronoi(left  half of sites)
    right ← voronoi(right half of sites)
    return merge(left, right)
```

The full pipeline is:

```
Sort → Split → Solve subproblems → Merge → Render
```

---

## 3. Step-by-Step Breakdown

### Step 0 — Input

The user clicks on the canvas. Each click adds a **site** (seed point):

```
sites = [ {x, y, color, id}, … ]
```

The diagram is recomputed from scratch on every new click.

---

### Step 1 — Sort

All sites are sorted by **X-coordinate** (with Y as a tiebreaker). This is a prerequisite for the divide step to produce geometrically meaningful left/right halves.

```python
sorted_sites = sorted(sites, key=lambda s: (s.x, s.y))
```

| Before sort | After sort (by X) |
|-------------|-------------------|
| (300, 100)  | (80, 200)         |
| (80, 200)   | (150, 350)        |
| (500, 400)  | (300, 100)        |
| (150, 350)  | (500, 400)        |

> The D&C Log panel in the UI shows the `split x` coordinate at each recursive level.

---

### Step 2 — Divide (Recursive Split)

The sorted list is split at the midpoint:

```
mid   = ⌊n / 2⌋
left  = sorted_sites[0 … mid-1]
right = sorted_sites[mid … n-1]

split_x = (left[-1].x + right[0].x) / 2
```

`split_x` is the vertical dividing line drawn as a **dashed purple line** on the canvas (toggle: *Show divide lines*).

The recursion continues until a base case is reached.

```
Depth 0:  [1, 2, 3, 4, 5, 6, 7, 8]
              ↙                ↘
Depth 1: [1, 2, 3, 4]      [5, 6, 7, 8]
           ↙     ↘            ↙     ↘
Depth 2: [1,2] [3,4]      [5,6] [7,8]
          ↙↘   ↙↘          ↙↘   ↙↘
Depth 3: [1][2][3][4]    [5][6][7][8]
```

---

### Step 3 — Base Cases

| Sites | Result |
|-------|--------|
| **n = 1** | The single site trivially owns the entire bounding box. |
| **n = 2** | The plane is split in two by the perpendicular bisector of the two sites. |

These are the leaf nodes of the recursion tree — they require no further subdivision.

---

### Step 4 — Merge (Half-Plane Clipping)

This is the core of the algorithm. After the two sub-diagrams are solved, they must be **merged** along the dividing boundary.

The merge is implemented by computing each site's **Voronoi cell polygon** through successive half-plane clipping:

1. Start with the full bounding rectangle as the initial polygon for site `p`.
2. For every **other** site `q` in the entire set:
   - Compute the perpendicular bisector `B(p, q)`.
   - The bisector defines two half-planes. Keep the half that contains `p`.
   - Clip the current polygon to that half-plane.
3. The final clipped polygon is `p`'s Voronoi cell.

```
cell(p) = ⋂ { half-plane(p, q) | q ∈ S, q ≠ p }
```

> **Key insight:** Because the cells are the intersection of half-planes (convex sets), every Voronoi cell is a **convex polygon**.

---

### Step 5 — Render

Each Voronoi cell polygon is drawn on the canvas:

- **Fill** — a semi-transparent blend of the site's colour over the dark background.
- **Edges** — the polygon boundary at slightly higher opacity (toggleable).
- **Site marker** — a glowing dot with a white centre and numeric label.
- **Divide lines** — dashed vertical lines at each `split_x`, fading with depth.

---

## 4. Key Geometric Primitives

### Perpendicular Bisector

Given two sites `a = (ax, ay)` and `b = (bx, by)`:

```
midpoint  M = ( (ax+bx)/2 ,  (ay+by)/2 )
direction d = ( bx-ax ,  by-ay )

Bisector line equation:  d·x · X  +  d·y · Y  =  d·x · Mx + d·y · My
                     or:     A·X  +      B·Y  =  C
```

Where `A = bx−ax`, `B = by−ay`, `C = A·Mx + B·My`.

**Code (JavaScript):**

```js
function bisector(a, b) {
    const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
    const dx = b.x - a.x,       dy = b.y - a.y;
    return { a: dx, b: dy, c: dx*mx + dy*my };
}
```

**Code (Python):**

```python
def bisector(a, b):
    mx, my = (a[0]+b[0])/2, (a[1]+b[1])/2
    da, db = b[0]-a[0], b[1]-a[1]
    return da, db, da*mx + db*my
```

---

### Half-Plane Clipping (Sutherland–Hodgman)

Clips a convex polygon against the half-plane `A·x + B·y ≤ C`.

```
for each edge (P → Q) of the polygon:
    sP = A·Px + B·Py − C      (signed distance of P)
    sQ = A·Qx + B·Qy − C      (signed distance of Q)

    if sP ≤ 0:  emit P          (P is inside)
    if sign(sP) ≠ sign(sQ):     (edge crosses boundary)
        t = sP / (sP − sQ)
        emit intersection point P + t·(Q−P)
```

This runs in **O(n)** per clip, where n is the polygon vertex count.

---

### Voronoi Cell Polygon

```python
def cell_polygon(site, all_sites, W, H):
    poly = bounding_box(W, H)           # [(0,0),(W,0),(W,H),(0,H)]
    for other in all_sites:
        if other == site: continue
        A, B, C = bisector(site, other)
        # Determine which side of the bisector 'site' is on
        if A*site.x + B*site.y <= C:
            poly = clip_polygon(poly,  A,  B,  C)
        else:
            poly = clip_polygon(poly, -A, -B, -C)
        if len(poly) < 3: break
    return poly
```

---

## 5. Complexity Analysis

| Phase | Complexity |
|-------|-----------|
| Sort | O(n log n) |
| D&C recursion depth | O(log n) levels |
| Cell polygon computation | O(n) bisector clips × O(k) vertices each |
| **Total (this implementation)** | **O(n² log n)** |
| Optimal D&C Voronoi (Shamos & Hoey) | O(n log n) |

> **Why not O(n log n)?**  
> The full O(n log n) Divide & Conquer (Shamos–Hoey 1975) requires maintaining the convex hull of both sub-diagrams and walking the merge curve — a complex data structure. This tool uses the simpler **half-plane intersection** approach for clarity and interactivity, at the cost of O(n²) cell computation.

---

## 6. Pseudocode

```
VORONOI_DC(sites):
    sorted_sites ← SORT(sites, by x)
    LOG_AND_DRAW(sorted_sites, depth=0)
    for each site p in sites:
        CELL(p) ← BOUNDING_BOX
        for each other site q in sites:
            bisect ← PERP_BISECTOR(p, q)
            CELL(p) ← CLIP(CELL(p), half-plane containing p)
        DRAW_POLYGON(CELL(p), color=p.color)
    DRAW_SITES(sites)
    DRAW_DIVIDE_LINES(split_x_values)

PERP_BISECTOR(p, q):
    M ← midpoint(p, q)
    d ← q − p
    return line:  d.x·X + d.y·Y = d.x·M.x + d.y·M.y

CLIP(polygon, A, B, C):
    result ← []
    for each edge (P, Q) in polygon:
        sP ← A·P.x + B·P.y − C
        sQ ← A·Q.x + B·Q.y − C
        if sP ≤ 0: append P to result
        if opposite_signs(sP, sQ):
            t ← sP / (sP − sQ)
            append P + t·(Q−P) to result
    return result
```

---

## 7. Implementation Notes

### JavaScript (`index.html`)

| Function | Purpose |
|---|---|
| `bisector(a, b)` | Returns `{a, b, c}` line coefficients |
| `clipPoly(poly, a, b, c)` | Sutherland–Hodgman single-plane clip |
| `cellPolygon(site, allSites)` | Full cell computation for one site |
| `dcVoronoi(sorted, depth, log, xLines)` | Recursive D&C tree for logging |
| `render()` | Clears canvas, runs D&C, draws all cells and sites |

Sites are stored as `{x, y, color, id}` objects. The canvas is re-rendered completely on every click.

---

### Python (`voronoi.py`)

| Function / Method | Purpose |
|---|---|
| `bisector(a, b)` | Returns `(da, db, dc)` as a tuple |
| `clip_polygon(poly, a, b, c)` | Sutherland–Hodgman clip |
| `cell_polygon(site, all_sites, W, H)` | Cell for one site tuple `(x, y)` |
| `dc_voronoi(sorted_sites, depth, log, xlines)` | Recursive D&C (log + divide lines) |
| `VoronoiApp._render()` | Full Tkinter canvas redraw |
| `alpha_color(hex, alpha)` | Blends a color against background (Tkinter requires 6-digit `#RRGGBB`) |

> **Tkinter color note:** Tkinter does not support 8-digit `#RRGGBBAA` hex strings. All transparency is achieved by mathematically blending the site color against the canvas background (`#111320`) using linear interpolation, then producing a valid 6-digit hex string.

---

## 8. Visual Guide

```
  Canvas after 6 clicks
  ┌──────────────────────────────────────┐
  │   ·  1         ┊       ·  4          │
  │  ╱╲            ┊      ╱╲╲            │
  │ ╱  ╲ Cell 1   ┊Cell4╱   ╲           │
  │╱    ╲__________┊_________╲           │
  │      ╲         ┊  ·  5    ╲          │
  │  ·  2 ╲ Cell 2 ┊  Cell 5   ╲         │
  │        ╲───────┤────────────╲        │
  │         ╲      ┊  ·  6      ╲        │
  │  Cell 3  ╲     ┊   Cell 6    ╲       │
  │   ·  3    ╲    ┊              ╲      │
  └──────────────────────────────────────┘
               ┊ ← dashed divide line (split_x)
```

**D&C Log** (sidebar):

```
◈ Split[0]: x=312.0 → L(3) + R(3)
  ◈ Split[1]: x=148.0 → L(1) + R(2)
    ▸ Base[2]: site #1 (80,200)
    ◈ Split[2]: x=198.0 → L(1) + R(1)
      ▸ Base[3]: site #2 (150,350)
      ▸ Base[3]: site #3 (246,120)
    ⟳ Merge[2]: L(1) + R(1)
  ⟳ Merge[1]: L(1) + R(2)
  …
⟳ Merge[0]: L(3) + R(3)
```

---

## 9. Limitations & Known Edge Cases

| Case | Behaviour |
|---|---|
| **Collinear sites** | All sites on the same vertical line — bisectors become horizontal lines; still handled correctly by the clipper. |
| **Duplicate sites** | Two sites at the exact same position — the bisector degenerates (zero-length direction vector). Avoid placing sites on top of each other. |
| **1 site** | No diagram is drawn; only the single glowing dot is shown. |
| **Very large n (>200)** | Performance degrades due to O(n²) cell computation. Suitable for interactive use up to ~100 points. |
| **Sites near canvas edge** | Cells touching the boundary are correctly clipped to the bounding box. |

---

## 10. References

| Source | Description |
|---|---|
| Shamos, M.I. & Hoey, D. (1975) | *Closest-point problems* — original O(n log n) D&C Voronoi |
| Fortune, S. (1987) | *A sweepline algorithm for Voronoi diagrams* — the modern O(n log n) standard |
| de Berg et al. — *Computational Geometry* (3rd ed.) | Chapter 7: Voronoi Diagrams |
| Sutherland & Hodgman (1974) | *Reentrant polygon clipping* — the clip algorithm used here |
| [Wikipedia — Voronoi diagram](https://en.wikipedia.org/wiki/Voronoi_diagram) | General reference |
