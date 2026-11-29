"""Re:cap × 전북현대 업사이클(recap-jbmotors) — 자원 순환 흐름도.

  recap-jbmotors-arch.svg / -arch-sm.svg
      회수 · 가공: 전북 지역 폐키보드 수거 → 세척 · 검수 → 분해 → 키캡(UV 프린팅 디자인 각인) / 스위치(기능 검수로 재사용 선별)
                   → Click to Green 키캡 키링 4구(누르면 녹색 LED · 전북현대 상징색)
      사업화: Drive Up 창업캠프 대상(2025.08.07 · 전북특별자치도지사상 · 전북현대모터스FC상) → 전북현대모터스FC 협업 → 제품 개선 · 실제 생산
      판매 · 환원: Green Cycle 팝업(전주월드컵경기장 · 2026.04.04) → 판매 1시간 만에 준비 수량 완판 → 수익 전액 초록우산 기부
                   → 2026 산학연협력 EXPO 앵커사업단 성과물로 전시(휴대폰 그림에서는 생략)
      협업 구조: Re:cap(팀장 권용현 · 3명) · 전북현대모터스FC · ㈜위사이클 · 전북권 대학 · RISE 사업단 · 소비자 · 축구 팬

사실의 근거: Notion 프로젝트 페이지(진행 과정 · 실제 판매 · 사회적 임팩트 · 협업 구조), 2025 수상 정리(Drive Up 항목),
제품 소개(media/projects/recap-jbmotors/07), 부스 안내판(01), 상장(04 · 05 · 06), press.json · awards.json · briefs.json.
판매 수량 · 판매가 · 기부 금액 · 수거량 · LED 회로 구성은 기록이 없어 그리지 않는다.
"""
from matplotlib.patches import Circle
from matplotlib.lines import Line2D
import kit
from kit import INK, INK2, MUTE, LINE, TINT, PAPER

WHITE = '#FFFDF9'
HONEY, STONE, BLUE, SAGE = (TINT[k] for k in ('honey', 'stone', 'blue', 'sage'))
COLLAB = [('Re:cap · 3명', ['팀장 권용현', '아이디어 · 굿즈 기획'], True),
          ('전북현대모터스FC', ['스포츠 IP · 팝업 · 판매'], False),
          ('㈜위사이클', ['업사이클링 제품 보육 · 제작'], False),
          ('전북권 대학 · RISE 사업단', ['창업 프로그램 연계'], False),
          ('소비자 · 축구 팬', ['구매로 시장성 검증'], False)]


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def seg(ax, pts, color=INK2, lw=1.6, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='butt', dash_capstyle='butt',
                       solid_joinstyle='miter'))


def mod(ax, x, y, w, h, title, tint, sub=None, size=17, ssize=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, ssize, 500, MUTE)


def box(ax, x, y, w, h, mains, subs=(), tint='sage', solid=True, ms=15, ss=13.5):
    mains = mains if isinstance(mains, list) else [mains]
    rows = [(m, ms, 700, INK) for m in mains] + [(s, ss, 500, INK2) for s in subs]
    kit.block(ax, x, y, w, h, rows, tint, solid=solid)
    return (x, y, w, h)


def led(ax, cx, cy, r=6):
    """녹색 빛 — 동그라미 두 겹"""
    ax.add_patch(Circle((cx, cy), r * 1.8, fc='#CFE0C4', ec='none', zorder=6))
    ax.add_patch(Circle((cx, cy), r, fc='#4C8744', ec='none', zorder=6.1))


def wrap(ax, pts, label, ly, color=INK2, size=13.5, lx=None):
    """줄 바꿈 화살표 — 가로 구간(ly)에 이름을 얹는다(선은 이름 앞뒤로 끊김)"""
    # pts: [(x0,y0) 블록 아래, (x0,ly), (xl,ly), (xl,y2), (x2,y2) 블록 왼쪽]
    (x0, y0), (_, _), (xl, _), (_, y2), (x2, _) = pts
    lw_ = kit.width(label, size, 700)
    lx = lx if lx is not None else (x0 + xl) / 2
    seg(ax, [(x0, y0), (x0, ly), (lx + lw_ / 2 + 10, ly)], color)
    seg(ax, [(lx - lw_ / 2 - 10, ly), (xl, ly), (xl, y2), (x2 - 9, y2)], color)
    kit.arrow(ax, [(xl, y2), (x2, y2)], color=color)
    kit.text(ax, lx, ly + size * .36, label, size, 700, color, ha='center')


