// 기술 노트의 '알고리즘 · 구현'을 그린다 — 상세 페이지(site.js)와 발표 슬라이드(slides.js)가 같이 쓴다.
// 데이터는 src/data/algos.json(scripts/algos.mjs가 public/code/<id>/의 algo.json · 실제 코드 · 실행 출력으로 만든다).
//
// 알고리즘 상자: 학술지의 algorithm 환경처럼 — 굵은 위 · 아래 선, 'Algorithm n' 머리, Input · Output, 번호 붙은 의사코드(들여쓰기 ·
// 굵은 예약어 · 수식 기울임 · ▷ 주석), 그 아래 번호 붙은 식 (1) (2) …. 코드: 파일 이름 탭 · 원래 줄 번호 · 구문 색, 그 아래 실행 결과.
//
// 표기(algo.json 글줄): **예약어** → 굵게, `코드` → 고정폭, $수식$ → 수식(기울임; 안에서 _x · _{…} 아래 첨자, ^x · ^{…} 위 첨자)
const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
const esc = (s = '') => String(s).replace(/[&<>"']/g, (c) => ESC[c]);

// 수식 안의 첨자 — 글자 그대로의 중괄호는 \{ \}로 적는다(첨자 묶음 {…}과 가르기 위해)
export const script = (s) =>
  s
    .replace(/\\\{/g, '\u0001')
    .replace(/\\\}/g, '\u0002')
    .replace(/_\{([^}]*)\}|_([A-Za-z0-9가-힣])/g, (_, a, b) => `<sub>${a ?? b}</sub>`)
    .replace(/\^\{([^}]*)\}|\^([A-Za-z0-9+−-])/g, (_, a, b) => `<sup>${a ?? b}</sup>`)
    .replace(/\u0001/g, '{')
    .replace(/\u0002/g, '}')
    // 기울인 세리프에서 곱하기 점이 숫자에 붙어 '3·3·1'이 '331'로 읽히지 않게 양옆에 얇은 칸
    .replace(/\s*·\s*/g, '\u2009·\u2009');

