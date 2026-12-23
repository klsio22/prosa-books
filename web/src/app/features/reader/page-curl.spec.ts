import { Pt, clampCorner, ease, foldAt, landing, polygon } from './page-curl';

const W = 400;
const H = 600;
const area = (poly: Pt[]) =>
  Math.abs(
    poly.reduce(
      (sum, a, i) =>
        sum + a.x * poly[(i + 1) % poly.length].y - poly[(i + 1) % poly.length].x * a.y,
      0,
    ),
  ) / 2;
const apply = (m: number[], p: Pt): Pt => ({
  x: m[0] * p.x + m[2] * p.y + m[4],
  y: m[1] * p.x + m[3] * p.y + m[5],
});
const close = (a: Pt, b: Pt) => {
  expect(a.x).toBeCloseTo(b.x, 3);
  expect(a.y).toBeCloseTo(b.y, 3);
};

describe('page curl', () => {
  const corner = { x: 2 * W, y: H };

  it('lies flat while the corner has not moved', () => {
    expect(foldAt(W, H, corner, corner)).toBeNull();
  });

  it('splits the spread between the flat part and the lifted page', () => {
    const curl = foldAt(W, H, corner, { x: 600, y: 500 })!;
    expect(area(curl.front) + area(curl.uncovered)).toBeCloseTo(2 * W * H, 3);
    expect(area(curl.back)).toBeCloseTo(area(curl.uncovered), 3);
    expect(area(curl.backArea)).toBeCloseTo(area(curl.uncovered), 3);
    // The lifted part is a corner of the right page only.
    expect(curl.uncovered.every((p) => p.x >= W - 1e-6)).toBe(true);
  });

  it('lays the back of the page over the fold, with the lifted corner at the pointer', () => {
    const p = { x: 520, y: 430 };
    const curl = foldAt(W, H, corner, p)!;
    // The corner of the page goes to the pointer; its back is the target page's outer corner (x = 0).
    close(apply(curl.matrix, { x: 0, y: H }), p);
    curl.back.forEach((q, i) => close(apply(curl.matrix, q), curl.backArea[i]));
  });

  it('ends with the whole page turned over the left page', () => {
    const end = landing(corner, W);
    expect(end).toEqual({ x: 0, y: H });
    const curl = foldAt(W, H, corner, end)!;
    expect(area(curl.uncovered)).toBeCloseTo(W * H, 3);
    expect(curl.backArea.every((q) => q.x <= W + 1e-6)).toBe(true);
    expect(area(curl.backArea)).toBeCloseTo(W * H, 3);
  });

  it('turns back from the left page the same way, mirrored', () => {
    const left = { x: 0, y: H };
    const curl = foldAt(W, H, left, { x: 200, y: 520 })!;
    expect(curl.uncovered.every((p) => p.x <= W + 1e-6)).toBe(true);
    close(apply(curl.matrix, { x: 2 * W, y: H }), { x: 200, y: 520 });
  });

  it('keeps the corner where a real page can reach', () => {
    const far = clampCorner({ x: -900, y: 2000 }, corner, W, H);
    expect(Math.hypot(far.x - W, far.y - H)).toBeLessThanOrEqual(W + 1e-6);
    expect(Math.hypot(far.x - W, far.y)).toBeLessThanOrEqual(Math.hypot(W, H) + 1e-6);
    const inside = { x: 600, y: 500 };
    expect(clampCorner(inside, corner, W, H)).toEqual(inside);
    expect(clampCorner(landing(corner, W), corner, W, H)).toEqual(landing(corner, W));
  });

  it('writes the clip path and eases the motion', () => {
    expect(polygon([])).toBe('inset(50%)');
    expect(
      polygon([
        { x: 0, y: 0 },
        { x: 10, y: 0 },
        { x: 0, y: 5 },
      ]),
    ).toBe('polygon(0.0px 0.0px, 10.0px 0.0px, 0.0px 5.0px)');
    expect(ease(0)).toBe(0);
    expect(ease(0.5)).toBeCloseTo(0.5);
    expect(ease(1)).toBe(1);
  });
});
