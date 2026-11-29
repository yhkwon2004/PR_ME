"""기후기술 대시보드(climate-dashboard) — 데이터 흐름 구조도.

  climate-dashboard-arch.svg / -arch-sm.svg  CTIS · KOSIS(22개 분야 · 2019–2022 · 특허 · 기관 · 해외진출) → 크롤링 자동화
                                             (BeautifulSoup4 · Selenium · Requests · WebDriver Manager) → 전처리 파이프라인
                                             (Pandas · NumPy · OpenPyXL, 화면 코드와 분리) → st.cache_data 캐싱 → Streamlit
                                             필터(분야 · 연도 · 기관) → 6개 분석 모듈, 아래로 시각화 라이브러리(Plotly ·
                                             Plotly Express · Folium · Altair)와 성능 수치(앱 시작 약 3초 · 페이지 로딩 약 1초 ·
                                             차트 렌더링 약 0.5초 · 메모리 약 200MB), 두드림(Do-Dream) 해커톤 최우수상.

사실의 근거: Notion '영농 기후 기술을 활용한 데이터 시각화 웹제작'(핵심 기능 · 기술 스택 · 데이터 소스 · 시스템 구조 ·
주요 기능 구현 · 성능 표), awards.json 2025-07-04 · 상장 이미지, public/media/projects/climate-dashboard/01–03.webp(사이드바 필터 ·
페이지 목록). 팀 구성 · 본인 역할 · 배포 URL · 상관계수 계산 방식 · 수명주기 8단계의 정의는 기록이 없어 그리지 않는다.
"""
from matplotlib.patches import Circle, Polygon
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import math
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
BL, HO, SA, PL, ST = 'blue', 'honey', 'sage', 'plum', 'stone'
MODS = [('분류체계', '45개 소분류 계층'), ('기관 현황', '상관관계 · 트렌드'), ('특허 현황', '연도별 등록 · 순위'),
        ('기술 수명주기', '8단계 성숙도'), ('해외진출', 'Sankey · 세계 지도'), ('데이터 관리', '수집 · 상태 모니터링')]
PERF = [('약 3초', '앱 시작'), ('약 1초', '페이지 로딩'), ('약 0.5초', '차트 렌더링'), ('약 200MB', '메모리')]


# ── 조각 ─────────────────────────────────────────────────────────────────────────────
def _ext(runs):
    asc = desc = 0
    for t, sz, wt, _ in runs:
        e = TextPath((0, 0), t, size=sz, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[wt])).get_extents()
        asc, desc = max(asc, e.y1), max(desc, -e.y0)
    return asc, desc


def base(runs, cy):
    """글 잉크의 위아래 가운데가 cy에 오도록 하는 아랫줄(baseline) y"""
    asc, desc = _ext(runs)
    return cy + (asc - desc) / 2


def say(ax, x, cy, runs, ha='left', z=6):
    return kit.say(ax, x, base(runs, cy), runs, ha=ha, z=z)


def seg(ax, pts, color=INK2, lw=1.6, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='butt', dash_capstyle='butt'))



def pill(ax, x, cy, s, size=13.5, fc=INK, color=WHITE, ha='left', pad=10):
    """알약 — 글 위아래 8 px 넘게. ha='left'면 x가 왼쪽 끝, 'right'면 오른쪽 끝. 폭을 돌려준다"""
    tw = kit.width(s, size, 600)
    asc, desc = _ext([(s, size, 600, None)])
    h = asc + desc + 17
    w = tw + 2 * pad
    x0 = x - w if ha == 'right' else x - w / 2 if ha == 'center' else x
    kit.rbox(ax, x0, cy - h / 2, w, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    say(ax, x0 + pad, cy, [(s, size, 600, color)], z=8)
    return w


def box(ax, x, y, w, h, main, sub=None, tint=BL, solid=True, ms=15, ss=13.5, gap=6, mw=600):
    """둥근 상자 + 가운데 글(이름 · 아래 작은 설명) — 잉크 기준으로 가운데"""
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=8, fc=fill if solid else WHITE, ec=edge, lw=1.3, z=3)
    cx = x + w / 2
    if not sub:
        say(ax, cx, y + h / 2, [(main, ms, mw, INK)], ha='center')
        return
    a1, d1 = _ext([(main, ms, mw, None)])
    a2, d2 = _ext([(sub, ss, 500, None)])
    tot = a1 + d1 + gap + a2 + d2
    top = y + (h - tot) / 2
    kit.text(ax, cx, top + a1, main, ms, mw, INK, ha='center')
    kit.text(ax, cx, top + a1 + d1 + gap + a2, sub, ss, 500, INK2, ha='center')