# ── 넓은 그림 ───────────────────────────────────────────────────────────────────────────
def arch():
    W, H = 1100, 532
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    LX, LR = 26, 792              # 레인 왼쪽 · 오른쪽(왼쪽 10 px 길은 줄 바꿈 화살표)
    lane_x = 11
    IX = LX + 16
    rows = [(14, 196), (238, 360), (402, 518)]   # 레인 위 · 아래

    # 레인 1 회수 · 가공
    y0, y1 = rows[0]
    mod(ax, LX, y0, LR - LX, y1 - y0, '회수 · 가공', 'sage', sub='전북 지역 폐키보드')
    yc = (y0 + 44 + y1 - 12) / 2
    bh = 72
    x = IX
    b1 = box(ax, x, yc - bh / 2, 108, bh, '폐키보드', ['수거'], 'sage', solid=False); x += 108 + 26
    b2 = box(ax, x, yc - bh / 2, 92, bh, '세척 · 검수', [], 'sage', solid=False); x += 92 + 26
    b3 = box(ax, x, yc - bh / 2, 64, bh, '분해', [], 'sage', solid=False); x += 64 + 40
    sw = 178
    kh = 54
    k1 = box(ax, x, yc - kh - 5, sw, kh, '키캡', ['UV 프린팅 디자인 각인'], 'sage', solid=False)
    k2 = box(ax, x, yc + 5, sw, kh, '스위치', ['기능 검수로 재사용 선별'], 'sage', solid=False)
    x += sw + 40
    b5 = (x, yc - 52, LR - 16 - x, 104)
    kit.rbox(ax, *b5, r=8, fc=SAGE[2], ec=SAGE[0], lw=1.3, z=3)
    kcx = b5[0] + b5[2] / 2
    kit.text(ax, kcx, b5[1] + 28, 'Click to Green', ms, 700, INK, ha='center')
    kit.text(ax, kcx, b5[1] + 50, '키캡 키링 4구', ss, 600, INK2, ha='center')
    led(ax, b5[0] + 22, b5[1] + 76, 5)
    kit.text(ax, b5[0] + 38, b5[1] + 81, '누르면 녹색 LED', ss, 600, SAGE[0])
    for a, b in ((b1, b2), (b2, b3)):
        kit.arrow(ax, [(a[0] + a[2], yc), (b[0], yc)], head=8)
    fx = b3[0] + b3[2] + 18
    seg(ax, [(b3[0] + b3[2], yc), (fx, yc)])
    for k in (k1, k2):
        kit.arrow(ax, [(fx, yc), (fx, k[1] + k[3] / 2), (k[0], k[1] + k[3] / 2)], head=8)
    mx = k1[0] + k1[2] + 18
    for k in (k1, k2):
        seg(ax, [(k[0] + k[2], k[1] + k[3] / 2), (mx, k[1] + k[3] / 2), (mx, yc)])
    kit.arrow(ax, [(mx, yc), (b5[0], yc)], head=8)

    # 레인 2 사업화
    y0, y1 = rows[1]
    mod(ax, LX, y0, LR - LX, y1 - y0, '사업화', 'blue', sub='구단과 함께 실제 제품으로')
    yc2 = (y0 + 44 + y1 - 12) / 2
    bh2 = 64
    c1 = box(ax, IX, yc2 - bh2 / 2, 268, bh2, 'Drive Up 창업캠프 대상', ['전북특별자치도지사상 · 전북현대모터스FC상'], 'blue', solid=False)
    c2 = box(ax, c1[0] + 268 + 40, yc2 - bh2 / 2, 206, bh2, '전북현대모터스FC', ['협업 논의'], 'blue', solid=False)
    c3x = c2[0] + 206 + 40
    c3 = box(ax, c3x, yc2 - bh2 / 2, LR - 16 - c3x, bh2, '제품 개선', ['실제 생산'], 'blue')
    for a, b in ((c1, c2), (c2, c3)):
        kit.arrow(ax, [(a[0] + a[2], yc2), (b[0], yc2)], head=8)
    kit.text(ax, LR - 18, y0 + 31, '2025.08.07 대상', ss, 600, INK2, ha='right')

    # 레인 3 판매 · 환원
    y0, y1 = rows[2]
    mod(ax, LX, y0, LR - LX, y1 - y0, '판매 · 환원', 'honey', sub='전북현대–울산 HD 홈경기')
    yc3 = (y0 + 44 + y1 - 12) / 2
    ws = [184, 158, 148]
    xs = [IX]
    for w in ws[:-1]:
        xs.append(xs[-1] + w + 30)
    xs.append(xs[-1] + ws[-1] + 30)
    items = [('Green Cycle 팝업', ['전주월드컵경기장'], False), ('1시간 만에 완판', ['준비 수량 전량'], True),
             ('수익 전액 기부', ['초록우산'], True), ('산학연협력 EXPO', ['앵커사업단 성과물로 전시'], False)]
    ds = []
    for i, (t, sb, solid) in enumerate(items):
        w = ws[i] if i < 3 else LR - 16 - xs[3]
        ds.append(box(ax, xs[i], yc3 - bh2 / 2, w, bh2, t, sb, 'honey', solid=solid))
    for a, b in zip(ds, ds[1:]):
        kit.arrow(ax, [(a[0] + a[2], yc3), (b[0], yc3)], head=8)
    kit.text(ax, LR - 18, y0 + 31, '2026.04.04 판매', ss, 600, INK2, ha='right')

    # 레인 사이 — 줄 바꿈 화살표
    g1 = (rows[0][1] + rows[1][0]) / 2
    wrap(ax, [(kcx, b5[1] + b5[3]), (kcx, g1), (lane_x, g1), (lane_x, yc2), (c1[0], yc2)], '시제품', g1, lx=(LX + LR) / 2)
    g2 = (rows[1][1] + rows[2][0]) / 2
    c3c = c3[0] + c3[2] / 2
    wrap(ax, [(c3c, c3[1] + c3[3]), (c3c, g2), (lane_x, g2), (lane_x, yc3), (ds[0][0], yc3)], '구단 입점', g2, lx=(LX + LR) / 2)

    # 오른쪽 — 협업 구조
    CX0, CX1 = 816, 1088
    kit.rbox(ax, CX0, 14, CX1 - CX0, rows[2][1] - 14, r=16, fc=STONE[1], ec=STONE[0], lw=1.6, ls=(0, (5, 3)), z=1)
    kit.text(ax, CX0 + 18, 14 + 31, '협업 구조', 17, 700, INK)
    ey = 62
    hs = [84 if len(c[1]) > 1 else 70 for c in COLLAB]
    eg = (rows[2][1] - 14 - ey - sum(hs)) / (len(hs) - 1)
    for (name, subs, mine), h in zip(COLLAB, hs):
        bx = (CX0 + 14, ey, CX1 - CX0 - 28, h)
        kit.rbox(ax, *bx, r=8, fc=SAGE[2] if mine else WHITE, ec=SAGE[0] if mine else STONE[0], lw=1.2, z=3)
        kit.text(ax, bx[0] + 14, ey + 27, name, ms, 700, INK)
        for k, sb in enumerate(subs):
            kit.text(ax, bx[0] + 14, ey + 50 + k * 20, sb, ss, 500, INK2)
        ey += h + eg
    return fig


