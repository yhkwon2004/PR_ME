"""커피박 업사이클 상자(coffee-box) — 세 대회를 거치며 넓힌 과정도.

  coffee-box-arch.svg / -arch-sm.svg
      2025.08 강릉(근거기반 지역문제 해결 캠프 · Re:ocean): 문제 정의(원두 사용 후 약 99.7%가 커피박) → 현장 검증 → 상자 제작 · 대상
      2025.09 전주(2025 전주 청년 창업경진대회 · de:caffeine): 친환경 패키징 → 금형 방식 시제품 → 구조 안정성 · 생산 가능성 검증 · 최우수상
      2025.10 호남 · 제주(호남제주권 대학 연합 창업경진대회 IDEA-GO-ROUND · 프론티어): 교내 카페 협업 → 무상 수거 공급 체계 → 비즈니스 모델 · 장려상
      아래 띠: 커피박 수거 → 가공 → 제품화

사실의 근거: Notion 2025 수상 정리(강릉 · 전주 · 호남 · 제주 항목), 프로젝트 페이지(프로젝트 진행), 현수막 · 보드(media/projects/coffee-box/05 · 01),
상장 3건(media/awards), awards.json · press.json.
소재 배합 · 결합재 · 내구성 수치 · 수거량 · 본인 역할 · 팀원 이름은 기록이 없거나 공개 자료가 아니어서 그리지 않는다.
"""
from matplotlib.patches import Circle, Polygon
from matplotlib.lines import Line2D
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
HONEY, STONE, BLUE, SAGE = (TINT[k] for k in ('honey', 'stone', 'blue', 'sage'))
STAGES = [
    dict(title='강릉', event='근거기반 지역문제 해결 캠프', team='Re:ocean', when='2025.08.27–29', month='2025.08', tint='honey',
         short='강릉 캠프',
         blocks=[('문제 정의', ['원두 사용 후 약 99.7%가 커피박', '대부분 일반 쓰레기로 배출']),
                 ('현장 검증', ['강릉 커피숍 · 관련 시설 탐방', 'AI로 자료 분석 · 검증 영상']),
                 ('커피박 상자 제작', ['수거한 커피박 → 6칸 상자 · 원형 컵'])],
         rows=[('문제 정의', '원두 사용 후 약 99.7%가 커피박'), ('현장 검증', '강릉 커피숍 · 관련 시설'), ('상자 제작', '6칸 상자 · 원형 컵')],
         award=('대상 · 강릉시장상', '상금 50만 원'), award_sm='대상 · 강릉시장상 · 상금 50만 원'),
    dict(title='전주', event='2025 전주 청년 창업경진대회', team='de:caffeine', when='2025.09.16', month='2025.09', tint='blue',
         short='전주 대회',
         blocks=[('친환경 패키징 솔루션', ['커피박 활용 소재 기반']),
                 ('금형 방식 시제품', ['커피박 상자 시제품']),
                 ('구조 안정성 · 생산 가능성 검증', ['제작 중 문제점 분석 · 개선 방향 도출'])],
         rows=[('친환경 패키징', '커피박 소재 기반'), ('금형 시제품', '커피박 상자'), ('검증', '구조 안정성 · 생산 가능성')],
         award=('최우수상', '전북지방중소벤처기업청장상'), award_sm='최우수상 · 전북지방중소벤처기업청장상'),
    dict(title='호남 · 제주', event='호남제주권 대학 연합 창업경진대회', team='프론티어', when='2025.10.24', month='2025.10', tint='sage',
         short='호남 · 제주 대회',
         blocks=[('대학 내 커피전문점 협업', ['지역 대학 대표로 참여']),
                 ('원료 무상 수거 공급 체계', ['커피박을 무상으로 받아 원료로']),
                 ('비즈니스 모델', ['폐기물 처리 비용 절감 · 자원 재활용'])],
         rows=[('카페 협업', '대학 내 커피전문점'), ('무상 수거', '원료 공급 체계'), ('비즈니스 모델', '처리 비용 절감 · 자원 재활용')],
         award=('장려상', '한국연구재단 이사장상'), award_sm='장려상 · 한국연구재단 이사장상'),
]


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def seg(ax, pts, color=INK2, lw=1.5, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='butt', dash_capstyle='butt'))


def mod(ax, x, y, w, h, title, tint, sub=None, size=17, ssize=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, ssize, 500, MUTE)


