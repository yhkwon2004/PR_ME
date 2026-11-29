"""Kakao FANance · 팬 참여형 웹툰 크라우드펀딩 웹앱(kakao-fin-next) — 시스템 구조도.

  kakao-fin-next-arch.svg / -arch-sm.svg  프론트엔드(Next.js 15 App Router · React 19 · TypeScript)의 투자 흐름
                                          (/login → / 홈 → /webtoon/[slug] → 투자 금액 입력 → /mypage)이 Supabase(Auth · Storage ·
                                          PostgreSQL)와 주고받는 구조. ① 조회(webtoons → 홈) ② 검증(React Hook Form + Zod, 실패 시 재입력)
                                          ③ 기록(investments INSERT · asset_history 갱신) ④ 시각화(asset_history → Recharts 수익률 그래프).
                                          오른쪽은 외부 OAuth(Google · Kakao · Naver) · Vercel 배포 · 수익률 식, 아래 띠는 UI 기반.

사실의 근거: Notion 프로젝트 페이지(시스템 아키텍처 · 데이터 흐름 · 프로젝트 구조 · 데이터베이스 설계 · 수익률 계산 로직 ·
핵심 기능 구현 · 기술 스택)와 media/projects/kakao-fin-next/07(사용자 흐름) · 08(시스템 구성) · 09(ERD).
실제 결제 · 마일리지 · 멱등성 키 같은 내용은 자료에 없어 그리지 않는다.
글자: 넓은 그림 1120 px 폭에 보조 글 13.5 px 이상, 휴대폰 그림 360 px 폭에 12.5 px 이상.
"""
import math
from matplotlib.patches import Circle, Polygon
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
SAGE, HONEY, BLUE, PLUM, STONE = (TINT[k] for k in ('sage', 'honey', 'blue', 'plum', 'stone'))
DASH = (0, (5, 3))
_E = {}


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def _ext(runs):
    asc = desc = 0
    for r in runs:
        t, sz, wt = r[0], r[1], r[2]
        k = (t, sz, wt)
        if k not in _E:
            e = TextPath((0, 0), t, size=sz, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[wt])).get_extents()
            _E[k] = (e.y1, -e.y0)
        a, d = _E[k]
        asc, desc = max(asc, a), max(desc, d)
    return asc, desc


def base(runs, cy):
    a, d = _ext(runs)
    return cy + (a - d) / 2


def say_c(ax, x, cy, s, size=15, weight=600, color=INK, ha='center', z=6):
    """잉크 위아래 가운데가 cy인 한 줄"""
    return kit.text(ax, x, base([(s, size, weight)], cy), s, size, weight, color, ha=ha, z=z)


def runs_c(ax, x, cy, runs, ha='center', z=6):
    return kit.say(ax, x, base(runs, cy), runs, ha=ha, z=z)


def seg(ax, pts, color=INK2, lw=1.6, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='butt', dash_capstyle='butt'))


def box(ax, x, y, w, h, lines, tint, solid=True, dashed=False, gap=6, r=8, z=3):
    """둥근 상자 + 가운데 줄들(잉크 기준). lines: 줄마다 runs [(글, 크기, 굵기, 색)]"""
    edge, bg, fill = tint
    kit.rbox(ax, x, y, w, h, r=r, fc=fill if solid else WHITE, ec=edge, lw=1.3, ls=DASH if dashed else '-', z=z)
    exts = [_ext(l) for l in lines]
    tot = sum(a + d for a, d in exts) + gap * (len(lines) - 1)
    yy = y + (h - tot) / 2
    for l, (a, d) in zip(lines, exts):
        kit.say(ax, x + w / 2, yy + a, l, ha='center', z=z + 3)
        yy += a + d + gap


def mod(ax, x, y, w, h, title, tint, sub=None, size=18, sub_size=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, sub_size, 500, MUTE)


def badge(ax, cx, cy, n, size=13.5, fc=INK):
    """번호 동그라미"""
    ax.add_patch(Circle((cx, cy), size * .82, fc=fc, ec='none', zorder=8))
    say_c(ax, cx, cy, str(n), size, 700, WHITE, z=9)