def frame(ax, x, y, w, h, title, tint, size=17, sub=None, sub_size=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, sub_size, 500, MUTE)




def chip(ax, x, y, w, h, s, tint=SA, size=13.5, weight=600, solid=False):
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=h / 2, fc=fill if solid else WHITE, ec=edge, lw=1.1, z=4)
    say(ax, x + w / 2, y + h / 2, [(s, size, weight, INK)], ha='center')


def chips(ax, x, y, items, tint, size, h, pad=10, gap=6, solid=False, x1=None):
    """왼쪽부터 한 줄 칩 — 끝 x를 돌려준다"""
    for s in items:
        w = kit.width(s, size, 600) + 2 * pad
        chip(ax, x, y, w, h, s, tint, size, solid=solid)
        x += w + gap
    return x - gap


def lines3(ax, x, y, w, h, rows, tint, solid=True, gap=5):
    """상자 + 여러 줄(첫 줄 굵게) — 잉크 기준 세로 가운데"""
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=8, fc=fill if solid else WHITE, ec=edge, lw=1.3, z=3)
    ext = [_ext([r]) for r in rows]
    tot = sum(a + d for a, d in ext) + gap * (len(rows) - 1)
    yy = y + (h - tot) / 2
    for (t, sz, wt, col), (a, d) in zip(rows, ext):
        kit.text(ax, x + w / 2, yy + a, t, sz, wt, col, ha='center')
        yy += a + d + gap


def stat(ax, x, y, w, h, v, k, vs=19, ks=13.5):
    edge, bg, fill = TINT[ST]
    kit.rbox(ax, x, y, w, h, r=8, fc=WHITE, ec=edge, lw=1.2, z=3)
    lines3(ax, x, y, w, h, [(v, vs, 700, INK), (k, ks, 500, INK2)], ST, solid=False, gap=6)


