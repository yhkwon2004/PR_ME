// 창 크기 · 글꼴 도착에 맞춰 다시 재는 일을 한곳에서 — 그림 한 장에 한 번만(rAF로 모아서), 등록한 순서대로.
// 창을 끌어 크기를 바꾸는 동안 resize가 여러 번 와도 재기 · 쓰기는 그림마다 한 번이고, 글꼴 조각(한글은 20여 개)이
// 연달아 도착해도(loadingdone) 다시 재기는 그림마다 한 번이다.

const resizeFns = [];
let resizeQ = 0;
function runResize() {
  resizeQ = 0;
  for (const f of resizeFns.slice()) f();
}
// fn을 등록하고, 떼어 내는 함수를 돌려준다
export function onResize(fn) {
  if (!resizeFns.length) addEventListener('resize', () => resizeQ || (resizeQ = requestAnimationFrame(runResize)), { passive: true });
  resizeFns.push(fn);
  return () => {
    const i = resizeFns.indexOf(fn);
    if (i >= 0) resizeFns.splice(i, 1);
  };
}

const fontFns = [];
let fontQ = 0;
function runFonts() {
  fontQ = 0;
  for (const f of fontFns.slice()) f();
}
// 글꼴 조각이 새로 도착할 때마다(document.fonts의 loadingdone) — 그림마다 한 번
export function onFontsLoaded(fn) {
  if (!document.fonts?.addEventListener) return () => {};
  if (!fontFns.length) document.fonts.addEventListener('loadingdone', () => fontQ || (fontQ = requestAnimationFrame(runFonts)));
  fontFns.push(fn);
  return () => {
    const i = fontFns.indexOf(fn);
    if (i >= 0) fontFns.splice(i, 1);
  };
}
