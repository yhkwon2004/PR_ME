"""기술 노트 구조도(도식)를 그리는 공용 도구 — scripts/infutech-charts.py와 같은 서체(Pretendard) · 같은 방식(글자를 윤곽선으로)으로.

좌표는 px(왼쪽 위 0,0 · 아래로 +y). 1 px = 0.75 pt로 저장해, 그림 폭 W px의 SVG가 화면에서 W px로 보일 때 글자 크기가 적은 그대로다.
그림 바탕은 투명 — 사이트가 밝은 종이(#f4efe8) 위에 올린다(상세 · 슬라이드의 data-kind='chart').

모양 말:
  module()  점선 둥근 테두리 + 옅은 바탕 + 굵은 이름 — 한 단계(모듈)를 묶는 큰 칸
  block()   단단한 둥근 상자 + 가운데 글 1 ~ 3줄 — 한 구성 요소
  arrow()   꺾은선 화살표(점 목록) — 데이터가 흐르는 방향
  tag()     작은 알약 — 보조 설명(예: '생성 없음')
"""
import importlib.util, os, re
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon
from matplotlib.lines import Line2D

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'public', 'media', 'diagrams')

_spec = importlib.util.spec_from_file_location('ic', os.path.join(ROOT, 'scripts', 'infutech-charts.py'))
ic = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ic)
advance, say, PT = ic.advance, ic.say, ic.PT

# 글자 · 선
INK, INK2, MUTE, LINE = ic.INK, ic.INK2, ic.MUTE, ic.LINE  # '#2A1F18', '#5B4B3F', '#76665A', '#CDBFAF'
PAPER = '#f4efe8'
# 모듈 색(테두리 · 바탕 · 상자) — 참고 도식처럼 단계마다 한 색
TINT = {
    'sage':  ('#4C8744', '#E4EDDC', '#CFE0C4'),
    'honey': ('#AD6229', '#F6E6D3', '#EED0AE'),
    'blue':  ('#3F6E8C', '#E1EAF1', '#C7D8E6'),
    'plum':  ('#7B4F86', '#EEE3F0', '#DCC9E1'),
    'stone': ('#76665A', '#ECE5DB', '#DDD2C4'),
}


def start():
    ic.use_font()
    os.makedirs(OUT, exist_ok=True)


def canvas(w, h):
    fig = plt.figure(figsize=(w / 96, h / 96))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w); ax.set_ylim(h, 0); ax.axis('off')
    return fig, ax


def text(ax, x, y, s, size=15, weight=500, color=INK, ha='left', z=6):
    """한 줄 — y는 글자 아랫줄(baseline). 폭(px)을 돌려준다"""
    return say(ax, x, y, [(s, size, weight, color)], ha=ha, z=z)


def lines(ax, cx, cy, rows, size=15, weight=500, color=INK, ha='center', lh=1.35, z=6):
    """여러 줄을 (cx, cy)를 가운데로. rows: 문자열 또는 (문자열, size, weight, color) 목록"""
    rows = [(r, size, weight, color) if isinstance(r, str) else r for r in rows]
    hs = [r[1] * lh for r in rows]
    y = cy - sum(hs) / 2
    for (s, sz, wt, col), hh in zip(rows, hs):
        y += hh
        say(ax, cx, y - hh * .3, [(s, sz, wt, col)], ha=ha, z=z)


def width(s, size=15, weight=500):
    return advance(s, size, weight)


def rbox(ax, x, y, w, h, r=8, fc='none', ec=INK2, lw=1.2, ls='-', z=2):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fc, ec=ec, lw=lw * PT, ls=ls, zorder=z)
    ax.add_patch(p)
    return p