# ── 넓은 그림 ──────────────────────────────────────────────────────────────────────────
def wide():
    W, H = 1100, 560
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    t, b = 16, 352
    b2t, b2b = 382, 544

    # 1 데이터 소스
    Ax, Aw = 16, 196
    frame(ax, Ax, t, Aw, b - t, '데이터 소스', SA)
    ix, iw = Ax + 18, Aw - 36
    box(ax, ix, 66, iw, 58, 'CTIS', '기후기술정보시스템', SA, solid=False, mw=700)
    box(ax, ix, 138, iw, 58, 'KOSIS', '국가통계포털', SA, solid=False, mw=700)
    for i, s in enumerate(['22개 분야', '2019–2022 시계열', '특허 · 기관 · 해외진출']):
        w = kit.width(s, ss, 600) + 22
        chip(ax, ix + (iw - w) / 2, 222 + i * 38, w, 30, s, SA, ss)

    # 2 수집 · ETL
    Bx, Bw = 248, 252
    frame(ax, Bx, t, Bw, b - t, '수집 · 전처리', BL)
    jx, jw = Bx + 18, Bw - 36
    y1, y2, y3 = 66, 168, 270
    lines3(ax, jx, y1, jw, 78, [('크롤링 자동화', ms, 700, INK), ('BeautifulSoup4 · Selenium', ss, 500, INK2),
                                 ('Requests · WebDriver Manager', ss, 500, INK2)], BL, solid=False)
    lines3(ax, jx, y2, jw, 78, [('전처리 파이프라인', ms, 700, INK), ('Pandas · NumPy · OpenPyXL', ss, 500, INK2),
                                 ('화면 코드와 분리한 ETL', ss, 500, INK2)], BL, solid=False)
    lines3(ax, jx, y3, jw, 62, [('st.cache_data 캐싱', ms, 700, INK), ('데이터 압축 · 로딩 개선', ss, 500, INK2)], BL)
    cx2 = jx + jw / 2
    kit.arrow(ax, [(cx2, y1 + 78), (cx2, y2)], head=8)
    kit.arrow(ax, [(cx2, y2 + 78), (cx2, y3)], head=8)
    # 소스 → 크롤링 (두 갈래를 모아)
    mx = (ix + iw + jx) / 2 + 4
    seg(ax, [(ix + iw, 95), (mx, 95), (mx, 167), (ix + iw, 167)])
    kit.arrow(ax, [(mx, 105), (jx, 105)])

    # 3 Streamlit 대시보드
    Cx, Cw = 536, 548
    frame(ax, Cx, t, Cw, b - t, 'Streamlit 대시보드', PL, sub='main.py · pages/')
    pill(ax, Cx + Cw - 18, t + 31, '두드림 해커톤 최우수상', ss, fc=INK, ha='right')
    # 사이드바 필터
    fx, fw = Cx + 18, 132
    fy0, fy1 = 66, 332
    edge, bg, fill = TINT[PL]
    kit.rbox(ax, fx, fy0, fw, fy1 - fy0, r=10, fc=fill, ec=edge, lw=1.3, z=3)
    say(ax, fx + fw / 2, fy0 + 26, [('필터', ms, 700, INK)], ha='center')
    say(ax, fx + fw / 2, fy0 + 48, [('사이드바', ss, 500, INK2)], ha='center')
    for i, s in enumerate(['분야', '연도', '기관']):
        chip(ax, fx + 16, fy0 + 70 + i * 42, fw - 32, 32, s, PL, ms, solid=False)
    say(ax, fx + fw / 2, fy1 - 30, [('실시간 필터링', ss, 600, INK2)], ha='center')
    # 캐시 → 필터
    kit.arrow(ax, [(jx + jw, y3 + 31), (fx, y3 + 31)])
    # 6개 분석 모듈
    px0, px1 = fx + fw + 28, Cx + Cw - 18
    kit.rbox(ax, px0, fy0, px1 - px0, fy1 - fy0, r=10, fc=bg, ec=edge, lw=1.1, z=2)
    say(ax, px0 + 16, fy0 + 22, [('6개 분석 모듈', ms, 700, INK), ('  페이지마다 하나', ss, 500, MUTE)])
    gx0, gx1 = px0 + 14, px1 - 14
    gw = (gx1 - gx0 - 12) / 2
    gh, gg = 64, 10
    gy0 = fy0 + 44
    for i, (k, v) in enumerate(MODS):
        r_, c_ = divmod(i, 2)
        x = gx0 + c_ * (gw + 12)
        y = gy0 + r_ * (gh + gg)
        box(ax, x, y, gw, gh, k, v, PL, solid=False, mw=700)
    kit.arrow(ax, [(fx + fw, 199), (px0, 199)])

    # 4 시각화 라이브러리
    frame(ax, Cx, b2t, Cw, b2b - b2t, '시각화', HO, sub='Plotly · Plotly Express · Folium · Altair')
    lx = Cx + 18
    chips(ax, lx, 434, ['Sunburst', 'Pie', 'Sankey', 'Heatmap', 'Scatter'], HO, ss, 30)
    chips(ax, lx, 474, ['인터랙티브 차트 — Plotly', '세계 지도 — Folium', '반응형 UI'], HO, ss, 30, solid=True)
    ax_ = gx0 + gw + 6
    kit.arrow(ax, [(ax_, b2t), (ax_, fy1)])
    say(ax, ax_ + 10, (b + b2t) / 2, [('차트 · 지도', ss, 600, INK2)])

    # 5 성능
    frame(ax, Ax, b2t, Bx + Bw - Ax, b2b - b2t, '성능', ST)
    sw_ = (Bx + Bw - Ax - 36 - 3 * 12) / 4
    for i, (v, k) in enumerate(PERF):
        stat(ax, Ax + 18 + i * (sw_ + 12), 434, sw_, 92, v, k)
    return fig


