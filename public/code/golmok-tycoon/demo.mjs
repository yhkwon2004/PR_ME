// 골목 장사왕 원본 src/game/sim.ts · src/world/items.ts를 그대로 불러와 돌리는 예제 — 합성 입력 · 예시 값
//   node --no-warnings demo.mjs   (Node 22.18 이상 — TypeScript의 타입만 지우고 실행)
// 원본 파일은 고치지 않는다. Vite가 해 주던 경로 찾기('@/lib/rng' · './data')만 아래 훅이 대신한다.
import module from 'node:module';

const SRC = new URL('./src/', import.meta.url);
module.registerHooks({
  resolve(id, ctx, next) {
    if (id.startsWith('@/')) return next(new URL(id.slice(2) + '.ts', SRC).href, ctx);
    if (id.startsWith('./') && !/\.\w+$/.test(id)) return next(new URL(id + '.ts', ctx.parentURL).href, ctx);
    return next(id, ctx);
  },
});
const { simulateDay, generateRivals } = await import('./src/game/sim.ts');
const { PRODUCT_PRESETS } = await import('./src/game/data.ts');
const { buyPrice, sellPrice, itemInfo } = await import('./src/world/items.ts');

const wide = (s) => [...String(s)].reduce((n, c) => n + (c > '\u2e7f' ? 2 : 1), 0);
const L = (s, n) => String(s) + ' '.repeat(Math.max(0, n - wide(s)));
const R = (s, n) => ' '.repeat(Math.max(0, n - wide(s))) + String(s);
const won = (v) => Math.round(v).toLocaleString('en-US');

// 예시 가게: 음식점, 상품 네 가지, 인지도 50 · 평판 3.6, 설비 1단계
const seed = 20261108;
const region = { sido: '서울', gu: '마포구', dong: '망원동' };
const products = PRODUCT_PRESETS.food.map((p, i) => ({ ...p, id: `p${i}`, stock: 0 }));
const stats = { cash: 3000000, reputation: 3.6, awareness: 50, equipment: 1, staff: 0, interior: 0, totalProfit: 0, xp: 0 };
const skills = Object.fromEntries(['marketing', 'digital', 'cost', 'tax', 'labor', 'hygiene', 'service', 'support', 'ops'].map((k) => [k, 0]));
const rivals = generateRivals({ seed, tier: 0, region, biz: 'food' });
const day = (mul, marketing) =>
  simulateDay({
    seed, day: 1, date: '2026-11-08', weekday: 0, tier: 0, biz: 'food', stats, products, rivals, skills, buff: 0, lessonsToday: 0,
    shopName: '내 가게',
    decision: { prices: Object.fromEntries(products.map((p) => [p.id, p.price * mul])), plan: Object.fromEntries(products.map((p) => [p.id, 30])), marketing },
  }).result;

console.log('=== demand ===');
console.log(L('같은 날 · 같은 이웃 7곳', 26) + R('손님', 6) + R('놓침', 6) + R('이익(원)', 10) + R('순위', 6));
for (const [name, mul, mk] of [
  ['가격 80%', 0.8, []],
  ['가격 100%', 1, []],
  ['가격 100% + SNS · 지도', 1, ['sns', 'map']],
  ['가격 120%', 1.2, []],
  ['가격 150%', 1.5, []],
]) {
  const r = day(mul, mk);
  console.log(L(name, 26) + R(r.customers, 6) + R(r.lostCustomers, 6) + R(won(r.profit), 10) + R(r.rank + '위', 6));
}
const base = day(1, ['sns', 'map']);
console.log(`동네 손님 ${base.marketSize}명 · 받을 수 있는 손님 ${base.capacity}명 · 날씨 ${base.weather}`);

console.log('=== rank ===');
console.log(R('순위', 4) + '  ' + L('가게', 16) + R('이익(원)', 10) + R('평판', 6) + R('손님', 6) + R('점수', 6));
for (const l of base.table) console.log(R(l.rank, 4) + '  ' + L(l.name, 16) + R(won(l.profit), 10) + R(l.reputation.toFixed(2), 6) + R(l.customers, 6) + R(l.score, 6));
const s = base.scoreParts;
console.log(`내 가게 = 이익 ${s.profit} + 평판 ${s.reputation} + 손님 ${s.share} + 성장 ${s.growth}`);

console.log('=== price ===');
const days = ['11-05', '11-06', '11-07', '11-08', '11-09'];
console.log(L('살 때(원)', 14) + R('기준가', 8) + days.map((d) => R(d, 8)).join(''));
for (const id of ['cabbage', 'rice', 'coffee', 'meat', 'milk']) {
  const it = itemInfo(id);
  console.log(L(it.name, 14) + R(it.price, 8) + days.map((d) => R(buyPrice(`2026-${d}`, id), 8)).join(''));
}
console.log(L('배추 팔 때', 14) + R('60%', 8) + days.map((d) => R(sellPrice(`2026-${d}`, 'cabbage'), 8)).join(''));
