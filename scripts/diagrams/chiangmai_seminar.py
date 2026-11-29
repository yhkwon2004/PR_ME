"""치앙마이 SW 교육 · 세미나(chiangmai-seminar) — 활동 구성과 현장 기록.

  chiangmai-seminar-arch.svg / -arch-sm.svg
      치앙마이대학교 · 2023: 소프트웨어 교육(해외 대학 교류 프로그램) · 세미나 발표(스마트 헬스케어 분야) ·
        국제 교류(해외 대학 구성원과 기술 경험 공유) → 얻은 경험(상대의 배경 · 이해 수준에 맞춘 기술 설명 · 국제 환경에서 전공 지식 공유)
      현장 기록: 포스트잇 보드 워크숍(현지 참여자들과 테이블에 모여 함께 작업)
        + 헬스케어 앱 콘셉트 6개 화면 — 시작 · 계정(Splash Page 'Hello Doctor' · Login ID / PW → SIGN UP · Sign Up
          username / password / email), 주요 화면(Profile Name · Age · Height · Weight · Email · DOB · Past Symptom
          Symptom · Start · End · Note · Consult With AI Searching… · OK · Download)

사실의 근거: Notion 프로젝트 페이지(활동 개요 · 주요 활동 · 얻은 경험 · 현장 기록), media/projects/chiangmai-seminar/01.webp(워크숍) ·
02.webp(Profile · Past Symptom · Consult With AI) · 03.webp(Splash Page · Login · Sign Up), history.js.
앱 콘셉트와 세미나 발표의 관계 · 작성자는 기록이 없어 둘을 잇지 않고, 화면 사이 이동도 Login의 SIGN UP 말고는 그리지 않는다.
SW 교육은 진행 · 연수 기록이 엇갈려 '교육'으로만 적는다. 화면 속 칸은 화면 시안에 적힌 항목 중 일부만 옮긴다.
글자: 넓은 그림 본문 15 px · 보조 13.5 px 이상, 휴대폰 그림 본문 14 px · 보조 12.5 px 이상.
"""
from matplotlib.patches import Circle, FancyBboxPatch
from matplotlib.lines import Line2D
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
SA, HO, BL, ST = 'sage', 'honey', 'blue', 'stone'
ASC, DSC = .78, .08
BLUE_E = TINT[BL][0]


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def _runs(r):
    return r if isinstance(r, list) else [r]


def say(ax, x, cy, runs, ha='left', z=6):
    runs = _runs(runs)
    sz = max(r[1] for r in runs)
    return kit.say(ax, x, cy + (ASC - DSC) / 2 * sz, runs, ha=ha, z=z)


def stack(ax, x, cy, rows, gap=6, ha='center', z=6):
    hs = [max(r[1] for r in _runs(row)) * (ASC + DSC) for row in rows]
    y = cy - (sum(hs) + gap * (len(rows) - 1)) / 2
    for row, h in zip(rows, hs):
        sz = max(r[1] for r in _runs(row))
        kit.say(ax, x, y + sz * ASC, _runs(row), ha=ha, z=z)
        y += h + gap


def seg(ax, pts, color=INK2, lw=1.5, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='butt', dash_capstyle='butt'))


def box(ax, x, y, w, h, rows, tint, solid=True, gap=6, lw=1.3, r=8):
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=r, fc=fill if solid else WHITE, ec=edge, lw=lw, z=3)
    stack(ax, x + w / 2, y + h / 2, rows, gap=gap)


def frame(ax, x, y, w, h, title, tint, sub=None, size=17, sub_size=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, sub_size, 500, MUTE)


def M(s, size=15, w=700, c=INK):
    return (s, size, w, c)


def S(s, size=13.5, w=500, c=INK2):
    return (s, size, w, c)


def board(ax, x, y, s=1.0):
    """포스트잇이 붙은 보드(이젤) 그림 — 왼쪽 위 x, y"""
    w, h = 46 * s, 34 * s
    edge = TINT[ST][0]
    for lx in (x + 10 * s, x + w - 10 * s):
        seg(ax, [(lx, y + h), (lx + (lx - x - w / 2) * .25, y + h + 12 * s)], color=edge, lw=1.3, z=3)
    kit.rbox(ax, x, y, w, h, r=3, fc=WHITE, ec=edge, lw=1.2, z=3.5)
    cols = [TINT[HO][2], TINT[SA][2], TINT[HO][2], TINT[SA][2], TINT[HO][2], TINT[SA][2]]
    for i, c in enumerate(cols):
        r_, c_ = divmod(i, 3)
        kit.rbox(ax, x + 6 * s + c_ * 12 * s, y + 6 * s + r_ * 12 * s, 9 * s, 9 * s, r=1, fc=c, ec='none', lw=0, z=4)