# ── 휴대폰 세로 그림 ────────────────────────────────────────────────────────────────────
def phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, R = 14, 346
    IX, IW = L + 16, R - L - 32
    G = 14
    a0 = 4
    a1 = a0 + 42 + 44 + 12
    b0 = a1 + G
    rh, rg = 30, 10
    b1 = b0 + 42 + 3 * rh + 2 * rg + 12
    c0 = b1 + G
    fh, gh, gg = 44, 45, 5
    c1 = c0 + 42 + fh + 12 + 3 * gh + 2 * gg + 8 + 18 + 8
    d0 = c1 + G
    d1 = d0 + 42 + 34 + 10
    H = d1 + 4
    assert 520 <= H <= 680, H
    fig, ax = kit.canvas(W, H)

    # 데이터 소스
    frame(ax, L, a0, R - L, a1 - a0, '데이터 소스', SA, size=ts, sub='22개 분야 · 2019–2022', sub_size=ss)
    hw = (IW - 8) / 2
    box(ax, IX, a0 + 42, hw, 44, 'CTIS', '기후기술정보시스템', SA, solid=False, ms=ms, ss=ss, gap=5, mw=700)
    box(ax, IX + hw + 8, a0 + 42, hw, 44, 'KOSIS', '국가통계포털', SA, solid=False, ms=ms, ss=ss, gap=5, mw=700)
    kit.arrow(ax, [(300, a1), (300, b0)], head=7)

    # 수집 · 전처리
    frame(ax, L, b0, R - L, b1 - b0, '수집 · 전처리', BL, size=ts)
    rows = [('크롤링', 'BeautifulSoup4 · Selenium · Requests', False),
            ('전처리 · ETL', 'Pandas · NumPy · OpenPyXL', False),
            ('캐싱', 'st.cache_data · 데이터 압축', True)]
    edge, bg, fill = TINT[BL]
    for i, (k, v, solid) in enumerate(rows):
        y = b0 + 42 + i * (rh + rg)
        kit.rbox(ax, IX, y, IW, rh, r=7, fc=fill if solid else WHITE, ec=edge, lw=1.2, z=3)
        say(ax, IX + 12, y + rh / 2, [(k, ms, 700, INK)])
        say(ax, IX + IW - 12, y + rh / 2, [(v, ss, 500, INK2)], ha='right')
        if i:
            kit.arrow(ax, [(IX + 30, y - rg), (IX + 30, y)], head=6)

    # Streamlit 대시보드
    frame(ax, L, c0, R - L, c1 - c0, 'Streamlit 대시보드', PL, size=ts)
    pill(ax, L + 18 + kit.width('Streamlit 대시보드', ts, 700) + 10, c0 + 24, '해커톤 최우수상', ss, fc=INK, pad=9)
    kit.arrow(ax, [(322, b1), (322, c0)], head=7)
    edge, bg, fill = TINT[PL]
    fy = c0 + 42
    kit.rbox(ax, IX, fy, IW, fh, r=9, fc=fill, ec=edge, lw=1.3, z=3)
    say(ax, IX + 12, fy + fh / 2, [('필터', ms, 700, INK)])
    x = IX + 12 + kit.width('필터', ms, 700) + 10
    for s_ in ['분야', '연도', '기관']:
        w = kit.width(s_, ss, 600) + 20
        chip(ax, x, fy + 8, w, fh - 16, s_, PL, ss)
        x += w + 6
    say(ax, IX + IW - 12, fy + fh / 2, [('실시간 필터링', ss, 600, INK2)], ha='right')
    gy = fy + fh + 12
    kit.arrow(ax, [(IX + IW / 2, fy + fh), (IX + IW / 2, gy)], head=6)
    gw = (IW - 8) / 2
    for i, (k, v) in enumerate(MODS):
        r_, c_ = divmod(i, 2)
        box(ax, IX + c_ * (gw + 8), gy + r_ * (gh + gg), gw, gh, k, v, PL, solid=False, ms=ms, ss=ss, gap=4, mw=700)
    ly = gy + 3 * gh + 2 * gg + 8 + 9
    kit.say(ax, IX, base([('Plotly', ss, 600, INK)], ly), [('차트 · 지도  ', ss, 600, MUTE), ('Plotly · Plotly Express · Folium · Altair', ss, 500, INK2)])

    # 성능
    frame(ax, L, d0, R - L, d1 - d0, '성능', ST, size=ts)
    cw = IW / 4
    for i, (v, k) in enumerate(PERF):
        cx = IX + cw * i + cw / 2
        say(ax, cx, d0 + 52, [(v, ms, 700, INK)], ha='center')
        say(ax, cx, d0 + 71, [(k, ss, 500, INK2)], ha='center')
    return fig


def build():
    kit.save(wide(), 'climate-dashboard-arch.svg')
    kit.save(phone(), 'climate-dashboard-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
