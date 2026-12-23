// 알고리즘 · 구현: 본문(코드 · 실행 결과)은 그 프로젝트의 상세 · 슬라이드에 들어설 때 받는다(projects.js loadDetail).
// 어느 프로젝트에 몇 개가 있는지(algos-index.json)만 처음부터 안다. 두 파일 모두 scripts/algos.mjs가 public/code/<id>/로 만든다
import INDEX from './algos-index.json';
import { byId } from './projects.js';

export const algoCount = (id) => INDEX[id] || 0;
export const algosOf = (id) => byId(id)?.algos || [];
