// 탐라탐락 원본 src/tourist-spots.ts · src/itinerary.ts를 그대로 불러와 돌리는 예제 — 합성 입력 · 예시 값
//   node --no-warnings demo.mjs   (Node 22.18 이상 — TypeScript의 타입만 지우고 실행)
// 관광지 좌표와 방문객 수는 저장소에 기록된 제주관광빅데이터플랫폼 응답 스냅샷(2026-08-07)이다. 현재 위치 · GPS 오차 · AI 응답은 만든 값이다.
import { readFileSync } from 'node:fs';
import { distanceKm, pickSpotsWithinRadius } from './src/tourist-spots.ts';
import { buildFallbackItinerary, mergeAIItinerary } from './src/itinerary.ts';

const spots = JSON.parse(readFileSync(new URL('./src/jeju-bigdata-tourist-spots.json', import.meta.url), 'utf8')).items;
const cityHall = { name: '제주시청', lat: 33.4996, lng: 126.5312 };
const wide = (s) => [...String(s)].reduce((n, c) => n + (c > '\u2e7f' ? 2 : 1), 0);
const L = (s, n) => String(s) + ' '.repeat(Math.max(0, n - wide(s)));
const R = (s, n) => ' '.repeat(Math.max(0, n - wide(s))) + String(s);

// page.tsx는 화면 파일이라 여기서 부를 수 없다 — 거리 함수는 같은 식의 원본 distanceKm을 쓰고, 판정 한 줄(1353 · 1355줄)만 옮겨 적었다
console.log('=== arrive ===');
const seongsan = spots.find((s) => s.title === '성산일출봉');
console.log(L('성산일출봉에서', 18) + R('거리(m)', 9) + R('오차(m)', 9) + R('반경(m)', 9) + '  판정');
for (const [name, north, accuracy] of [
  ['북쪽 60 m쯤', 0.00054, 20],
  ['북쪽 149 m쯤', 0.00134, 20],
  ['북쪽 160 m쯤', 0.00144, 20],
  ['북쪽 160 m쯤', 0.00144, 200],
  ['북쪽 2 km쯤', 0.018, 200],
]) {
  const d = distanceKm(seongsan.lat + north, seongsan.lng, seongsan.lat, seongsan.lng) * 1000;
  const r = Math.max(150, accuracy || 0);
  console.log(L(name, 18) + R(d.toFixed(1), 9) + R(accuracy, 9) + R(r, 9) + '  ' + (d <= r ? '도착 · 미션 해금' : '아직'));
}

console.log('=== route ===');
console.log(L('제주시청에서', 14) + R('반경 안', 8) + '  가까운 순서로 이은 추천');
for (const km of [5, 15, 30, 60]) {
  const all = pickSpotsWithinRadius(spots, cityHall, km, 99, () => 0.5);
  const route = pickSpotsWithinRadius(spots, cityHall, km, 4, () => 0.5);
  console.log(L(`${km} km`, 14) + R(all.length + '곳', 8) + '  ' + route.map((s) => s.title).join(' > '));
}

console.log('=== guard ===');
const stops = pickSpotsWithinRadius(spots, cityHall, 60, 3, () => 0.5).map(({ id, title, lat, lng }) => ({ id, name: title, lat, lng }));
const input = { date: '2026-08-15', endDate: '2026-08-16', startTime: '09:30', theme: '제주 설화', pace: 'balanced', center: cityHall, stops };
const show = (p) => p.stops.map((s) => `${s.date.slice(5)} ${s.time} ${s.name} ${s.durationMinutes}분`);
const ai = { stops: [
  { id: stops[0].id, date: '2026-08-15', time: '10:00', durationMinutes: 600 },
  { id: 'made-up', date: '2026-08-15', time: '12:00', durationMinutes: 60 },
  { id: stops[0].id, date: '2026-08-15', time: '14:00', durationMinutes: 60 },
  { id: stops[1].id, date: '2026-08-20', time: '15:30', durationMinutes: 50 },
  { id: stops[2].id, date: '2026-08-16', time: '아침', durationMinutes: 50 },
] };
console.log('AI 응답 5칸 (없는 장소 · 중복 · 기간 밖 · 틀린 시각을 섞음)');
for (const s of show(mergeAIItinerary(input, ai))) console.log('  ' + s);
console.log('쓸 칸이 없는 응답: ' + mergeAIItinerary(input, { stops: [ai.stops[1]] }));
console.log('거리 기반 대체 일정');
for (const s of show(buildFallbackItinerary(input))) console.log('  ' + s);