def person(ax, cx, top, r, z=4):
    """의사 그림(머리 + 어깨) — 화면 시안의 의사 그림을 단순화"""
    ax.add_patch(Circle((cx, top + r), r, fc=TINT[BL][2], ec=BLUE_E, lw=1.1 * kit.PT, zorder=z))
    bw, bh = r * 3.4, r * 1.9
    ax.add_patch(FancyBboxPatch((cx - bw / 2, top + 2 * r + 4), bw, bh, boxstyle=f'round,pad=0,rounding_size={r * .9}',
                                fc=WHITE, ec=BLUE_E, lw=1.1 * kit.PT, zorder=z))


def handset(ax, x, y, w, h, r=14):
    """휴대폰 화면 틀 + 위 스피커 줄"""
    kit.rbox(ax, x, y, w, h, r=r, fc=WHITE, ec=BLUE_E, lw=1.4, z=3)
    kit.rbox(ax, x + w / 2 - 13, y + 9, 26, 4, r=2, fc=LINE, ec='none', lw=0, z=4)


def field(ax, x, w, cy, s, size, pad=10):
    """입력 칸 — 이름 + 밑줄"""
    say(ax, x + pad, cy, [(s, size, 500, INK2)])
    seg(ax, [(x + pad, cy + size * .82), (x + w - pad, cy + size * .82)], color=LINE, lw=1.1, z=4)


def button(ax, x, w, y, h, s, size, pad=10, solid=True):
    kit.rbox(ax, x + pad, y, w - 2 * pad, h, r=h / 2, fc=BLUE_E if solid else WHITE, ec=BLUE_E, lw=1.1, z=4)
    say(ax, x + w / 2, y + h / 2, [(s, size, 700, WHITE if solid else BLUE_E)], ha='center', z=5)


# 화면 이름(한국어, 화면 시안의 이름)
SCREENS = [('시작 화면', 'Splash Page'), ('로그인', 'Login'), ('회원가입', 'Sign Up'),
           ('프로필', 'Profile'), ('증상 기록', 'Past Symptom'), ('AI 상담', 'Consult With AI')]


def screen_wide(ax, i, x, y, w, h):
    ss = 13.5
    handset(ax, x, y, w, h)
    cx = x + w / 2
    if i == 0:
        stack(ax, cx, y + 98, [('Hello', 18, 800, BLUE_E), ('Doctor', 18, 800, BLUE_E)], gap=8)
        person(ax, cx, y + 150, 13)
    elif i == 1:
        say(ax, cx, y + 46, [('LOGIN', 15, 800, BLUE_E)], ha='center')
        field(ax, x, w, y + 82, 'ID', ss)
        field(ax, x, w, y + 114, 'PW', ss)
        button(ax, x, w, y + 140, 28, 'LOGIN', ss)
        say(ax, cx, y + 200, [('SIGN UP', ss, 700, BLUE_E)], ha='center')
    elif i == 2:
        say(ax, cx, y + 46, [('SIGN UP', 15, 800, BLUE_E)], ha='center')
        for k, s in enumerate(['username', 'password', 'email']):
            field(ax, x, w, y + 82 + k * 32, s, ss)
        button(ax, x, w, y + 186, 28, 'SIGN UP', ss)
    elif i == 3:
        for k, s in enumerate(['Name', 'Age', 'Height', 'Weight', 'Email', 'DOB']):
            field(ax, x, w, y + 42 + k * 32, s, ss)
    elif i == 4:
        for k, s in enumerate(['Symptom', 'Start · End', 'Note']):
            field(ax, x, w, y + 42 + k * 32, s, ss)
        kit.rbox(ax, x + 10, y + 122, w - 20, 100, r=8, fc=TINT[BL][1], ec=LINE, lw=1.0, z=4)
    else:
        person(ax, cx, y + 22, 11)
        field(ax, x, w, y + 96, 'Searching…', ss)
        for k, f in enumerate([.9, .75, .9, .6]):
            seg(ax, [(x + 10, y + 124 + k * 11), (x + 10 + (w - 20) * f, y + 124 + k * 11)], color=LINE, lw=2.2, z=4)
        button(ax, x, w, y + 168, 28, 'OK', ss, solid=False)
        button(ax, x, w, y + 202, 28, 'Download', ss, solid=False)


