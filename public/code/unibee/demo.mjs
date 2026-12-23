// 유니비 원본 lib/pickle.ts · contests.ts · calendar.ts를 그대로 불러와 돌리는 예제 — 합성 입력 · 예시 값
//   node --no-warnings demo.mjs
// 원본 파일은 고치지 않는다. 이 폴더에 없는 두 가지만 가짜 모듈로 대신한다.
//   zod                    형식 검사 라이브러리 — 검사 없이 받은 값을 그대로 돌려준다
//   ../data/contests.json  실제 공고 목록 — 아래 EXISTING 한 건으로 대신한다
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import module from 'node:module';

const EXISTING = [{
  id: 'a', title: '제1회 예시 공모전', organizer: '예시기관', url: 'https://example.com/a?id=1',
  category: '기타', audiences: [], attachments: [], postedAt: '2026-12-01', endsAt: '2027-01-15',
}];
const ZOD = `const any = new Proxy(() => {}, {
  get: (_, key) => key === 'parse' ? (value) => value : typeof key === 'symbol' ? undefined : any,
  apply: () => any,
});
export const z = any;`;
const FAKE = { 'fake:zod': ZOD, 'fake:data': `export default ${JSON.stringify(EXISTING)};` };

module.registerHooks({
  resolve(name, context, next) {
    if (name === 'zod') return { url: 'fake:zod', shortCircuit: true };
    if (name.endsWith('data/contests.json')) return { url: 'fake:data', shortCircuit: true };
    if (name === './contests') return next('./contests.ts', context);
    return next(name, context);
  },
  load(url, context, next) {
    if (FAKE[url]) return { format: 'module', source: FAKE[url], shortCircuit: true };
    if (!url.endsWith('.ts')) return next(url, context);
    const source = readFileSync(fileURLToPath(url), 'utf8');
    return { format: 'module', source: module.stripTypeScriptTypes(source, { mode: 'transform' }), shortCircuit: true };
  },
});

const { planPickleImport } = await import('./src/pickle.ts');
const { contestStatus, daysUntil } = await import('./src/contests.ts');
const { monthWeeks, shiftMonth } = await import('./src/calendar.ts');

// ── 1. 한 건씩 늘려 가며 넣어 보고, 어느 쪽 숫자가 늘었는지로 판정을 읽는다 ──
const snapshot = { contests: [], checkedAt: {}, pickleContests: [], supplements: {} };
const batch = [
  ['주소에 추적 값만 붙음', '제1회 예시 공모전', 'https://example.com/a?utm_source=x&id=1#top', '2027-01-15'],
  ['다른 사이트 · 같은 마감', '제1회  예시 공모전!', 'https://example.org/7', '2027-01-15'],
  ['다른 사이트 · 다른 마감', '제1회 예시 공모전', 'https://example.org/8', '2027-02-15'],
  ['처음 보는 공고', '두 번째 예시', 'https://example.com/b', '2027-01-20'],
  ['묶음 안에서 같은 주소', '두 번째 예시', 'https://example.com/b/', '2027-01-20'],
].map(([memo, title, url, endsAt]) => ({ memo, title, url, endsAt }));

console.log('=== 중복 판정 ===');
const count = (plan) => [plan.updated, plan.duplicates.length, plan.created, plan.accepted.length];
let before = [0, 0, 0, 0];
for (let n = 1; n <= batch.length; n++) {
  const now = count(planPickleImport(snapshot, batch.slice(0, n)));
  const kind = now[0] > before[0] ? '갱신' : now[1] > before[1] ? '건너뜀(중복)' : now[2] > before[2] ? '새 공고' : '앞 항목에 합침';
  console.log(`${n}  ${batch[n - 1].memo} → ${kind}`);
  before = now;
}
console.log(`합계: 갱신 ${before[0]} · 중복 ${before[1]} · 새 공고 ${before[2]} · 저장 ${before[3]}`);

// ── 2. 자정 1초 전후 ──
console.log('=== 마감 계산 ===');
const moments = [['23일 23:59:59', new Date('2026-12-23T14:59:59Z')], ['24일 00:00:00', new Date('2026-12-23T15:00:00Z')]];
const cases = [
  ['마감 12-23', { endsAt: '2026-12-23' }],
  ['마감 12-23 18:00', { endsAt: '2026-12-23T18:00' }],
  ['접수 12-24 – 12-30', { startsAt: '2026-12-24', endsAt: '2026-12-30' }],
];
for (const [when, now] of moments) {
  console.log(`한국시간 ${when}`);
  for (const [name, contest] of cases) {
    console.log(`  ${name} → ${contestStatus(contest, now)} · 남은 날 ${daysUntil(contest.endsAt, now)}`);
  }
}

// ── 3. 달력 ──
console.log('=== 달력 ===');
console.log('2027년 1월(일요일 시작)');
for (const week of monthWeeks('2027-01-15')) console.log(`  ${week[0]}  ${week.map((day) => day.slice(8)).join(' ')}`);
console.log(`1월 31일 + 한 달 → ${shiftMonth('2027-01-31', 1)}`);
console.log(`윤년 1월 31일 + 한 달 → ${shiftMonth('2028-01-31', 1)}`);