def module(ax, x, y, w, h, title, tint='sage', size=17, sub=None):
    """점선 테두리 모듈 — 이름은 왼쪽 위 안쪽(굵게), sub는 이름 옆 작은 글"""
    edge, bg, _ = TINT[tint]
    rbox(ax, x, y, w, h, r=16, fc=bg, ec=edge, lw=1.6, ls=(0, (5, 3)), z=1)
    tw = text(ax, x + 18, y + 14 + size, title, size, 700, INK)
    if sub:
        text(ax, x + 18 + tw + 10, y + 14 + size, sub, size * .78, 500, MUTE)
    return (x, y, w, h)


def block(ax, x, y, w, h, rows, tint='sage', size=15, weight=600, solid=True, color=INK, r=8):
    """둥근 상자 + 가운데 글. solid=False면 흰 바탕 + 색 테두리"""
    edge, bg, fill = TINT[tint]
    rbox(ax, x, y, w, h, r=r, fc=fill if solid else '#FFFDF9', ec=edge, lw=1.3, z=3)
    lines(ax, x + w / 2, y + h / 2, rows if isinstance(rows, list) else [rows], size=size, weight=weight, color=color)
    return (x, y, w, h)


def tag(ax, cx, cy, s, size=12.5, fc=INK, color='#FFFDF9', weight=600):
    tw = width(s, size, weight)
    rbox(ax, cx - tw / 2 - 9, cy - size * .85, tw + 18, size * 1.7, r=size * .85, fc=fc, ec='none', lw=0, z=7)
    text(ax, cx, cy + size * .36, s, size, weight, color, ha='center', z=8)


def arrow(ax, pts, color=INK2, lw=1.6, head=9, ls='-', z=4, both=False):
    """점 목록을 잇는 꺾은선, 마지막 점에 화살촉(both면 처음에도)"""
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * PT, ls=ls, zorder=z, solid_capstyle='butt', dash_capstyle='butt'))
    def tip(p0, p1):
        import math
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy) or 1
        ux, uy = dx / L, dy / L
        bx, by = p1[0] - ux * head, p1[1] - uy * head
        ax.add_patch(Polygon([p1, (bx - uy * head * .45, by + ux * head * .45), (bx + uy * head * .45, by - ux * head * .45)],
                             closed=True, fc=color, ec='none', zorder=z + .1))
    tip(pts[-2], pts[-1])
    if both:
        tip(pts[1], pts[0])


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, format='svg', transparent=True, metadata={'Date': None, 'Creator': None})
    plt.close(fig)
    svg = open(path, encoding='utf-8').read()
    m = re.search(r'width="([\d.]+)pt" height="([\d.]+)pt"', svg)
    print(path, os.path.getsize(path) // 1024, 'KB', m and f'{float(m.group(1)) / PT:.0f}x{float(m.group(2)) / PT:.0f}px')
    return path


def preview(path, png=None, scale=1, bg=PAPER):
    """SVG를 밝은 종이 위 PNG로(확인용) — playwright(chromium)로 그린다. png 경로를 돌려준다"""
    import base64, subprocess, json, tempfile
    png = png or path[:-4] + '.png'
    js = f"""
const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();
const svg=require('fs').readFileSync({json.dumps(path)});const m=/width="([\\d.]+)pt" height="([\\d.]+)pt"/.exec(svg.toString());
const w=Math.ceil(m[1]/0.75),h=Math.ceil(m[2]/0.75);const p=await b.newPage({{viewport:{{width:w+40,height:h+40}},deviceScaleFactor:{scale}}});
await p.setContent(`<body style="margin:0;background:{bg}"><img style="margin:20px;width:${{w}}px;height:${{h}}px" src="data:image/svg+xml;base64,${{svg.toString('base64')}}"></body>`);
await p.waitForTimeout(200);await p.screenshot({{path:{json.dumps(png)},fullPage:true}});await b.close();}})();"""
    f = tempfile.NamedTemporaryFile('w', suffix='.cjs', delete=False); f.write(js); f.close()
    subprocess.run(['node', f.name], check=True, cwd=ROOT)
    os.unlink(f.name)
    return png
