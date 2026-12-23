// 빌드할 때 내용 데이터를 화면이 필요로 하는 만큼으로 나눈다(vite.config.js가 쓰는 플러그인).
//  · virtual:briefs-lite   — 첫 묶음에 들어가는 요약(기간 · 팀 · 역할 · 슬라이드를 권할 만큼 내용이 있는지)만
//  · virtual:detail-map    — { 프로젝트 id: () => import(그 프로젝트의 본문) }
//  · virtual:detail/<id>   — 그 프로젝트의 요약 전문(brief) · 기술 노트(tech) · 알고리즘(algos). 상세 · 슬라이드에 들어설 때만 받는다
// 원본은 그대로 src/data/briefs.json · algos.json 두 파일이다 — 고치면 여기서 다시 나눈다.
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { resolve } from 'node:path';

const LITE = 'virtual:briefs-lite';
const MAP = 'virtual:detail-map';
const ONE = 'virtual:detail/';
// 본문 글꼴(KYH Sans — scripts/fonts.py)에 없는 한글이 글에 생기면 원본 Pretendard 조각을 함께 싣고 알린다. 없으면 빈 모듈
const FONT = 'virtual:font-fallback';

function fontGaps(root) {
  const css = readFileSync(resolve(root, 'src/styles/fonts.css'), 'utf8');
  const ranges = [...css.matchAll(/U\+([0-9A-F]+)(?:-([0-9A-F]+))?/g)].map((m) => [parseInt(m[1], 16), parseInt(m[2] || m[1], 16)]);
  const text = ['projects', 'awards', 'press', 'briefs', 'algos', 'glossary']
    .map((f) => resolve(root, `src/data/${f}.json`))
    .filter(existsSync)
    .concat(existsSync(resolve(root, 'src/demos')) ? readdirSync(resolve(root, 'src/demos')).filter((f) => f.endsWith('.js')).map((f) => resolve(root, 'src/demos', f)) : [])
    .map((f) => readFileSync(f, 'utf8'))
    .join('');
  return [...new Set(text.match(/[가-힣]/g) || [])].filter((c) => !ranges.some(([a, b]) => c.codePointAt(0) >= a && c.codePointAt(0) <= b));
}

const filled = (v) => (Array.isArray(v) ? v.length > 0 : typeof v === 'string' ? !!v.trim() : !!v);
// 발표 슬라이드를 권할 만큼 내용이 있는지: 문제 · 솔루션 · 기여 · 문제 해결 · 결과 · 배운 점 중 둘 이상
const deckWorthy = (b) => [b.problem, b.solution, b.contribution, b.troubles, b.results, b.learned].filter(filled).length >= 2;

export function contentSplit(root) {
  const file = (f) => resolve(root, 'src/data', f);
  const read = (f) => (existsSync(file(f)) ? JSON.parse(readFileSync(file(f), 'utf8')) : {});
  const ids = () => {
    const known = new Set(read('projects.json').map((p) => p.id));
    return [...new Set([...Object.keys(read('briefs.json')), ...Object.keys(read('algos.json'))])].filter((id) => known.has(id));
  };
  return {
    name: 'portfolio-content-split',
    resolveId(id) {
      if (id === LITE || id === MAP || id === FONT || id.startsWith(ONE)) return `\0${id}`;
    },
    load(id) {
      if (id[0] !== '\0') return;
      const name = id.slice(1);
      if (name === FONT) {
        const gaps = fontGaps(root);
        if (!gaps.length) return 'export default 0';
        this.warn(`본문 글꼴에 없는 글자 ${gaps.length}개(${gaps.slice(0, 20).join('')}) — python3 scripts/fonts.py 를 실행하세요(그동안은 원본 글꼴 조각으로 보입니다)`);
        return "import 'pretendard/dist/web/variable/pretendardvariable-dynamic-subset.css'; export default 1";
      }
      if (name !== LITE && name !== MAP && !name.startsWith(ONE)) return;
      ['briefs.json', 'algos.json', 'projects.json'].forEach((f) => this.addWatchFile(file(f)));
      if (name === LITE) {
        const out = {};
        for (const [k, b] of Object.entries(read('briefs.json'))) out[k] = { period: b.period, team: b.team, role: b.role, deck: deckWorthy(b) };
        return `export default ${JSON.stringify(out)}`;
      }
      if (name === MAP) return `export default {\n${ids().map((k) => `  ${JSON.stringify(k)}: () => import(${JSON.stringify(ONE + k)}),`).join('\n')}\n}`;
      const k = name.slice(ONE.length);
      const { tech = null, ...brief } = read('briefs.json')[k] || {};
      return `export default ${JSON.stringify({ brief: Object.keys(brief).length ? brief : null, tech, algos: read('algos.json')[k] || [] })}`;
    },
  };
}