export function mark(s = '') {
  let out = '';
  let last = 0;
  const re = /`([^`]+)`|\$([^$]+)\$|\*\*([^*]+)\*\*/g;
  let m;
  while ((m = re.exec(s))) {
    out += esc(s.slice(last, m.index));
    if (m[1] != null) out += `<code>${esc(m[1])}</code>`;
    else if (m[2] != null) out += `<span class="al-m">${script(esc(m[2]))}</span>`;
    else out += `<b class="al-kw">${esc(m[3])}</b>`;
    last = re.lastIndex;
  }
  return out + esc(s.slice(last));
}

// ── 알고리즘 상자 ──────────────────────────────────────────────
export function algoBox(it, no) {
  const io = [
    ['Input', it.require],
    ['Output', it.ensure],
  ]
    .filter(([, v]) => v.length)
    .map(([k, v]) => `<div><dt>${k}</dt><dd>${v.map((x) => `<span>${mark(x)}</span>`).join('')}</dd></div>`)
    .join('');
  const lines = it.lines
    .map(
      (l, k) =>
        `<li style="--i:${l.i}"><span class="al-ln" aria-hidden="true">${k + 1}:</span><span class="al-t">${mark(l.t.replace(/ (\*\*(?:do|then)\*\*)$/, '\u00a0$1'))}</span>${
          l.c ? `<span class="al-c"><span aria-hidden="true">▷ </span>${mark(l.c)}</span>` : ''
        }</li>`
    )
    .join('');
  return `<section class="al-box" aria-label="Algorithm ${no} ${esc(it.title)}">
    <header class="al-head"><b class="al-no">Algorithm ${no}</b><span class="al-title">${esc(it.title)}</span>${it.en ? `<span class="al-en">${esc(it.en)}</span>` : ''}</header>
    ${io ? `<dl class="al-io">${io}</dl>` : ''}
    ${lines ? `<ol class="al-lines">${lines}</ol>` : ''}
  </section>`;
}

// 식: 가운데 수식, 왼쪽에 짧은 이름, 오른쪽 끝에 번호 — 번호는 프로젝트 안에서 이어진다(start부터)
export const eqsHtml = (it, start) =>
  it.eqs.length
    ? `<div class="al-eqs">${it.eqs
        .map(
          (e, k) =>
            `<div class="al-eq">${e.label ? `<span class="al-eq-l">${esc(e.label)}</span>` : '<span></span>'}<span class="al-m al-eq-m">${/`/.test(e.m) ? mark(e.m) : script(esc(e.m).replace(/\$/g, ''))}</span><span class="al-eq-no">(${start + k})</span></div>`
        )
        .join('')}</div>`
    : '';

// ── 코드 · 실행 결과 ────────────────────────────────────────────
const PY_KW = new Set(
  'def class return for in if elif else while import from as with not and or is lambda yield break continue pass raise try except finally assert global nonlocal del async await'.split(' ')
);
const PY_CONST = new Set(['None', 'True', 'False', 'self']);
const PY_BI = new Set(
  'print range len enumerate zip min max abs sum int float str list dict tuple set sorted round isinstance any all map filter reversed open super type'.split(' ')
);
// 한 덩어리씩: 주석 · 문자열(세 따옴표 포함) · 장식자 · 숫자 · 이름
const PY_RE = /(#[^\n]*)|([rbfuRBFU]{0,2}(?:"""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'))|(@[A-Za-z_][\w.]*)|(\b\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?\b)|([A-Za-z_]\w*)/g;

function pyTokens(text) {
  const out = [];
  let last = 0;
  let afterDef = false;
  let m;
  while ((m = PY_RE.exec(text))) {
    if (m.index > last) out.push(['', text.slice(last, m.index)]);
    const [t] = m;
    let cls = '';
    if (m[1]) cls = 'c';
    else if (m[2]) cls = 's';
    else if (m[3]) cls = 'd';
    else if (m[4]) cls = 'n';
    else if (afterDef) cls = 'f';
    else if (PY_KW.has(t)) cls = 'k';
    else if (PY_CONST.has(t)) cls = 'n';
    else if (PY_BI.has(t)) cls = 'b';
    afterDef = cls === 'k' && (t === 'def' || t === 'class');
    out.push([cls, t]);
    last = PY_RE.lastIndex;
  }
  if (last < text.length) out.push(['', text.slice(last)]);
  return out;
}

// Kotlin · TypeScript · C# — 저장소 원본 코드에 쓰는 언어들(주석 · 문자열 · 장식자 · 숫자 · 이름)
const C_KW = new Set(
  ('fun val var class object interface data sealed enum when is in as if else for while do return try catch finally throw null this super override private internal protected public companion suspend lateinit by import package ' +
    'const let function export default extends implements type async await new of typeof instanceof switch case break continue static readonly namespace using record init get set void where yield').split(' ')
);
const C_CONST = new Set(['true', 'false', 'null', 'undefined', 'NaN', 'Infinity', 'this']);
const C_TYPE = new Set('Int Long Double Float String Boolean List Map Set number string boolean int long double float bool Array Math Record Promise'.split(' '));
const C_RE = /(\/\/[^\n]*|\/\*[\s\S]*?\*\/)|("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)|(@[A-Za-z_][\w.]*)|(\b\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?[LfF]?\b)|([A-Za-z_]\w*)/g;

function cTokens(text) {
  const out = [];
  let last = 0;
  let afterFun = false;
  let m;
  C_RE.lastIndex = 0;
  while ((m = C_RE.exec(text))) {
    if (m.index > last) out.push(['', text.slice(last, m.index)]);
    const [t] = m;
    let cls = '';
    if (m[1]) cls = 'c';
    else if (m[2]) cls = 's';
    else if (m[3]) cls = 'd';
    else if (m[4]) cls = 'n';
    else if (C_CONST.has(t)) cls = 'n';
    else if (C_KW.has(t)) cls = 'k';
    else if (afterFun) cls = 'f';
    else if (C_TYPE.has(t)) cls = 'b';
    afterFun = cls === 'k' && (t === 'fun' || t === 'function' || t === 'class');
    out.push([cls, t]);
    last = C_RE.lastIndex;
  }
  if (last < text.length) out.push(['', text.slice(last)]);
  return out;
}

// 줄마다 따로 닫히는 색 조각으로(여러 줄 문자열도 줄 단위로 끊는다)
function highlight(rows, lang) {
  const text = rows.map((r) => r.t).join('\n');
  const toks = lang === 'Python' ? pyTokens(text) : cTokens(text);
  const lines = [''];
  for (const [cls, t] of toks) {
    t.split('\n').forEach((seg, k) => {
      if (k) lines.push('');
      if (seg) lines[lines.length - 1] += cls ? `<span class="tk-${cls}">${esc(seg)}</span>` : esc(seg);
    });
  }
  return lines;
}

export function codePanel(c, { full = true } = {}) {
  const html = highlight(c.rows, c.lang);
  return `<figure class="al-code">
    <div class="al-tab"><span class="al-file">${esc(c.file)}</span>${c.repo ? '<span class="al-orig">원본</span>' : ''}<span class="al-lang">${esc(c.lang)}</span>${
      full ? `<a class="al-full" href="${esc(c.href)}" target="_blank" rel="noopener">${c.repo ? 'GitHub' : '전체 코드'}<span aria-hidden="true"> ↗</span></a>` : ''
    }</div>
    <pre class="al-pre" tabindex="0"><code>${c.rows
      .map((r, k) => `<span class="al-row"><span class="al-lno" aria-hidden="true">${r.n}</span><span class="al-src">${html[k] || ' '}</span></span>`)
      .join('')}</code></pre>
    ${c.title ? `<figcaption>${esc(c.title)}</figcaption>` : ''}
  </figure>`;
}

export const runPanel = (r) =>
  `<figure class="al-run">
    <div class="al-tab"><span class="al-file">실행 결과</span><span class="al-cmd"><span aria-hidden="true">$ </span>${esc(r.cmd)}</span></div>
    <pre class="al-pre" tabindex="0"><code>${r.rows.map((l) => `<span class="al-row"><span class="al-src">${esc(l) || ' '}</span></span>`).join('')}</code></pre>
    ${r.title ? `<figcaption>${esc(r.title)}</figcaption>` : ''}
  </figure>`;

// 프로젝트 하나의 알고리즘들: 식 번호를 이어서 매긴다 — [{ it, no, eq }]
export const numbered = (items = []) => {
  let eq = 1;
  return items.map((it, k) => {
    const r = { it, no: k + 1, eq };
    eq += it.eqs.length;
    return r;
  });
};

// 모든 코드 아래 한 줄 — 이 코드가 무엇인지. 다시 구현한 코드와 저장소 원본(code.repo)을 섞어 쓰면 둘 다 밝힌다
const NOTE_MINE = '코드는 이 프로젝트의 방법을 포트폴리오용으로 다시 구현한 Python 코드이고, 실행 결과는 그 코드를 그대로 실행한 출력입니다.';
const NOTE_REPO = '코드는 이 프로젝트의 공개 저장소에서 그대로 옮긴 원본입니다(줄 번호도 원본 그대로).';
const NOTE_REPO_RUN = '코드는 이 프로젝트의 공개 저장소에서 그대로 옮긴 원본이고(줄 번호도 원본 그대로), 실행 결과는 그 원본을 불러와 실행한 출력입니다.';
const NOTE_BOTH = "'원본' 표시가 있는 코드는 이 프로젝트의 공개 저장소에서 그대로 옮긴 것이고, 나머지는 포트폴리오용으로 다시 구현한 Python 코드입니다. 실행 결과는 그 코드를 실행한 출력입니다.";
export function algoNote(items) {
  const codes = items.filter((it) => it.code);
  const repo = codes.filter((it) => it.code.repo).length;
  if (!repo) return NOTE_MINE;
  if (repo < codes.length) return NOTE_BOTH;
  return items.some((it) => it.run) ? NOTE_REPO_RUN : NOTE_REPO;
}