# ── 넓은 그림 ──────────────────────────────────────────────────────────────────────────
def wide():
    W, H = 1100, 556
    fig, ax = kit.canvas(W, H)
    T, B = 16, 540
    A = (16, 266)                 # 치앙마이대학교
    Bm = (306, 1084)              # 현장 기록

    # 1. 활동
    frame(ax, A[0], T, A[1] - A[0], B - T, '치앙마이대학교', SA, sub='2023')
    bx, bw = A[0] + 18, A[1] - A[0] - 36
    acts = [((60, 64), [M('소프트웨어 교육'), S('해외 대학 교류 프로그램')]),
            ((138, 64), [M('세미나 발표'), S('스마트 헬스케어 분야')]),
            ((216, 82), [M('국제 교류'), S('해외 대학 구성원과'), S('기술 경험 공유')])]
    for (y, h), rows in acts:
        box(ax, bx, y, bw, h, rows, SA, solid=False, gap=6)
    ey = 334
    kit.arrow(ax, [(bx + bw / 2, 298), (bx + bw / 2, ey)], head=8)
    edge, bg, fill = TINT[SA]
    kit.rbox(ax, bx, ey, bw, B - 16 - ey, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    say(ax, bx + 16, ey + 26, [M('얻은 경험')])
    for k, rows in enumerate([[S('기술 내용을 상대의'), S('배경 · 이해 수준에 맞춰'), S('설명하는 역량')],
                              [S('국제 환경에서'), S('전공 지식을 공유한 경험')]]):
        yy = ey + 62 + k * 82
        ax.add_patch(Circle((bx + 21, yy - 1), 3, fc=edge, ec='none', zorder=6))
        stack(ax, bx + 32, yy + (len(rows) - 1) * 10.5, rows, gap=7.5, ha='left')

    # 2. 현장 기록
    frame(ax, Bm[0], T, Bm[1] - Bm[0], B - T, '현장 기록', HO)
    wx, ww = Bm[0] + 18, Bm[1] - Bm[0] - 36
    kit.rbox(ax, wx, 60, ww, 64, r=8, fc=TINT[HO][2], ec=TINT[HO][0], lw=1.3, z=3)
    board(ax, wx + 18, 70)
    say(ax, wx + 84, 80, [M('포스트잇 보드 워크숍')])
    say(ax, wx + 84, 104, [S('현지 참여자들과 테이블에 모여 함께 작업')])
    kit.arrow(ax, [(bx + bw, 92), (wx, 92)])

    # 3. 헬스케어 앱 콘셉트(현장 기록 안)
    m3 = (wx, 142, ww, B - 16 - 142)
    frame(ax, *m3, '헬스케어 앱 콘셉트', BL, sub='6개 화면')
    ix, iw = wx + 18, ww - 36
    gaps = [14, 30, 36, 14, 14]
    pw = (iw - sum(gaps)) / 6
    xs = [ix]
    for g in gaps:
        xs.append(xs[-1] + pw + g)
    py, ph = 222, 240
    for i in range(6):
        screen_wide(ax, i, xs[i], py, pw, ph)
        k, e = SCREENS[i]
        say(ax, xs[i] + pw / 2, py + ph + 22, [M(k)], ha='center')
        say(ax, xs[i] + pw / 2, py + ph + 42, [S(e, 13.5, 500, MUTE)], ha='center')
    # 묶음 이름
    for (a, b), lab in (((0, 2), '시작 · 계정'), ((3, 5), '주요 화면')):
        x0, x1 = xs[a] + 4, xs[b] + pw - 4
        tw = kit.width(lab, 13.5, 600)
        mx = (x0 + x1) / 2
        seg(ax, [(x0, py - 6), (x0, py - 12), (mx - tw / 2 - 10, py - 12)], color=INK2, lw=1.1)
        seg(ax, [(mx + tw / 2 + 10, py - 12), (x1, py - 12), (x1, py - 6)], color=INK2, lw=1.1)
        say(ax, mx, py - 12, [(lab, 13.5, 600, INK2)], ha='center')
    # Login의 SIGN UP → Sign Up 화면
    kit.arrow(ax, [(xs[1] + pw, py + 200), (xs[2], py + 200)], color=BLUE_E, head=8)
    return fig


# ── 휴대폰 세로 그림 ────────────────────────────────────────────────────────────────────
def screen_sm(ax, i, x, y, w, h):
    ss = 12.5
    handset(ax, x, y, w, h, r=10)
    cx = x + w / 2
    if i == 0:
        stack(ax, cx, y + h / 2 + 4, [('Hello', 14, 800, BLUE_E), ('Doctor', 14, 800, BLUE_E)], gap=6)
    elif i == 1:
        stack(ax, cx, y + h / 2 + 4, [('ID · PW', ss, 500, INK2), ('LOGIN', ss, 700, INK), ('SIGN UP', ss, 700, BLUE_E)], gap=8)
    elif i == 2:
        stack(ax, cx, y + h / 2 + 4, [(s, ss, 500, INK2) for s in ('username', 'password', 'email')], gap=8)
    elif i == 3:
        stack(ax, cx, y + h / 2 + 4, [(s, ss, 500, INK2) for s in ('Name · Age', 'Height', 'Weight', 'Email · DOB')], gap=5)
    elif i == 4:
        stack(ax, cx, y + h / 2 + 4, [(s, ss, 500, INK2) for s in ('Symptom', 'Start · End', 'Note')], gap=8)
    else:
        stack(ax, cx, y + h / 2 + 4, [('Searching…', ss, 500, INK2), ('OK', ss, 700, BLUE_E), ('Download', ss, 700, BLUE_E)], gap=8)


def phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, R = 10, 350
    IX, IW = L + 14, R - L - 28
    hd = 36
    rh, rg = 30, 6

    def m(s, size=ms, w=700, c=INK):
        return (s, size, w, c)

    def s_(s, size=ss, w=500, c=INK2):
        return (s, size, w, c)

    a0 = 4
    a1 = a0 + hd + 3 * rh + 2 * rg + 10 + 50 + 8
    b0 = a1 + 22
    ph, cap = 90, 22
    lab_dy, top_dy = (8, 14), (18, 26)            # 묶음 이름 · 화면 위(줄마다)
    m3h = hd + sum(t + ph + 6 + cap for t in top_dy) + 10 + 6
    b1 = b0 + hd + 50 + 12 + m3h + 10
    H = b1 + 4
    assert 520 <= H <= 680, H
    fig, ax = kit.canvas(W, H)

    # 1. 치앙마이대학교
    frame(ax, L, a0, R - L, a1 - a0, '치앙마이대학교', SA, size=ts, sub='2023', sub_size=ss)
    edge, bg, fill = TINT[SA]
    for i, (k, v) in enumerate([('소프트웨어 교육', '해외 대학 교류 프로그램'), ('세미나 발표', '스마트 헬스케어 분야'),
                                ('국제 교류', '기술 경험 공유')]):
        y = a0 + hd + i * (rh + rg)
        kit.rbox(ax, IX, y, IW, rh, r=7, fc=WHITE, ec=edge, lw=1.2, z=3)
        say(ax, IX + 10, y + rh / 2, [m(k)])
        say(ax, IX + IW - 10, y + rh / 2, [s_(v)], ha='right')
    y = a0 + hd + 3 * rh + 2 * rg + 10
    kit.rbox(ax, IX, y, IW, 50, r=7, fc=fill, ec=edge, lw=1.3, z=3)
    say(ax, IX + 10, y + 25, [m('얻은 경험')])
    stack(ax, IX + IW - 10, y + 25, [s_('배경 · 이해 수준에 맞춘 설명'), s_('국제 환경에서 전공 지식 공유')], gap=7, ha='right')

    kit.arrow(ax, [(W / 2, a1), (W / 2, b0)], head=7)

    # 2. 현장 기록
    frame(ax, L, b0, R - L, b1 - b0, '현장 기록', HO, size=ts)
    y = b0 + hd
    kit.rbox(ax, IX, y, IW, 50, r=7, fc=TINT[HO][2], ec=TINT[HO][0], lw=1.3, z=3)
    board(ax, IX + 12, y + 11, s=.62)
    stack(ax, IX + 56, y + 25, [m('포스트잇 보드 워크숍'), s_('현지 참여자와 함께 작업')], gap=7, ha='left')

    # 3. 앱 콘셉트
    y += 50 + 12
    frame(ax, IX, y, IW, m3h, '헬스케어 앱 콘셉트', BL, size=15, sub='6개 화면', sub_size=ss)
    jx, jw = IX + 12, IW - 24
    gaps = [(6, 20), (6, 6)]
    yy = y + hd
    for row, (lab, (g1, g2)) in enumerate(zip(['시작 · 계정', '주요 화면'], gaps)):
        pw = (jw - g1 - g2) / 3
        xs = [jx, jx + pw + g1, jx + 2 * pw + g1 + g2]
        say(ax, jx, yy + lab_dy[row], [(lab, ss, 600, INK2)])
        top = yy + top_dy[row]
        for k in range(3):
            i = row * 3 + k
            screen_sm(ax, i, xs[k], top, pw, ph)
            say(ax, xs[k] + pw / 2, top + ph + 6 + cap / 2, [m(SCREENS[i][0])], ha='center')
        if row == 0:
            ay = top + ph / 2 + 4 + 12.5 * (ASC + DSC) + 8      # 'SIGN UP' 줄 높이
            kit.arrow(ax, [(xs[1] + pw, ay), (xs[2], ay)], color=BLUE_E, head=6)
        yy = top + ph + 6 + cap
    return fig


def build():
    kit.save(wide(), 'chiangmai-seminar-arch.svg')
    kit.save(phone(), 'chiangmai-seminar-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
