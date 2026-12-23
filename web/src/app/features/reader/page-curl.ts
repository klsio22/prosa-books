/**
 * Page curl geometry (spec 027 D6): our own corner fold, in the pixels of the open book ("paper").
 *
 * The paper is two pages side by side: width 2W, height H, the spine at x = W. A turn lifts one
 * outer corner C of the page being turned and moves it to a point P. The fold line is the
 * perpendicular bisector of C and P: the part of the page on C's side (F) is lifted, and its back
 * (a page of the target spread) lies reflected across the fold line. Nothing here reads the DOM.
 */
export interface Pt {
  x: number;
  y: number;
}

/** A shade drawn with a CSS linear gradient over the paper box: direction and fold position. */
export interface Shade {
  /** CSS gradient angle in degrees (0 = to top, 90 = to right). */
  angle: number;
  /** Distance of the fold along the gradient line, in pixels. */
  at: number;
}

export interface Curl {
  /** The flat part of the spread being left (paper coordinates). */
  front: Pt[];
  /** The part of the target page that shows on the back of the leaf (that layer's own coordinates). */
  back: Pt[];
  /** CSS matrix(a, b, c, d, e, f) that lays the back layer over the fold. */
  matrix: [number, number, number, number, number, number];
  /** Where the back of the leaf lies (paper coordinates), for its shade. */
  backArea: Pt[];
  /** The part of the target spread uncovered by the lifted page (paper coordinates). */
  uncovered: Pt[];
  backShade: Shade;
  underShade: Shade;
  /** Distance from the fold to the lifted corner, in pixels. */
  reach: number;
}

const sub = (a: Pt, b: Pt): Pt => ({ x: a.x - b.x, y: a.y - b.y });
const dot = (a: Pt, b: Pt): number => a.x * b.x + a.y * b.y;
const dist = (a: Pt, b: Pt): number => Math.hypot(a.x - b.x, a.y - b.y);

/** The corner where a turn ends: the same corner mirrored over the spine. */
export function landing(corner: Pt, width: number): Pt {
  return { x: 2 * width - corner.x, y: corner.y };
}

/**
 * Keep the lifted corner where a real page can reach: no farther from either end of the spine
 * than the page lets it (the page does not tear or stretch).
 */
export function clampCorner(p: Pt, corner: Pt, width: number, height: number): Pt {
  const near = { x: width, y: corner.y };
  const far = { x: width, y: height - corner.y };
  const limits: [Pt, number][] = [
    [near, width],
    [far, Math.hypot(width, height)],
  ];
  let q = { ...p };
  for (let round = 0; round < 3; round++) {
    for (const [center, radius] of limits) {
      const d = dist(q, center);
      if (d > radius) {
        q = {
          x: center.x + ((q.x - center.x) * radius) / d,
          y: center.y + ((q.y - center.y) * radius) / d,
        };
      }
    }
  }
  return q;
}

/** The part of a convex polygon on one side of the line f(X) = 0 (Sutherland and Hodgman). */
function cut(poly: Pt[], f: (p: Pt) => number, keepPositive: boolean): Pt[] {
  const out: Pt[] = [];
  const inside = (v: number) => (keepPositive ? v > 0 : v <= 0);
  poly.forEach((a, i) => {
    const b = poly[(i + 1) % poly.length];
    const fa = f(a);
    const fb = f(b);
    if (inside(fa)) {
      out.push(a);
    }
    if (inside(fa) !== inside(fb)) {
      const t = fa / (fa - fb);
      out.push({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t });
    }
  });
  return out;
}

/** The gradient over the paper box (2W by H) that starts at the fold and runs along direction d. */
function shade(d: Pt, fold: Pt, width: number, height: number): Shade {
  const a = Math.atan2(d.x, -d.y);
  const length = Math.abs(2 * width * Math.sin(a)) + Math.abs(height * Math.cos(a));
  const at = dot(sub(fold, { x: width, y: height / 2 }), d) + length / 2;
  return { angle: (a * 180) / Math.PI, at };
}

/** The curl for the corner `corner` lifted to `p`, or null while the page lies flat. */
export function foldAt(width: number, height: number, corner: Pt, p: Pt): Curl | null {
  const reach = dist(corner, p) / 2;
  if (reach < 0.5) {
    return null;
  }
  const n = { x: (corner.x - p.x) / (2 * reach), y: (corner.y - p.y) / (2 * reach) };
  const mid = { x: (corner.x + p.x) / 2, y: (corner.y + p.y) / 2 };
  const f = (q: Pt) => dot(sub(q, mid), n);
  const reflect = (q: Pt): Pt => {
    const k = 2 * f(q);
    return { x: q.x - k * n.x, y: q.y - k * n.y };
  };
  const left = corner.x > width ? width : 0;
  const page = [
    { x: left, y: 0 },
    { x: left + width, y: 0 },
    { x: left + width, y: height },
    { x: left, y: height },
  ];
  const spread = [
    { x: 0, y: 0 },
    { x: 2 * width, y: 0 },
    { x: 2 * width, y: height },
    { x: 0, y: height },
  ];
  const lifted = cut(page, f, true);
  // The back of a page point at x is the target page point mirrored over the spine (2W - x).
  const mirror = (q: Pt): Pt => ({ x: 2 * width - q.x, y: q.y });
  const toPaper = (q: Pt): Pt => reflect(mirror(q));
  const o = toPaper({ x: 0, y: 0 });
  const ex = sub(toPaper({ x: 1, y: 0 }), o);
  const ey = sub(toPaper({ x: 0, y: 1 }), o);
  return {
    front: cut(spread, f, false),
    back: lifted.map(mirror),
    matrix: [ex.x, ex.y, ey.x, ey.y, o.x, o.y],
    backArea: lifted.map(reflect),
    uncovered: lifted,
    backShade: shade({ x: -n.x, y: -n.y }, mid, width, height),
    underShade: shade(n, mid, width, height),
    reach,
  };
}

/** CSS clip-path for a polygon; an empty one hides the layer. */
export function polygon(points: Pt[]): string {
  if (points.length < 3) {
    return 'inset(50%)';
  }
  return `polygon(${points.map((q) => `${q.x.toFixed(1)}px ${q.y.toFixed(1)}px`).join(', ')})`;
}

/** Smooth start and end of the automatic turn. */
export function ease(t: number): number {
  return t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2;
}
