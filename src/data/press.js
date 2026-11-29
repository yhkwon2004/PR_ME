// 언론 보도 — 대학 · 사업단 공식 기사, 학보 인터뷰, 같은 소식을 실은 언론사 기사와 기사 사진.
// 한 소식(story)을 여러 매체가 실으면 press.json에서 같은 story 키로 묶는다 — 화면에는 소식마다 한 덩어리로,
// '어디 어디에 실렸는지'(매체 · 그 기사의 제목 · 날짜 · 원문 링크)를 함께 보인다. 요약 · 소개 글은 쓰지 않고 기사 제목을 그대로 쓴다.
import raw from './press.json';
import { byId } from './projects.js';

const src = (f) => (f.startsWith('/') ? f : `/${f}`);

// 인터뷰(type: 'interview')는 사진이 없을 수 있다 — 소식 덱의 맨 앞에 두고, 카드는 활자 표지로.
// qa: [{ q, a }] — 질문과 답을 채우면 덱 설명 줄과 카드에 그대로 나온다(지어내지 않고 기사에서 옮긴다)
// headline: 그 기사의 제목(originalTitle — 없으면 title이 곧 기사 제목)
const ARTICLES = raw.map((a, order) => ({
  ...a,
  order, // press.json의 차례 — 소식의 첫 기사(대표 기사)를 정한다
  story: a.story || a.id,
  headline: a.originalTitle || a.title,
  interview: a.type === 'interview',
  qa: a.qa || [],
  year: (a.date || '').slice(0, 4),
  project: a.project ? byId(a.project) || null : null,
  image: a.image ? { ...a.image, src: src(a.image.file), thumb: src(a.image.file).replace(/\.webp$/, '.thumb.webp') } : null,
}));

// 기사 하나하나(인터뷰 먼저, 그다음 최신 순) — 기사 수를 셀 때
export const PRESS = [...ARTICLES].sort((a, b) => b.interview - a.interview || (b.date || '').localeCompare(a.date || '') || a.order - b.order);
// 보도한 매체 수(같은 매체의 여러 기사는 한 곳)
export const OUTLETS = new Set(ARTICLES.map((a) => a.publisher)).size;

// 소식: 같은 story의 기사 묶음 — 대표 기사(press.json에서 그 소식의 첫 기사 · 보통 대학 공식 기사)가 앞, 나머지는 날짜 · 차례 순.
// 날짜 · 제목 · 사진은 대표 기사의 것, 프로젝트는 묶음 안의 첫 프로젝트
export const STORIES = (() => {
  const map = new Map();
  ARTICLES.forEach((a) => (map.get(a.story) || map.set(a.story, []).get(a.story)).push(a));
  return [...map.entries()]
    .map(([id, list]) => {
      const lead = list[0];
      const rest = list.slice(1).sort((a, b) => (a.date || '').localeCompare(b.date || '') || a.order - b.order);
      const items = [lead, ...rest];
      return {
        id,
        lead,
        items,
        date: lead.date,
        year: lead.year,
        headline: lead.headline,
        interview: lead.interview,
        qa: lead.qa,
        image: items.find((a) => a.image)?.image || null,
        project: items.find((a) => a.project)?.project || null,
        outlets: new Set(items.map((a) => a.publisher)).size,
      };
    })
    .sort((a, b) => b.interview - a.interview || (b.date || '').localeCompare(a.date || '') || a.lead.order - b.lead.order);
})();

// 이 프로젝트를 다룬 소식(묶음 안에 그 프로젝트의 기사가 하나라도 있으면)
export const storiesOf = (id) => STORIES.filter((s) => s.items.some((a) => a.project?.id === id));
export const pressOf = (id) => PRESS.filter((a) => a.project?.id === id);
export const storyOf = (id) => STORIES.find((s) => s.id === id || s.items.some((a) => a.id === id)) || null;
