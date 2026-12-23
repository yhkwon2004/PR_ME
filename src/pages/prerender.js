// 빌드할 때만 쓴다(vite.config.js가 runnerImport로 부른다): 모든 페이지의 본문을 HTML 글로 그려 돌려준다.
// 브라우저가 쓰는 것과 같은 그리기 코드(site.js)라서, 스크립트가 온 뒤의 화면과 글자 하나 다르지 않다
import { projects } from '../data/projects.js';
import { renderPage } from './site.js';
import { bootAgenda, bootLinks } from './boot.js';

const pages = {};
for (const name of ['works', 'awards', 'skills', 'resume']) pages[`/${name}`] = await renderPage({ name, cat: 'all' });
for (const p of projects) pages[p.path] = await renderPage({ name: 'detail', id: p.id });
export { pages };
export const boot = { agenda: bootAgenda(), links: bootLinks() };
