// 움직이는 설명 화면들이 같이 쓰는 그리기 도구 — 캔버스 2D. 좌표는 CSS px(화면 밀도는 ui/demo.js가 맞춘다)
export const C = {
  bg: '#0a0f17',
  panel: '#0f1622',
  line: 'rgba(232,237,244,0.16)',
  grid: 'rgba(232,237,244,0.07)',
  fg: '#eef2f7',
  fg2: '#c3ccd8',
  mute: '#93a0b2',
  blue: '#7cc4ff',
  orange: '#ffb35c',
  green: '#7ee0a8',
  red: '#ff7a6b',
  violet: '#c3a6ff',
  off: '#334054',
};
const SANS = "'KYH Sans', 'Pretendard Variable', system-ui, sans-serif";
const MONO = "'JetBrains Mono', 'KYH Sans', ui-monospace, monospace";

export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const lerp = (a, b, t) => a + (b - a) * t;
export const ease = (t) => (t = clamp(t)) * t * (3 - 2 * t);
// p가 [a, b]를 지나는 동안 0 → 1(부드럽게) — 장면을 나눠 이어 붙일 때
export const span = (p, a, b) => clamp((p - a) / (b - a));
export const step = (p, a, b) => ease(span(p, a, b));
export const alpha = (hex, a) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`;
};
// 씨앗을 고정한 난수 — 열 때마다 같은 그림
export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function text(g, s, x, y, { size = 13, color = C.fg2, weight = 500, align = 'left', base = 'middle', mono = false, halo = 0, max } = {}) {
  g.font = `${weight} ${size}px ${mono ? MONO : SANS}`;
  g.textAlign = align;
  g.textBaseline = base;
  if (halo) {
    g.lineJoin = 'round';
    g.lineWidth = halo;
    g.strokeStyle = C.bg;
    g.strokeText(s, x, y, max);
  }
  g.fillStyle = color;
  g.fillText(s, x, y, max);
}
export const widthOf = (g, s, { size = 13, weight = 500, mono = false } = {}) => {
  g.font = `${weight} ${size}px ${mono ? MONO : SANS}`;
  return g.measureText(s).width;
};
export function box(g, x, y, w, h, { r = 8, fill, stroke, lw = 1, dash } = {}) {
  g.beginPath();
  g.roundRect(x, y, w, h, Math.max(0, r));
  if (fill) {
    g.fillStyle = fill;
    g.fill();
  }
  if (stroke) {
    g.setLineDash(dash || []);
    g.strokeStyle = stroke;
    g.lineWidth = lw;
    g.stroke();
    g.setLineDash([]);
  }
}
export function line(g, pts, { color = C.fg2, lw = 2, dash, close = false, cap = 'round' } = {}) {
  if (pts.length < 2) return;
  g.beginPath();
  pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
  if (close) g.closePath();
  g.setLineDash(dash || []);
  g.lineCap = cap;
  g.lineJoin = 'round';
  g.strokeStyle = color;
  g.lineWidth = lw;
  g.stroke();
  g.setLineDash([]);
}
export function dot(g, x, y, r = 4, fill = C.fg, ring) {
  g.beginPath();
  g.arc(x, y, r, 0, 7);
  g.fillStyle = fill;
  g.fill();
  if (ring) {
    g.lineWidth = 2;
    g.strokeStyle = ring;
    g.stroke();
  }
}
export function arrow(g, x0, y0, x1, y1, { color = C.fg2, lw = 2, head = 8, dash } = {}) {
  const a = Math.atan2(y1 - y0, x1 - x0);
  line(g, [[x0, y0], [x1 - Math.cos(a) * head * 0.7, y1 - Math.sin(a) * head * 0.7]], { color, lw, dash });
  g.beginPath();
  g.moveTo(x1, y1);
  g.lineTo(x1 - Math.cos(a - 0.45) * head, y1 - Math.sin(a - 0.45) * head);
  g.lineTo(x1 - Math.cos(a + 0.45) * head, y1 - Math.sin(a + 0.45) * head);
  g.closePath();
  g.fillStyle = color;
  g.fill();
}
// 값 → 화면 좌표(그래프 칸 하나). plot(g, {x,y,w,h, x0,x1,y0,y1, xt:[눈금], yt:[눈금], xl, yl})
export function plot(g, o) {
  const X = (v) => o.x + ((v - o.x0) / (o.x1 - o.x0)) * o.w;
  const Y = (v) => o.y + o.h - ((v - o.y0) / (o.y1 - o.y0)) * o.h;
  const size = o.size || 12;
  (o.yt || []).forEach((v) => {
    const [n, l] = Array.isArray(v) ? v : [v, String(v)];
    line(g, [[o.x, Y(n)], [o.x + o.w, Y(n)]], { color: C.grid, lw: 1, cap: 'butt' });
    text(g, l, o.x - 7, Y(n), { size, color: C.mute, align: 'right' });
  });
  (o.xt || []).forEach((v) => {
    const [n, l] = Array.isArray(v) ? v : [v, String(v)];
    text(g, l, X(n), o.y + o.h + size + 1, { size, color: C.mute, align: 'center' });
  });
  line(g, [[o.x, o.y + o.h], [o.x + o.w, o.y + o.h]], { color: C.line, lw: 1, cap: 'butt' });
  if (o.title) text(g, o.title, o.x, o.y - size, { size: size + 1, color: C.fg, weight: 600 });
  return { X, Y };
}
