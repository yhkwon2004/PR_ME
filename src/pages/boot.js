// 부팅 화면의 발표 순서(장면의 chapter에서)와 바로 보기 줄(숫자는 데이터에서)
import { scenes } from '../content.js';
import { projects } from '../data/projects.js';
import { AWARDS } from '../data/awards.js';

export function bootAgenda() {
  const seen = new Map();
  scenes.forEach((s) => s.chapter && !seen.has(s.chapter[0]) && seen.set(s.chapter[0], s.chapter[1]));
  return [...seen].map(([no, ko]) => `<li><b>${no}</b>${ko}</li>`).join('');
}

export const bootLinks = () =>
  [
    ['/works', '프로젝트', projects.length],
    ['/awards', '수상', AWARDS.length],
    ['/resume', '이력서 한 장', ''],
  ]
    .map(([href, label, n]) => `<a href="${href}" data-link>${label}${n !== '' ? `<b>${n}</b>` : ''}</a>`)
    .join('');
