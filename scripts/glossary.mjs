// 용어집(/glossary) 데이터 손질: src/data/glossary.json을 검사 · 정렬하고, 필름 첫 화면에 실어 보내는 작은 색인
// src/data/glossary-index.json(용어 수 · 용어 이름표 · 프로젝트 → 용어)을 다시 쓴다.
//
//   node scripts/glossary.mjs                 검사 → 분야 · 용어 순으로 정렬 → glossary.json · glossary-index.json 쓰기
//   node scripts/glossary.mjs --check         쓰지 않고 검사만(정렬 · 색인이 최신이 아니면 실패)
//   node scripts/glossary.mjs --merge <dir>   <dir>/*.json(용어 배열 여러 개)을 합쳐 glossary.json을 새로 쓴다
//
// 검사: 필수 항목 · id(소문자-하이픈, 겹치지 않음) · 분야 · 수식(`$…$`) · 이어진 용어(없는 id · 자기 자신 · 겹침은 빼고 알린다) ·
// 쓰인 프로젝트(projects.json에 있고 숨기지 않은 것만 — 없으면 실패)
import { readFileSync, writeFileSync, readdirSync, existsSync } from 'node:fs';
import { resolve, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const DATA = resolve(ROOT, 'src/data/glossary.json');
const INDEX = resolve(ROOT, 'src/data/glossary-index.json');
const KEYS = ['id', 'term', 'en', 'cat', 'short', 'principle', 'formulas', 'example', 'uses', 'related', 'refs'];
// 분야 순서 — src/data/glossary.js의 GL_CATS와 같은 순서
const CATS = ['ai', 'robotics', 'systems'];

const args = process.argv.slice(2);
const check = args.includes('--check');
const mergeAt = args.indexOf('--merge');
const errors = [];
const notes = [];

let list;
if (mergeAt >= 0) {
  const dir = resolve(args[mergeAt + 1] || '');
  const files = readdirSync(dir).filter((f) => f.endsWith('.json')).sort();
  list = files.flatMap((f) => JSON.parse(readFileSync(join(dir, f), 'utf8')));
  notes.push(`합침: ${files.join(' · ')} → 용어 ${list.length}개`);
} else list = JSON.parse(readFileSync(DATA, 'utf8'));

const projects = JSON.parse(readFileSync(resolve(ROOT, 'src/data/projects.json'), 'utf8'));
const shown = new Set(projects.filter((p) => !p.hidden).map((p) => p.id));

// 항목 순서를 맞춘다(모르는 항목은 실패 — 화면이 쓰지 않는 칸이 데이터에 남지 않게)
const seen = new Set();
list = list.map((e, k) => {
  const at = `#${k + 1} ${e.id || '(id 없음)'}`;
  for (const key of Object.keys(e)) if (!KEYS.includes(key)) errors.push(`${at}: 모르는 항목 '${key}'`);
  for (const key of ['id', 'term', 'cat', 'short']) if (!e[key] || typeof e[key] !== 'string') errors.push(`${at}: '${key}'가 비었습니다`);
  if (e.id && !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(e.id)) errors.push(`${at}: id는 소문자 · 숫자 · 하이픈만`);
  if (seen.has(e.id)) errors.push(`${at}: id가 겹칩니다`);
  seen.add(e.id);
  if (!CATS.includes(e.cat)) errors.push(`${at}: 분야 '${e.cat}'는 ${CATS.join(' · ')} 중 하나여야 합니다`);
  const out = {};
  for (const key of KEYS) out[key] = e[key] ?? (['principle', 'formulas', 'uses', 'related', 'refs'].includes(key) ? [] : '');
  for (const f of out.formulas) if (!/^\$[^$]+\$/.test(f.m || '')) errors.push(`${at}: 수식 '${f.m}'은 $…$로 적습니다`);
  for (const u of out.uses) if (!shown.has(u.project)) errors.push(`${at}: 쓰인 프로젝트 '${u.project}'가 없거나 숨긴 프로젝트입니다`);
  for (const r of out.refs) if (!/^https?:\/\//.test(r.url || '')) errors.push(`${at}: 참고 문헌 주소가 없습니다(${r.label})`);
  return out;
});
// 이어진 용어: 없는 id · 자기 자신 · 겹침은 빼고 알린다
for (const e of list) {
  const keep = [];
  for (const r of e.related) {
    if (r === e.id || !seen.has(r) || keep.includes(r)) notes.push(`${e.id}: 이어진 용어 '${r}'를 뺐습니다`);
    else keep.push(r);
  }
  e.related = keep;
}
if (errors.length) {
  console.error(errors.join('\n'));
  process.exit(1);
}

// 분야 순서 → 용어(한국어 정렬: 숫자 → 한글 → 로마자)
const ko = new Intl.Collator('ko');
list.sort((a, b) => CATS.indexOf(a.cat) - CATS.indexOf(b.cat) || ko.compare(a.term, b.term) || a.id.localeCompare(b.id));

// 칩에 쓰는 짧은 이름: 끝의 괄호 풀이는 떼고(인스턴스 세그멘테이션 (Mask R-CNN · SAM) → 인스턴스 세그멘테이션),
// 괄호 안이 약어 하나면 이름 뒤에 붙인다(합성곱 신경망 (CNN) → 합성곱 신경망 CNN). 이름이 이미 로마자면(YOLO (YOLOv2)) 떼기만
const label = (e) => {
  const m = e.term.match(/^(.*?)\s*\(([^()]*)\)\s*$/);
  if (!m) return e.term;
  const [, base, inner] = m;
  const flat = (s) => s.replace(/[\s-]/g, '').toLowerCase();
  if (/^[A-Za-z0-9][A-Za-z0-9-]{1,11}$/.test(inner) && /[가-힣]/.test(base) && flat(inner) !== flat(e.en)) return `${base} ${inner}`;
  return base;
};
const index = {
  count: list.length,
  labels: Object.fromEntries(list.map((e) => [e.id, label(e)])),
  projects: {},
};
for (const e of list) for (const u of e.uses) if (!(index.projects[u.project] || []).includes(e.id)) (index.projects[u.project] ||= []).push(e.id);
index.projects = Object.fromEntries(Object.entries(index.projects).sort(([a], [b]) => a.localeCompare(b)));

const dataText = `${JSON.stringify(list, null, 2)}\n`;
const indexText = `${JSON.stringify(index)}\n`;
const formulas = list.reduce((n, e) => n + e.formulas.length, 0);
const summary = `용어 ${list.length}개(${CATS.map((c) => `${c} ${list.filter((e) => e.cat === c).length}`).join(' · ')}) · 수식 ${formulas}개 · 쓰인 프로젝트 ${Object.keys(index.projects).length}개`;
if (notes.length) console.log(notes.join('\n'));
if (check) {
  const stale = [];
  if (!existsSync(DATA) || readFileSync(DATA, 'utf8') !== dataText) stale.push('glossary.json(정렬 · 항목 순서)');
  if (!existsSync(INDEX) || readFileSync(INDEX, 'utf8') !== indexText) stale.push('glossary-index.json');
  if (stale.length) {
    console.error(`최신이 아닙니다: ${stale.join(' · ')} — node scripts/glossary.mjs 를 실행하세요`);
    process.exit(1);
  }
  console.log(`OK — ${summary}`);
} else {
  writeFileSync(DATA, dataText);
  writeFileSync(INDEX, indexText);
  console.log(`썼습니다 — ${summary}`);
}