# ── 휴대폰 세로 ─────────────────────────────────────────────────────────────────────────
def arch_sm():
    W, H = 360, 656
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    L, R = 12, 348
    IL, IR = L + 12, R - 12
    IW = IR - IL
    cx = (L + R) / 2
    G = 22

    def gap_arrow(y0, y1, label):
        kit.arrow(ax, [(cx, y0), (cx, y1)], head=7)
        kit.text(ax, cx + 10, (y0 + y1) / 2 + ss * .36, label, ss, 700, INK2)

    # 회수 · 가공
    y = 8
    r1h, kh, gg = 32, 48, 12
    fork = 22                       # 분해 → 키캡 · 스위치 갈림 간격
    h1 = 40 + r1h + fork + kh + gg + kh + 12
    mod(ax, L, y, R - L, h1, '회수 · 가공', 'sage', sub='전북 지역 폐키보드', size=ts, ssize=ss)
    words = ['폐키보드 수거', '세척 · 검수', '분해']
    wl = [kit.width(s, ms, 700) + 20 for s in words]
    ag = (IW - sum(wl)) / 2
    x = IL
    ry = y + 40
    bs = []
    for s, w in zip(words, wl):
        kit.block(ax, x, ry, w, r1h, [(s, ms, 700, INK)], 'sage', solid=False)
        bs.append((x, ry, w, r1h))
        x += w + ag
    for a, b in zip(bs, bs[1:]):
        kit.arrow(ax, [(a[0] + a[2], ry + r1h / 2), (b[0], ry + r1h / 2)], head=7)
    ky = ry + r1h + fork
    kw = (IW - 10) / 2
    k1 = box(ax, IL, ky, kw, kh, '키캡', ['UV 프린팅 각인'], 'sage', solid=False, ms=ms, ss=ss)
    k2 = box(ax, IL + kw + 10, ky, kw, kh, '스위치', ['기능 검수 · 선별'], 'sage', solid=False, ms=ms, ss=ss)
    d = bs[2]
    dx = d[0] + d[2] / 2
    fy = ky - 10
    seg(ax, [(dx, d[1] + d[3]), (dx, fy)], lw=1.4)
    seg(ax, [(k1[0] + kw / 2, fy), (dx, fy)], lw=1.4)
    for k in (k1, k2):
        kit.arrow(ax, [(k[0] + kw / 2, fy), (k[0] + kw / 2, ky)], head=6, lw=1.4)
    ty = ky + kh + gg
    kb = (IL, ty, IW, kh)
    kit.rbox(ax, *kb, r=8, fc=SAGE[2], ec=SAGE[0], lw=1.2, z=3)
    tw = kit.text(ax, IL + 14, ty + kh / 2 + ms * .36, 'Click to Green 키링', ms, 700, INK)
    led(ax, IL + 14 + tw + 22, ty + kh / 2, 4.5)
    kit.text(ax, IL + 14 + tw + 34, ty + kh / 2 + ss * .36, '누르면 녹색 LED', ss, 600, SAGE[0])
    for k in (k1, k2):
        kit.arrow(ax, [(k[0] + kw / 2, ky + kh), (k[0] + kw / 2, ty)], head=6, lw=1.4)
    b1 = y + h1

    def rows_mod(y, title, tint, sub, rows, solid_idx=()):
        rh, rg = 32, 4
        h = 40 + len(rows) * rh + (len(rows) - 1) * rg + 12
        edge, bg, fill = TINT[tint]
        mod(ax, L, y, R - L, h, title, tint, sub=sub, size=ts, ssize=ss)
        for k, (t, sb) in enumerate(rows):
            yy = y + 40 + k * (rh + rg)
            kit.rbox(ax, IL, yy, IW, rh, r=8, fc=fill if k in solid_idx else WHITE, ec=edge, lw=1.2, z=3)
            kit.text(ax, IL + 12, yy + rh / 2 + ms * .36, t, ms, 700, INK)
            kit.text(ax, IL + 128, yy + rh / 2 + ss * .36, sb, ss, 500, INK2)
        return y + h

    y2 = b1 + G
    gap_arrow(b1, y2, '시제품')
    b2 = rows_mod(y2, '사업화', 'blue', '2025.08.07 대상',
                  [('Drive Up 대상', '도지사상 · 전북현대FC상'), ('구단 협업', '전북현대모터스FC'), ('제품 개선', '실제 생산')], (2,))
    y3 = b2 + G
    gap_arrow(b2, y3, '구단 입점')
    b3 = rows_mod(y3, '판매 · 환원', 'honey', '2026.04.04',
                  [('Green Cycle 팝업', '전주월드컵경기장'), ('1시간 만에 완판', '준비 수량 전량'),
                   ('수익 전액 기부', '초록우산')], (1, 2))

    # 협업 구조
    y4 = b3 + 10
    h4 = H - 6 - y4
    kit.rbox(ax, L, y4, R - L, h4, r=14, fc=STONE[1], ec=STONE[0], lw=1.4, ls=(0, (5, 3)), z=1)
    w1 = kit.text(ax, IL, y4 + 26, '협업', ms, 700, INK)
    kit.text(ax, IL + w1 + 10, y4 + 26, 'Re:cap 3명 · 팀장 권용현', ss, 600, INK2)
    kit.text(ax, IL, y4 + 48, '전북현대모터스FC · ㈜위사이클 · RISE 사업단 · 축구 팬', ss, 500, INK2)
    print('phone collab', y4, y4 + h4)
    return fig


def build():
    kit.save(arch(), 'recap-jbmotors-arch.svg')
    kit.save(arch_sm(), 'recap-jbmotors-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