def blabel(ax, x, cy, n, s, size=13.5, ha='center', color=INK2, weight=600):
    """번호 동그라미 + 글 한 줄. ha='center'면 x가 묶음 가운데"""
    r = size * .82
    tw = kit.width(s, size, weight)
    w = 2 * r + 6 + tw
    x0 = x - w / 2 if ha == 'center' else x - w if ha == 'right' else x
    badge(ax, x0 + r, cy, n, size)
    say_c(ax, x0 + 2 * r + 6, cy, s, size, weight, color, ha='left')
    return w


def pill(ax, x, cy, s, size=15, fc=INK, color=WHITE, weight=600, pad=12):
    """어두운 알약 — 글 위아래로 8.5 px. x는 왼쪽 끝. 폭을 돌려준다"""
    tw = kit.width(s, size, weight)
    a, d = _ext([(s, size, weight)])
    h = a + d + 17
    kit.rbox(ax, x, cy - h / 2, tw + 2 * pad, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    kit.text(ax, x + pad, base([(s, size, weight)], cy), s, size, weight, color, z=8)
    return tw + 2 * pad


def chip(ax, x, y, w, h, runs, tint, solid=True, dashed=False, r=7, ha='center', pad=12):
    edge, bg, fill = tint
    kit.rbox(ax, x, y, w, h, r=r, fc=fill if solid else WHITE, ec=edge, lw=1.0, ls=(0, (3, 2)) if dashed else '-', z=5)
    if ha == 'center':
        runs_c(ax, x + w / 2, y + h / 2, runs, z=6)
    else:
        runs_c(ax, x + pad, y + h / 2, runs, ha='left', z=6)


# ── 1. 시스템 구조(넓은 그림) ─────────────────────────────────────────────────────────────
def arch():
    W, H = 1120, 600
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    top, bot = 16, 528

    # ── 프론트엔드
    FX, FW = 16, 480
    mod(ax, FX, top, FW, bot - top, '프론트엔드', 'sage', sub='Next.js 15 App Router · React 19 · TypeScript')
    PX, PW = 220, 256                                  # 화면 줄
    LX, LW = 36, 150                                   # 왼쪽 보조 줄
    ph = 50
    rows = {1: 56, 2: 191, 3: 275, 4: 359, 5: 463}     # 화면 상자 위 끝
    cy = {k: v + ph / 2 for k, v in rows.items()}
    pages = {
        1: [[('/login', ms, 700, INK)], [('로그인 · 회원가입', ss, 500, INK2)]],
        2: [[('/', ms, 700, INK), (' 홈', ms, 600, INK)], [('웹툰 펀딩 목록', ss, 500, INK2)]],
        3: [[('/webtoon/[slug]', ms, 700, INK)], [('목표액 · 달성률 · 수익률', ss, 500, INK2)]],
        4: [[('투자 금액 입력', ms, 700, INK)], [('React Hook Form + Zod', ss, 500, INK2)]],
        5: [[('/mypage', ms, 700, INK)], [('Recharts 자산 · 수익률 그래프', ss, 500, INK2)]],
    }
    for k, l in pages.items():
        box(ax, PX, rows[k], PW, ph, l, SAGE, solid=(k != 4))
    ax_ = PX + 56                                      # 화면 사이 세로 화살표 x
    for k in (1, 2, 3, 4):
        kit.arrow(ax, [(ax_, rows[k] + ph), (ax_, rows[k + 1])])
    say_c(ax, ax_ + 12, (rows[2] + ph + rows[3]) / 2, '웹툰 선택', ss, 600, INK2, ha='left')
    say_c(ax, ax_ + 12, (rows[3] + ph + rows[4]) / 2, '투자하기', ss, 600, INK2, ha='left')
    g4 = (rows[4] + ph + rows[5]) / 2
    say_c(ax, ax_ + 12, g4 - 10, '성공 → 투자 완료 알림', ss, 600, INK2, ha='left')
    say_c(ax, ax_ + 12, g4 + 10, 'Sonner Toast', ss, 500, MUTE, ha='left')

    # 사용자 접속 → /login
    pw = pill(ax, LX, cy[1], '사용자 접속', ms)
    kit.arrow(ax, [(LX + pw, cy[1]), (PX, cy[1])])
    # /community ⇄ 홈
    box(ax, LX, rows[2], LW, ph, [[('/community', ms, 700, INK)], [('투자자 소통', ss, 500, INK2)]], SAGE, solid=False)
    kit.arrow(ax, [(LX + LW, cy[2]), (PX, cy[2])], ls=(0, (3, 2.5)), head=8, both=True)
    # ② 검증 실패 → 재입력(되돌이 화살표)
    y0, y1, lx = cy[4] - 11, cy[4] + 11, PX - 22
    kit.arrow(ax, [(PX, y0), (lx, y0), (lx, y1), (PX, y1)], color=SAGE[0], head=8)
    blabel(ax, lx - 10, cy[4] - 10, 2, '검증 실패', ha='right', color=INK)
    say_c(ax, lx - 10, cy[4] + 11, '→ 다시 입력', ss, 500, INK2, ha='right')

    # ── Supabase
    SX0, SW0 = 586, 290
    mod(ax, SX0, top, SW0, bot - top, 'Supabase', 'honey', sub='BaaS · JavaScript SDK')
    SX, SW = SX0 + 18, SW0 - 36
    ay, ah = 62, 36
    box(ax, SX, ay, SW, ah, [[('Auth', ms, 700, INK), ('  OAuth 2.0', ss, 500, INK2)]], HONEY)
    sy = ay + ah + 8
    box(ax, SX, sy, SW, ah, [[('Storage', ms, 700, INK), ('  이미지 · 웹툰 썸네일', ss, 500, INK2)]], HONEY)
    gy0 = sy + ah + 10
    gy1 = bot - 12
    kit.rbox(ax, SX, gy0, SW, gy1 - gy0, r=8, fc=WHITE, ec=HONEY[0], lw=1.3, z=3)
    say_c(ax, SX + 14, gy0 + 22, 'PostgreSQL', ms, 700, INK, ha='left')
    say_c(ax, SX + SW - 14, gy0 + 22, '테이블 6개', ss, 500, MUTE, ha='right')
    CX, CW, chh = SX + 12, SW - 24, 32
    tables = {2: ('webtoons', ' · title · genre'), 3: ('webtoon_details', ' · funding_rate'),
              4: ('investments', ' · amount'), 5: ('asset_history', ' · balance')}
    for k, (a, b) in tables.items():
        chip(ax, CX, cy[k] - chh / 2, CW, chh, [(a, ms, 600, INK), (b, ss, 500, INK2)], HONEY, ha='left')
    uy = (cy[4] + chh / 2 + cy[5] - chh / 2) / 2
    hw = (CW - 8) / 2
    chip(ax, CX, uy - chh / 2, hw, chh, [('users', ms, 600, INK)], HONEY, solid=False)
    chip(ax, CX + hw + 8, uy - chh / 2, hw, chh, [('favorites', ms, 600, INK)], HONEY, solid=False)

    # ── 두 모듈 사이 흐름
    gx0, gx1 = PX + PW, SX                             # 화살표 시작 · 끝 x
    mx = (FX + FW + SX0) / 2                           # 글 자리 가운데
    r1y = ay + ah / 2
    kit.arrow(ax, [(gx0, r1y), (gx1, r1y)], both=True)
    say_c(ax, mx, r1y - 14, 'OAuth', ss, 600, INK2)
    kit.arrow(ax, [(gx1, cy[2]), (gx0, cy[2])])
    blabel(ax, mx, cy[2] - 15, 1, '조회')
    kit.arrow(ax, [(gx1, cy[3]), (gx0, cy[3])], ls=(0, (4, 3)))
    say_c(ax, mx, cy[3] - 15, '실시간 구독', ss, 600, INK2)
    fx = mx - 16                                       # ③ 갈림 x
    up, lo = cy[4], cy[5] - 8
    kit.arrow(ax, [(gx0, up), (gx1, up)], color=HONEY[0])
    seg(ax, [(fx, up), (fx, lo), (gx1 - 9, lo)], color=HONEY[0])
    kit.arrow(ax, [(fx, lo), (gx1, lo)], color=HONEY[0])
    blabel(ax, mx, up - 15, 3, 'INSERT')
    say_c(ax, fx + 8, lo - 14, '갱신', ss, 600, INK2, ha='left')
    dn = cy[5] + 8
    kit.arrow(ax, [(gx1, dn), (gx0, dn)])
    blabel(ax, mx, dn + 16, 4, '그래프')

    # ── 오른쪽: 외부 OAuth · 배포 · 수익률
    RX, RW = 896, W - 16 - 896
    IX, IW = RX + 18, RW - 36
    mod(ax, RX, top, RW, 120 - top, '외부 OAuth', 'stone', size=17)
    box(ax, IX, ay, IW, ah, [[('Google · Kakao · Naver', ss, 600, INK)]], STONE)
    kit.arrow(ax, [(SX + SW, ay + ah / 2), (IX, ay + ah / 2)], both=True, head=8)
    dy0 = 136
    mod(ax, RX, dy0, RW, 240 - dy0, '배포', 'stone', size=17)
    box(ax, IX, dy0 + 46, IW, 44, [[('Vercel', ms, 700, INK), (' · pnpm', ss, 500, INK2)]], STONE)
    fy0 = 256
    mod(ax, RX, fy0, RW, bot - fy0, '', 'plum', size=17)
    blabel(ax, RX + 18, fy0 + 30, 4, '수익률', size=17, ha='left', color=INK, weight=700)
    say_c(ax, RX + 18, fy0 + 58, '/mypage Recharts 그래프', ss, 500, MUTE, ha='left')
    fcx = RX + RW / 2
    num, den, x100 = '현재 가치 − 투자 원금', '투자 원금', '× 100'
    nw, xw = kit.width(num, ms, 600), kit.width(x100, ms, 600)
    fw = nw + 12 + xw
    fx0 = fcx - fw / 2
    ky = (fy0 + 70 + bot) / 2 + 14                    # 분수 막대 y
    say_c(ax, fx0, ky - 52, '수익률 (%) =', ms, 600, INK, ha='left')
    say_c(ax, fx0 + nw / 2, ky - 15, num, ms, 600, INK)
    seg(ax, [(fx0, ky), (fx0 + nw, ky)], color=INK, lw=1.3, z=6)
    say_c(ax, fx0 + nw / 2, ky + 16, den, ms, 600, INK)
    say_c(ax, fx0 + nw + 12, ky, x100, ms, 600, INK, ha='left')

    # ── 아래 띠: 앱 기반
    by0, by1 = bot + 14, H - 14
    kit.rbox(ax, 16, by0, W - 32, by1 - by0, r=14, fc=STONE[1], ec=STONE[0], lw=1.4, ls=DASH, z=1)
    bcy = (by0 + by1) / 2
    x = 36 + say_c(ax, 36, bcy, 'UI 기반', 16, 700, INK, ha='left') + 20
    items = [[('shadcn/ui + Radix UI', 14, 600, INK), (' 30개 이상', 13.5, 500, INK2)],
             [('Tailwind CSS', 14, 600, INK), (' · CSS 변수 색상', 13.5, 500, INK2)],
             [('next-themes', 14, 600, INK), (' · 다크/라이트 모드', 13.5, 500, INK2)]]
    ws = [sum(kit.width(t, s, w) for t, s, w, _ in it) + 28 for it in items]
    gap = (W - 36 - x - sum(ws)) / (len(items) - 1)
    for it, w in zip(items, ws):
        chip(ax, x, bcy - 17, w, 34, it, STONE)
        x += w + gap
    return fig


# ── 1-sm. 시스템 구조(휴대폰 세로) ────────────────────────────────────────────────────────
def arch_sm():
    W, H = 360, 666
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    MX, MW = 10, 340
    IX, IW = MX + 14, MW - 28
    RE = MX + MW - 14                                 # 안쪽 오른쪽 끝

    # 프론트엔드 — 화면 상자(왼쪽) + Supabase와 주고받는 것(오른쪽 번호)
    f0 = 6
    ph, gap = 32, 28
    p0 = f0 + 44
    ys = [p0 + i * (ph + gap) for i in range(5)]
    f1 = ys[-1] + ph + 14
    mod(ax, MX, f0, MW, f1 - f0, '프론트엔드', 'sage', sub='Next.js 15 · React 19', size=ts, sub_size=ss)
    BW = 190
    pages = [[('/login', ms, 700, INK), (' · 소셜 로그인', ss, 500, INK2)],
             [('/', ms, 700, INK), (' 홈 · 펀딩 목록', ss, 500, INK2)],
             [('/webtoon/[slug]', ms, 700, INK), (' · 상세', ss, 500, INK2)],
             [('투자 금액 입력', ms, 700, INK), (' · Zod', ss, 500, INK2)],
             [('/mypage', ms, 700, INK), (' · Recharts', ss, 500, INK2)]]
    ax_ = IX + 28
    for i, (y, r) in enumerate(zip(ys, pages)):
        chip(ax, IX, y, BW, ph, r, SAGE, solid=(i != 3), ha='left', pad=10)
        if i:
            kit.arrow(ax, [(ax_, ys[i - 1] + ph), (ax_, y)], head=7)
    for i, t in ((1, '웹툰 선택'), (2, '투자하기'), (3, '성공 → 완료 알림 · Sonner Toast')):
        say_c(ax, ax_ + 10, ys[i] + ph + gap / 2, t, ss, 500, INK2, ha='left')
    bx = IX + BW + 12
    say_c(ax, bx, ys[0] + ph / 2, 'OAuth 로그인', ss, 600, INK2, ha='left')
    blabel(ax, bx, ys[1] + ph / 2, 1, '조회', ss, ha='left')
    say_c(ax, bx, ys[2] + ph / 2, '실시간 구독', ss, 600, INK2, ha='left')
    w2 = blabel(ax, bx, ys[3] + ph / 2, 2, '검증', ss, ha='left')
    blabel(ax, bx + w2 + 8, ys[3] + ph / 2, 3, '기록', ss, ha='left')
    blabel(ax, bx, ys[4] + ph / 2, 4, '그래프', ss, ha='left')

    # SDK 연결
    s0 = f1 + 28
    kit.arrow(ax, [(ax_, f1), (ax_, s0)], both=True, head=7)
    say_c(ax, ax_ + 12, (f1 + s0) / 2, 'Supabase JavaScript SDK', ss, 600, INK2, ha='left')

    # Supabase
    a0 = s0 + 42
    ah = 30
    g0 = a0 + ah + 10
    cw, chh, cg = (IW - 24 - 8) / 2, 28, 6
    g1 = g0 + 34 + 2 * chh + cg + 12
    s1 = g1 + 12
    mod(ax, MX, s0, MW, s1 - s0, 'Supabase', 'honey', sub='BaaS', size=ts, sub_size=ss)
    hw = (IW - 8) / 2
    chip(ax, IX, a0, hw, ah, [('Auth', ms, 700, INK), (' · OAuth 2.0', ss, 500, INK2)], HONEY)
    chip(ax, IX + hw + 8, a0, hw, ah, [('Storage', ms, 700, INK), (' · 썸네일', ss, 500, INK2)], HONEY)
    kit.rbox(ax, IX, g0, IW, g1 - g0, r=8, fc=WHITE, ec=HONEY[0], lw=1.2, z=3)
    say_c(ax, IX + 12, g0 + 18, 'PostgreSQL', ms, 700, INK, ha='left')
    say_c(ax, IX + IW - 12, g0 + 18, '+ users · favorites', ss, 500, MUTE, ha='right')
    cx0, cx1 = IX + 12, IX + 12 + cw + 8
    grid = [((cx0, 'webtoons', (1,)), (cx1, 'webtoon_details', (1,))),
            ((cx0, 'investments', (3,)), (cx1, 'asset_history', (3, 4)))]
    for j, row in enumerate(grid):
        yy = g0 + 34 + j * (chh + cg)
        for x, name, ns in row:
            chip(ax, x, yy, cw, chh, [(name, ss, 600, INK)], HONEY, ha='left', pad=9)
            for q, v in enumerate(reversed(ns)):
                badge(ax, x + cw - 14 - q * 23, yy + chh / 2, v, ss)

    # 아래 띠: 외부 OAuth · 배포 · 수익률 · UI
    b0 = s1 + 8
    b1 = H - 6
    kit.rbox(ax, MX, b0, MW, b1 - b0, r=12, fc=STONE[1], ec=STONE[0], lw=1.2, ls=DASH, z=1)
    ly = [b0 + 21, b0 + 45, b0 + 70]
    kit.say(ax, IX, base([('외부 OAuth', ss, 700)], ly[0]), [('외부 OAuth  ', ss, 700, INK), ('Google · Kakao · Naver', ss, 500, INK2)])
    kit.say(ax, IX, base([('배포', ss, 700)], ly[1]), [('배포  ', ss, 700, INK), ('Vercel · pnpm', ss, 500, INK2)])
    blabel(ax, IX, ly[2], 4, '수익률 = (현재 가치 − 투자 원금) ÷ 투자 원금 × 100', ss, ha='left', color=INK)
    return fig


def build():
    kit.save(arch(), 'kakao-fin-next-arch.svg')
    kit.save(arch_sm(), 'kakao-fin-next-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