def tagb(ax, x, cy, s, size=13.5, fc=INK, color=WHITE, weight=600):
    """꼬리표(왼쪽 x 기준) — 글과 테두리 사이 8 px 이상. 폭을 돌려준다"""
    tw = kit.width(s, size, weight)
    h = size + 18
    kit.rbox(ax, x, cy - h / 2, tw + 24, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    kit.text(ax, x + 12, cy + size * .36, s, size, weight, color, z=8)
    return tw + 24


def medal(ax, cx, cy, r, color, fill):
    for s in (-1, 1):
        ax.add_patch(Polygon([(cx + s * r * .15, cy), (cx + s * r * .95, cy), (cx + s * r * .75, cy + r * 2.0),
                              (cx + s * r * .45, cy + r * 1.6), (cx + s * r * .15, cy + r * 2.0)],
                             closed=True, fc=color, ec='none', zorder=6))
    ax.add_patch(Circle((cx, cy), r, fc=fill, ec=color, lw=1.6 * kit.PT, zorder=6.5))
    ax.add_patch(Circle((cx, cy), r * .55, fc='none', ec=color, lw=1.1 * kit.PT, zorder=6.6))


def pill(ax, x, cy, s, tint, size=15, pad=16, h=38, weight=700):
    edge, bg, fill = TINT[tint]
    tw = kit.width(s, size, weight)
    kit.rbox(ax, x, cy - h / 2, tw + 2 * pad, h, r=h / 2, fc=fill, ec=edge, lw=1.3, z=3)
    kit.text(ax, x + pad, cy + size * .36, s, size, weight, INK)
    return tw + 2 * pad


# ── 넓은 그림 ───────────────────────────────────────────────────────────────────────────
def arch():
    W, H = 1100, 560
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    top, bot = 48, 478
    mw, gap = 324, 52
    X = [12 + i * (mw + gap) for i in range(3)]

    # 위: 시간축 — 2025.08 → 2025.09 → 2025.10
    ty = 22
    labs = [st['month'] for st in STAGES]
    cxs = [x + mw / 2 for x in X]
    lws = [kit.width(s, ms, 700) for s in labs]
    for cx, s in zip(cxs, labs):
        kit.text(ax, cx, ty + ms * .36, s, ms, 700, INK2, ha='center')
    seg(ax, [(X[0] + 18, ty), (cxs[0] - lws[0] / 2 - 12, ty)], color=LINE, lw=1.4)
    for i in range(2):
        x0, x1 = cxs[i] + lws[i] / 2 + 12, cxs[i + 1] - lws[i + 1] / 2 - 12
        kit.arrow(ax, [(x0, ty), (x1, ty)], color=MUTE, lw=1.4, head=8)
    seg(ax, [(cxs[2] + lws[2] / 2 + 12, ty), (X[2] + mw - 18, ty)], color=LINE, lw=1.4)

    mids = []
    for x, st in zip(X, STAGES):
        tint = st['tint']
        edge, bg, fill = TINT[tint]
        mod(ax, x, top, mw, bot - top, st['title'], tint, sub=st['event'])
        # 팀 · 날짜
        cy2 = top + 60
        tw = tagb(ax, x + 18, cy2, st['team'], ss, fc=edge)
        kit.text(ax, x + 18 + tw + 10, cy2 + ss * .36, st['when'], ss, 600, INK2)
        # 블록 세 개
        bx, bw = x + 16, mw - 32
        hs = [76, 76, 58]
        y = top + 90
        ys = []
        for k, ((t, subs), h) in enumerate(zip(st['blocks'], hs)):
            rows = [(t, ms, 700, INK)] + [(s, ss, 500, INK2) for s in subs]
            kit.block(ax, bx, y, bw, h, rows, tint, solid=(k == 2))
            ys.append((y, h))
            y += h + 18
        for (y0, h0), (y1, _) in zip(ys, ys[1:]):
            kit.arrow(ax, [(x + mw / 2, y0 + h0), (x + mw / 2, y1)], head=7)
        mids.append(ys[1][0] + ys[1][1] / 2)
        # 수상
        ab = (bx, bot - 16 - 58, bw, 58)
        kit.rbox(ax, *ab, r=8, fc=WHITE, ec=HONEY[0], lw=1.5, z=3)
        medal(ax, bx + 30, ab[1] + 23, 11, HONEY[0], HONEY[2])
        a1, a2 = st['award']
        kit.text(ax, bx + 56, ab[1] + 25, a1, ms, 700, INK)
        kit.text(ax, bx + 56, ab[1] + 45, a2, ss, 500, INK2)
        kit.arrow(ax, [(x + mw / 2, ys[-1][0] + ys[-1][1]), (x + mw / 2, ab[1])], head=7, color=HONEY[0])

    # 모듈 사이 — 제품화 · 사업화
    for i, lab in enumerate(['제품화', '사업화']):
        y = mids[i]
        x0, x1 = X[i] + mw - 16, X[i + 1] + 16
        kit.arrow(ax, [(x0, y), (x1, y)], lw=1.8)
        kit.text(ax, X[i] + mw + gap / 2, y - 10, lab, ss, 700, INK2, ha='center')

    # 아래 띠 — 수거 → 가공 → 제품화
    cy = bot + 50
    lab = '대회마다 넓혀 간 흐름'
    lw = kit.width(lab, ms, 700)
    words = [('커피박 수거', 'sage'), ('가공', 'stone'), ('제품화', 'honey')]
    pw = [kit.width(s, ms, 700) + 32 for s, _ in words]
    g = 56
    tot = lw + 28 + sum(pw) + g * 2
    x = W / 2 - tot / 2
    kit.text(ax, x, cy + ms * .36, lab, ms, 700, INK)
    x += lw + 28
    xs = []
    for (s, t), w in zip(words, pw):
        pill(ax, x, cy, s, t, ms)
        xs.append((x, w))
        x += w + g
    for (x0, w0), (x1, _) in zip(xs, xs[1:]):
        kit.arrow(ax, [(x0 + w0, cy), (x1, cy)], head=8)
    return fig


# ── 휴대폰 세로 ─────────────────────────────────────────────────────────────────────────
def arch_sm():
    W, H = 360, 660
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    L, R = 12, 348
    IL, IR = L + 12, R - 12
    IW = IR - IL
    cx = (L + R) / 2
    G = 20
    rh, rg = 30, 5
    mh = 40 + 3 * rh + 2 * rg + 10 + 20 + 10

    y = 8
    for i, st in enumerate(STAGES):
        tint = st['tint']
        edge, bg, fill = TINT[tint]
        mod(ax, L, y, R - L, mh, st['short'], tint, size=ts)
        sub = f"{st['month']} · {st['team']}"
        kit.text(ax, R - 16, y + 30, sub, ss, 600, INK2, ha='right')
        for k, (t, s) in enumerate(st['rows']):
            yy = y + 40 + k * (rh + rg)
            kit.rbox(ax, IL, yy, IW, rh, r=8, fc=fill if k == 2 else WHITE, ec=edge, lw=1.2, z=3)
            tw = kit.text(ax, IL + 12, yy + rh / 2 + ms * .36, t, ms, 700, INK)
            kit.text(ax, IL + 12 + max(tw, 86) + 10, yy + rh / 2 + ss * .36, s, ss, 500, INK2)
        ay = y + 40 + 3 * rh + 2 * rg + 10 + 10
        medal(ax, IL + 10, ay - 4, 8, HONEY[0], HONEY[2])
        kit.text(ax, IL + 28, ay + ms * .36, st['award_sm'], ms, 700, INK)
        nb = y + mh
        if i < 2:
            kit.arrow(ax, [(cx, nb), (cx, nb + G)], head=7)
            kit.text(ax, cx + 10, nb + G / 2 + ss * .36, ['제품화', '사업화'][i], ss, 700, INK2)
        y = nb + G

    # 아래 — 수거 → 가공 → 제품화
    y -= G
    kit.text(ax, cx, y + 20, '대회마다 넓혀 간 흐름', ss, 600, INK2, ha='center')
    cy = y + 46
    words = [('커피박 수거', 'sage'), ('가공', 'stone'), ('제품화', 'honey')]
    pw = [kit.width(s, ms, 700) + 28 for s, _ in words]
    g = 30
    x = cx - (sum(pw) + 2 * g) / 2
    xs = []
    for (s, t), w in zip(words, pw):
        pill(ax, x, cy, s, t, ms, pad=14, h=34)
        xs.append((x, w))
        x += w + g
    for (x0, w0), (x1, _) in zip(xs, xs[1:]):
        kit.arrow(ax, [(x0 + w0, cy), (x1, cy)], head=7)
    print('phone content bottom', cy + 17)
    return fig


def build():
    kit.save(arch(), 'coffee-box-arch.svg')
    kit.save(arch_sm(), 'coffee-box-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
