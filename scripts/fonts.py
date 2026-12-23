"""사이트에 실제로 쓰인 글자만 담은 본문 글꼴을 만든다 — src/assets/fonts/*.woff2 + src/styles/fonts.css.

한글 글꼴을 조각 20여 개(페이지마다 470 — 670 KB)로 나눠 받던 것을 한 파일(약 130 KB)로 줄인다.
  · kyh-sans-core.woff2  화면 글(프로젝트 · 수상 · 보도 · 요약 · 메뉴)에 쓰인 글자 — 모든 페이지가 먼저 받는다
  · kyh-sans-more.woff2  기술 노트 · 알고리즘 · 용어집에만 나오는 글자 — 그 글자가 있는 화면에서만 받는다(unicode-range)

글을 고쳐 새 글자가 생기면 다시 실행한다. 잊어도 빌드가 알려 주고(vite.config.js), 빠진 글자는 원본 Pretendard 조각으로 보인다.
글꼴 이름을 KYH Sans로 바꾼 까닭: Pretendard는 고친 글꼴에 원래 이름을 쓰지 못하게 한다(SIL OFL 1.1의 Reserved Font Name).

  pip install fonttools brotli
  python3 scripts/fonts.py
"""
import glob
import json
import os
import shutil
import sys

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SRC = 'node_modules/pretendard/dist/public/variable/PretendardVariable.ttf'
OUT = 'src/assets/fonts'
if not os.path.exists(SRC):
    sys.exit('PretendardVariable.ttf가 없습니다 — npm ci 를 먼저 하세요')


def chars(paths):
    got = set()
    for p in paths:
        t = open(p, encoding='utf8').read()
        got |= set(json.dumps(json.loads(t), ensure_ascii=False) if p.endswith('.json') else t)
    return got


def js(o):
    return set(json.dumps(o, ensure_ascii=False))


briefs = json.load(open('src/data/briefs.json', encoding='utf8'))
code = [p for p in glob.glob('src/**/*', recursive=True) if p.endswith(('.js', '.css')) and not p.endswith('fonts.css')]
core = chars(['src/data/projects.json', 'src/data/awards.json', 'src/data/press.json', 'index.html'] + glob.glob('src/demos/data/*.json') + code)
core |= js([{k: v for k, v in b.items() if k != 'tech'} for b in briefs.values()]) | {chr(c) for c in range(32, 127)}
more = js([b.get('tech') for b in briefs.values()]) | chars(['src/data/algos.json', 'src/data/glossary.json'])

have = set(map(chr, TTFont(SRC).getBestCmap()))
sets = {'core': sorted(core & have), 'more': sorted((more - core) & have)}


def ranges(cs):
    out, run = [], []
    for c in map(ord, cs):
        if run and c == run[-1] + 1:
            run.append(c)
            continue
        if run:
            out.append(run)
        run = [c]
    out.append(run)
    return ', '.join(f'U+{r[0]:X}' if len(r) == 1 else f'U+{r[0]:X}-{r[-1]:X}' for r in out)


os.makedirs(OUT, exist_ok=True)
css = ['/* scripts/fonts.py가 만든다 — 손으로 고치지 않는다. 본문 글꼴: 사이트에 쓰인 글자만 담은 KYH Sans(Pretendard 가변 글꼴의 서브셋, SIL OFL 1.1) */']
for name, cs in sets.items():
    font = TTFont(SRC)
    o = subset.Options()
    o.layout_features = ['kern', 'liga', 'calt', 'ccmp', 'locl', 'mark', 'mkmk', 'tnum', 'case']
    o.name_IDs = ['*']
    o.hinting = False
    s = subset.Subsetter(o)
    s.populate(unicodes=[ord(c) for c in cs])
    s.subset(font)
    font = instancer.instantiateVariableFont(font, {'wght': (400, 400, 900)})  # 화면에서 쓰는 굵기만
    for r in font['name'].names:
        if r.nameID in (1, 3, 4, 6, 16, 25):
            r.string = str(r).replace('Pretendard', 'KYH Sans' if r.nameID not in (6, 25) else 'KYHSans')
    font.flavor = 'woff2'
    path = f'{OUT}/kyh-sans-{name}.woff2'
    font.save(path)
    print(f'{path}  글자 {len(cs)} · {os.path.getsize(path) // 1024} KB')
    css.append(
        "@font-face {\n  font-family: 'KYH Sans';\n  font-style: normal;\n  font-display: swap;\n  font-weight: 400 900;\n"
        f"  src: url('../assets/fonts/kyh-sans-{name}.woff2') format('woff2');\n  unicode-range: {ranges(cs)};\n}}"
    )
open('src/styles/fonts.css', 'w', encoding='utf8').write('\n'.join(css) + '\n')
shutil.copy('node_modules/pretendard/dist/LICENSE.txt', f'{OUT}/OFL.txt')
lost = sorted(c for c in (core | more) - have if '가' <= c <= '힣')
if lost:
    print('Pretendard에 없는 글자:', ''.join(lost))
