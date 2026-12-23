// 움직이는 설명 화면의 계산이 사이트에 실린 코드(public/code)의 결과와 같은지 확인한다: node scripts/demos/check.mjs [id]
// src/demos/<id>.js 의 계산 함수를 불러 src/demos/data/<id>.json 의 expect(원본 코드를 돌려 얻은 답)와 견준다.
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runnerImport } from 'vite';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const only = process.argv[2];
let bad = 0;
export const near = (a, b, e = 1e-3) => Math.abs(a - b) <= e;
for (const f of readdirSync(resolve(ROOT, 'scripts/demos')).filter((x) => /\.check\.mjs$/.test(x)).sort()) {
  const id = f.replace('.check.mjs', '');
  if (only && only !== id) continue;
  const data = resolve(ROOT, `src/demos/data/${id}.json`);
  const { module: demo } = await runnerImport(`/src/demos/${id}.js`, { root: ROOT, configFile: false, logLevel: 'error' });
  const { default: check } = await import(`./${f}`);
  const fails = check(demo, existsSync(data) ? JSON.parse(readFileSync(data, 'utf8')) : null, near).filter(([, ok]) => !ok);
  // 모든 그림: 어느 시각 · 어느 크기에서도 오류 없이 그려지는지(가짜 캔버스)
  const g = new Proxy({}, { get: (t, k) => (k === 'measureText' ? (s) => ({ width: String(s).length * 7 }) : t[k] ?? (() => {})), set: (t, k, v) => ((t[k] = v), true) });
  const opts = (demo.default.choices || []).reduce((a, c) => a.flatMap((o) => c.options.map(([v]) => ({ ...o, [c.key]: v }))), [{}]);
  for (const o of opts) {
    const sim = demo.default.create(o);
    for (let k = 0; k <= 60; k++) for (const [w, h, sm] of [[1094, 1094 / demo.default.ratio, false], [350, 350 / (demo.default.ratioSm || demo.default.ratio), true]]) sim.draw(g, { w, h, sm, p: k / 60 }), sim.read?.(k / 60);
  }
  bad += fails.length;
  console.log(fails.length ? 'FAIL' : 'ok  ', id, fails.map(([n, , x]) => `${n} ${x ?? ''}`).join(' | '));
}
process.exit(bad ? 1 : 0);
