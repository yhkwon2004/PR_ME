// 알고리즘 · 구현 데이터(algos.json — 코드 · 실행 결과까지 약 95KB)는 그 프로젝트의 상세 · 슬라이드에 들어설 때만 받는다(site.js apply가
// 기다린다) — 필름 첫 화면의 짐을 늘리지 않게. 어느 프로젝트에 몇 개가 있는지(algos-index.json)만 처음부터 안다.
// 두 파일 모두 scripts/algos.mjs가 public/code/<id>/로 만든다
import INDEX from './algos-index.json';

let data = null;
export const algoCount = (id) => INDEX[id] || 0;
export const algosReady = () => !!data;
export const loadAlgos = () => (data ? Promise.resolve(data) : import('./algos.json').then((m) => (data = m.default)));
export const algosOf = (id) => (data && Array.isArray(data[id]) ? data[id] : []);
