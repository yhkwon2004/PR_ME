#!/usr/bin/env node
// 기술 노트의 '알고리즘 · 구현' 데이터를 만든다 — public/code/<프로젝트 id>/algo.json(알고리즘 명세) + 그 폴더의 실제 코드에서
// 보여 줄 부분(# [region:이름] … # [end:이름])을 원래 줄 번호와 함께 떼고, 코드를 실제로 실행해(python3 -I) 출력의
// '=== 이름 ===' 구간을 실행 결과로 붙여 src/data/algos.json에 쓴다. 사이트 빌드(Vercel)에는 Python이 없어도 되게, 결과를 저장소에 둔다.
//
//   node scripts/algos.mjs            # 전부 다시 만들기(코드를 고쳤으면 꼭 다시 — 화면의 코드 · 결과가 파일과 같아야 한다)
//   node scripts/algos.mjs --check    # 다시 만든 결과가 저장된 algos.json과 같은지만 확인(다르면 종료 코드 1)
//
// 저장소 원본 코드: code에 region 대신 lines('40-62')와 repo(그 커밋의 GitHub 파일 주소 — …/blob/<커밋>/<경로>)를 적으면, 원본을 한 글자도 고치지 않고
// public/code/<id>/ 아래에 둔 사본에서 그 줄을 떼어 '원본' 표시 · 원본 줄 번호로 보인다. 실행은 .py(python3 -I) · .mjs(node) 둘 다 된다
//
// 한도(화면 폭 · 휴대폰): 보여 줄 코드 26줄 · 한 줄 76자, 실행 결과 구간 12줄 · 한 줄 64자 — 넘으면 경고
import { readFileSync, writeFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const CODE = join(ROOT, 'public', 'code');
const OUT = join(ROOT, 'src', 'data', 'algos.json');
// 프로젝트마다 알고리즘 수만 — 처음 받는 번들에 든다(src/data/algos.js)
const OUT_INDEX = join(ROOT, 'src', 'data', 'algos-index.json');
const check = process.argv.includes('--check');
const warn = [];

const LANG = { py: 'Python', cpp: 'C++', ino: 'Arduino', js: 'JavaScript', mjs: 'JavaScript', ts: 'TypeScript', tsx: 'TypeScript', kt: 'Kotlin', cs: 'C#' };

function region(file, name) {
  const src = readFileSync(file, 'utf8').replace(/\r\n/g, '\n').split('\n');
  const a = src.findIndex((l) => l.trim() === `# [region:${name}]`);
  const b = src.findIndex((l, k) => k > a && l.trim() === `# [end:${name}]`);
  if (a < 0 || b < 0) throw new Error(`${file}: region '${name}' 없음`);
  // 표시 줄 번호는 파일의 실제 줄 번호(1부터) — 다른 구간의 표시 줄(# [region…])은 건너뛴다
  let rows = src
    .slice(a + 1, b)
    .map((t, k) => ({ n: a + 2 + k, t }))
    .filter((r) => !/^\s*# \[(region|end):[^\]]+\]\s*$/.test(r.t));
  // 앞뒤 빈 줄을 빼고, 공통 들여쓰기를 걷어 낸다(메서드 안 구간이 오른쪽으로 밀리지 않게)
  while (rows.length && !rows[0].t.trim()) rows.shift();
  while (rows.length && !rows[rows.length - 1].t.trim()) rows.pop();
  const ind = Math.min(...rows.filter((r) => r.t.trim()).map((r) => r.t.match(/^ */)[0].length));
  rows = rows.map((r) => ({ n: r.n, t: r.t.slice(ind).replace(/\s+$/, '') }));
  if (rows.length > 26) warn.push(`${file} [${name}] ${rows.length}줄(> 26)`);
  rows.filter((r) => [...r.t].length > 76).forEach((r) => warn.push(`${file}:${r.n} ${[...r.t].length}자(> 76)`));
  return rows;
}

// 저장소 원본의 줄 구간 — 그대로(공통 들여쓰기만 걷는다)
function excerpt(file, range) {
  const src = readFileSync(file, 'utf8').replace(/\r\n/g, '\n').split('\n');
  const [a, b] = String(range).split('-').map(Number);
  if (!(a >= 1 && b >= a && b <= src.length)) throw new Error(`${file}: 줄 ${range} 없음(전체 ${src.length}줄)`);
  let rows = src.slice(a - 1, b).map((t, k) => ({ n: a + k, t }));
  const ind = Math.min(...rows.filter((r) => r.t.trim()).map((r) => r.t.match(/^ */)[0].length));
  rows = rows.map((r) => ({ n: r.n, t: r.t.slice(ind).replace(/\s+$/, '') }));
  if (rows.length > 30) warn.push(`${file} ${range}: ${rows.length}줄(> 30)`);
  rows.filter((r) => [...r.t].length > 100).forEach((r) => warn.push(`${file}:${r.n} ${[...r.t].length}자(> 100)`));
  return rows;
}

const exec = (dir, file) =>
  file.endsWith('.mjs')
    ? execFileSync('node', ['--no-warnings', file], { cwd: dir, encoding: 'utf8', timeout: 60000 })
    : execFileSync('python3', ['-I', file], { cwd: dir, encoding: 'utf8', timeout: 60000 });

const runs = new Map();
function run(dir, file) {
  const key = join(dir, file);
  if (!runs.has(key)) {
    const out = exec(dir, file);
    const again = exec(dir, file);
    if (out !== again) warn.push(`${key}: 두 번 실행한 출력이 다르다(결정적이지 않음)`);
    const sec = {};
    let cur = null;
    for (const l of out.replace(/\r\n/g, '\n').split('\n')) {
      const m = l.match(/^=== (.+) ===$/);
      if (m) sec[(cur = m[1])] = [];
      else if (cur) sec[cur].push(l.replace(/\s+$/, ''));
    }
    for (const k in sec) while (sec[k].length && !sec[k][sec[k].length - 1]) sec[k].pop();
    runs.set(key, sec);
  }
  return runs.get(key);
}

const data = {};
for (const id of readdirSync(CODE).sort()) {
  const dir = join(CODE, id);
  const spec = join(dir, 'algo.json');
  if (!statSync(dir).isDirectory() || !existsSync(spec)) continue;
  const items = JSON.parse(readFileSync(spec, 'utf8')).items || [];
  data[id] = items.map((it) => {
    const out = {
      title: it.title || '',
      en: it.en || '',
      lead: it.lead || '',
      require: it.require || [],
      ensure: it.ensure || [],
      eqs: (it.eqs || []).map((e) => ({ m: e.m || '', label: e.label || '' })),
      lines: (it.lines || []).map((l) => ({ t: l.t || '', i: Math.max(0, Math.min(4, l.i | 0)), c: l.c || '' })),
      note: it.note || '',
    };
    // 움직이는 설명 화면(src/demos/<id>.js) — 이 알고리즘 앞에 놓인다
    if (it.demo) {
      if (!existsSync(join(ROOT, 'src/demos', `${it.demo.id}.js`))) throw new Error(`${id}: src/demos/${it.demo.id}.js 없음`);
      out.demo = { id: it.demo.id, title: it.demo.title || '', alt: it.demo.alt || '', note: it.demo.note || '' };
    }
    if (it.code?.file) {
      const ext = it.code.file.split('.').pop();
      const repo = it.code.repo || '';
      const m = repo.match(/^https:\/\/github\.com\/[^/]+\/[^/]+\/blob\/([0-9a-f]{40})\/(.+)$/);
      if (repo && !m) throw new Error(`${id}: repo는 …/blob/<40자 커밋>/<경로>여야 한다 — ${repo}`);
      out.code = {
        file: m ? decodeURIComponent(m[2]).split('/').slice(-2).join('/') : it.code.file,
        href: m ? `${repo}#L${it.code.lines.replace('-', '-L')}` : `/code/${id}/${it.code.file}`,
        lang: LANG[ext] || ext,
        title: it.code.title || '',
        ...(m && { repo: true }),
        rows: m ? excerpt(join(dir, it.code.file), it.code.lines) : region(join(dir, it.code.file), it.code.region),
      };
    }
    if (it.run?.file) {
      const sec = run(dir, it.run.file)[it.run.section];
      if (!sec) throw new Error(`${id}/${it.run.file}: 출력 구간 '${it.run.section}' 없음`);
      if (sec.length > 12) warn.push(`${id} run '${it.run.section}' ${sec.length}줄(> 12)`);
      sec.filter((l) => [...l].length > 64).forEach((l) => warn.push(`${id} run '${it.run.section}' ${[...l].length}자: ${l}`));
      out.run = { cmd: `${it.run.file.endsWith('.mjs') ? 'node' : 'python3'} ${it.run.file}`, title: it.run.title || '', section: it.run.section, rows: sec };
    }
    return out;
  });
}

const json = JSON.stringify(data, null, 2) + '\n';
const index = JSON.stringify(Object.fromEntries(Object.entries(data).map(([k, v]) => [k, v.length]))) + '\n';
warn.forEach((w) => console.warn('경고:', w));
if (check) {
  const same = existsSync(OUT) && readFileSync(OUT, 'utf8') === json && existsSync(OUT_INDEX) && readFileSync(OUT_INDEX, 'utf8') === index;
  console.log(same ? 'algos.json 최신' : 'algos.json이 코드와 다르다 — node scripts/algos.mjs');
  process.exit(same ? 0 : 1);
}
writeFileSync(OUT, json);
writeFileSync(OUT_INDEX, index);
console.log(OUT, Object.entries(data).map(([k, v]) => `${k}:${v.length}`).join(' '));
