"""레트로 미니 게임 패키지(retrofit-game) — 플랫폼 구조도.

  retrofit-game-arch.svg / -arch-sm.svg
      메인 플랫폼(MainForm · Windows Forms): 로그인 폼(Form3) → 회원가입 창(Form2) · 로그인 성공 → 메인 폼(Form1,
        게임 버튼 8개 — 랜덤 게임 포함 · 최근/최고 점수 보기 · 초기화) → ShowDialog로 게임 실행 → 종료 시 Score 반환
      게임 Form 7개(독립 모듈): 숫자야구 · 뱀 · 지뢰찾기 · 테트리스(권용현 담당) · 점프 · 자동차 · 기억력,
        공통 — 종료 시 Score · GameName 속성에 담고 폼 닫기
      UserInfo.dll(라이브러리): UserLogin(Login · 아이디/비밀번호 찾기) · UserRegistration(빈 항목 · 중복 아이디 ·
        비밀번호 확인) · UserScore(SetScore · GetLatestScore · GetHighestScore · InitializeUserScore)
      텍스트 파일: userInfo.txt(회원 정보) · userScore.txt(한 줄 = 아이디 + 게임별 최고 · 최근, 게임 g의 최고 2g−1 · 최근 2g,
        새 점수는 최근 칸 · 더 높으면 최고 칸도 갱신)
      협업: feature/* → PR 리뷰 → develop → 테스트 후 → main, bugfix/score-calculation · hotfix/login-issue

사실의 근거: Notion '확장이 가능한 레트로핏 게임플렛폼 시스템(윈도우 프로그래밍)'(개발환경 · 주요 기능 · 파일 구조 · 파트 담당 ·
브랜치 구조 · PR 흐름)과 하위 페이지(로그인 · 회원가입 · 메인 폼 · 라이브러리(UserScore) · 숫자야구 · 뱀 · 지뢰찾기 코드),
projects.json(team). 기획 단계의 로딩 폼(from_loading)은 최종 파일 구조 · 메인 폼 코드에 없어 그리지 않는다.
글자: 넓은 그림 본문 15 px · 보조 13.5 px 이상, 휴대폰 그림 본문 14 px · 보조 12.5 px 이상.
"""
from matplotlib.patches import Circle
from matplotlib.lines import Line2D
import kit
from kit import INK, INK2, MUTE, TINT

WHITE = '#FFFDF9'
BL, SA, PL, ST, HO = 'blue', 'sage', 'plum', 'stone', 'honey'
ASC, DSC = .78, .08          # 한글 잉크 위 · 아래(글자 크기 비율)
MINE = ['숫자야구', '뱀', '지뢰찾기', '테트리스']
TEAM = ['점프', '자동차', '기억력']


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def _runs(r):
    return r if isinstance(r, list) else [r]


def say(ax, x, cy, runs, ha='left', z=6):
    """한 줄 — 글 잉크의 위아래 가운데가 cy. 폭을 돌려준다"""
    runs = _runs(runs)
    sz = max(r[1] for r in runs)
    return kit.say(ax, x, cy + (ASC - DSC) / 2 * sz, runs, ha=ha, z=z)


def _ink(runs):
    """runs 전체의 실제 잉크 위(asc) · 아래(desc)"""
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    asc = desc = 0
    for t, sz, wt, _ in runs:
        e = TextPath((0, 0), t, size=sz, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[wt])).get_extents()
        asc, desc = max(asc, e.y1, sz * ASC), max(desc, -e.y0, sz * DSC)
    return asc, desc


def say_row(ax, cy, items, z=6):
    """한 줄에 놓인 여러 글 — [(x, runs, ha)]. 모두의 잉크를 합친 위아래 가운데가 cy(같은 아랫줄)"""
    asc, desc = _ink([r for _, runs, _ in items for r in _runs(runs)])
    b = cy + (asc - desc) / 2
    for x, runs, ha in items:
        kit.say(ax, x, b, _runs(runs), ha=ha, z=z)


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


def chip(ax, x, y, w, h, s, tint, mine, size=15):
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=7, fc=fill if mine else WHITE, ec=edge, lw=2.0 if mine else 1.1, z=3)
    say(ax, x + w / 2, y + h / 2, [(s, size, 700 if mine else 600, INK)], ha='center')


def tagb(ax, x, cy, s, size=13.5, fc=INK, color=WHITE, weight=600):
    """꼬리표(왼쪽 x 기준). 폭을 돌려준다"""
    tw = kit.width(s, size, weight)
    h = size + 17
    kit.rbox(ax, x, cy - h / 2, tw + 22, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    say(ax, x + 11, cy, [(s, size, weight, color)], z=8)
    return tw + 22


def M(s, size=15, w=700, c=INK):
    return (s, size, w, c)


def S(s, size=13.5, w=500, c=INK2):
    return (s, size, w, c)


def A(s, size=13.5, w=600, c=INK2):
    """화살표 이름"""
    return (s, size, w, c)


def score_row(ax, x, y, cw, ch, size, idx=True, idx_dy=None):
    """userScore.txt 한 줄 — 아이디 | 최고 | 최근 | … , 위에 '게임 g', 아래 칸 번호. 오른쪽 끝 x를 돌려준다"""
    edge, bg, fill = TINT[ST]
    cells = [('아이디', cw[0], WHITE), ('최고', cw[1], fill), ('최근', cw[2], fill)]
    cx = x
    mids = []
    for s, w, fc in cells:
        kit.rbox(ax, cx, y, w, ch, r=3, fc=fc, ec=edge, lw=1.0, z=3)
        say(ax, cx + w / 2, y + ch / 2, [(s, size, 600, INK)], ha='center')
        mids.append(cx + w / 2)
        cx += w
    say(ax, cx + 6, y + ch / 2, [('…', size, 700, MUTE)])
    # 게임 g 묶음
    gx0, gx1 = x + cw[0] + 3, cx - 3
    seg(ax, [(gx0, y - 4), (gx0, y - 9), (gx1, y - 9), (gx1, y - 4)], color=INK2, lw=1.1)
    say(ax, (gx0 + gx1) / 2, y - 9 - size * .9, [('게임 g', size, 600, INK2)], ha='center')
    if idx:
        for m_, s in zip(mids, ['0', '2g−1', '2g']):
            say(ax, m_, y + ch + (idx_dy or size * .95), [(s, size, 600, MUTE)], ha='center')
    return cx


# ── 넓은 그림 ──────────────────────────────────────────────────────────────────────────
def wide():
    W, H = 1100, 580
    fig, ax = kit.canvas(W, H)
    T = 16
    M1 = (16, 476)                 # 메인 플랫폼 x0, x1
    M3 = (530, 766)                # UserInfo.dll
    M4 = (862, 1084)               # 텍스트 파일
    B34 = 364                      # 라이브러리 · 파일 아래
    G0 = 394                       # 협업 위

    # 행(같은 높이로 맞춘 상자들)
    r_login = (62, 54)
    r_reg = (146, 64)
    r_main = (244, 90)

    # ── 메인 플랫폼
    frame(ax, M1[0], T, M1[1] - M1[0], 564 - T, '메인 플랫폼', BL, sub='MainForm · Windows Forms')
    fx, fw = 56, 230
    lane = 36
    box(ax, fx, r_login[0], fw, r_login[1], [M('로그인 폼'), S('Form3 · 아이디 · 비밀번호 찾기')], BL)
    box(ax, fx, r_reg[0], fw, r_reg[1], [M('회원가입 폼'), S('Form2')], BL, solid=False)
    box(ax, fx, r_main[0], fw, r_main[1], [M('메인 폼'), S('Form1 · 게임 버튼 8개'), S('랜덤 게임 · 최근 / 최고 점수')], BL)
    # 로그인 폼 → 회원가입 창
    ax_ = 110
    kit.arrow(ax, [(ax_, r_login[0] + r_login[1]), (ax_, r_reg[0])], head=7)
    say(ax, ax_ + 10, (r_login[0] + r_login[1] + r_reg[0]) / 2, [A('회원가입 창 열기')])
    # 로그인 성공 → 메인 폼(왼쪽 길)
    ly, my = r_login[0] + r_login[1] / 2, r_main[0] + 30
    kit.arrow(ax, [(fx, ly), (lane, ly), (lane, my), (fx, my)], head=7)
    say(ax, lane + 10, (r_reg[0] + r_reg[1] + r_main[0]) / 2, [A('로그인 성공')])

    # 게임 Form 7개(메인 플랫폼 안)
    gx0, gx1, gy0, gy1 = 34, 458, 370, 548
    frame(ax, gx0, gy0, gx1 - gx0, gy1 - gy0, '게임 Form 7개', SA, sub='독립 모듈')
    tagb(ax, gx1 - 18 - kit.width('권용현 담당', 13.5, 600) - 22, gy0 + 25, '권용현 담당', fc=TINT[SA][0])
    ix, iw = gx0 + 18, gx1 - gx0 - 36
    cw = (iw - 3 * 8) / 4
    for i, s in enumerate(MINE):
        chip(ax, ix + i * (cw + 8), 416, cw, 36, s, SA, True)
    for i, s in enumerate(TEAM):
        chip(ax, ix + i * (cw + 8), 460, cw, 36, s, SA, False)
    say(ax, ix + 3 * (cw + 8) + cw / 2, 478, [S('팀원 담당', 13.5, 500, MUTE)], ha='center')
    kit.rbox(ax, ix, 506, iw, 30, r=7, fc=WHITE, ec=TINT[SA][0], lw=1.0, z=3)
    say(ax, ix + iw / 2, 521, [S('공통 — '), ('Score · GameName', 13.5, 700, INK), S(' 속성 · 종료 시 점수를 담고 폼 닫기')], ha='center')
    # 메인 폼 ↔ 게임
    mb = r_main[0] + r_main[1]
    kit.arrow(ax, [(110, mb), (110, gy0)], head=7)
    say(ax, 120, (mb + gy0) / 2, [A('ShowDialog로 실행')])
    kit.arrow(ax, [(262, gy0), (262, mb)], head=7)
    say(ax, 272, (mb + gy0) / 2, [A('종료 시 Score 반환')])

    # ── UserInfo.dll
    frame(ax, M3[0], T, M3[1] - M3[0], B34 - T, 'UserInfo.dll', PL, sub='라이브러리')
    lx, lw_ = M3[0] + 18, M3[1] - M3[0] - 36
    box(ax, lx, r_login[0], lw_, r_login[1], [M('UserLogin'), S('Login · 아이디 / 비밀번호 찾기')], PL)
    box(ax, lx, r_reg[0], lw_, r_reg[1], [M('UserRegistration'), S('빈 항목 · 중복 아이디'), S('비밀번호 확인 검사')], PL, gap=5)
    box(ax, lx, r_main[0], lw_, r_main[1], [M('UserScore'), S('SetScore · GetLatestScore'), S('GetHighestScore'),
                                             S('InitializeUserScore')], PL, gap=5)
    # 폼 → 라이브러리
    for (y0, h0), lab in ((r_login, [A('아이디 · 비밀번호 확인')]), (r_reg, [A('회원 등록')])):
        cy = y0 + h0 / 2
        kit.arrow(ax, [(fx + fw, cy), (lx, cy)])
        say(ax, M1[1] - 12, cy - 13, lab, ha='right')
    cy = r_main[0] + r_main[1] / 2
    kit.arrow(ax, [(fx + fw, cy), (lx, cy)])
    say(ax, M1[1] - 12, cy - 13, [A('SetScore')], ha='right')
    say(ax, M1[1] - 12, cy + 14, [S('(아이디, 게임, 점수)', 13.5, 500, INK2)], ha='right')

    # ── 텍스트 파일
    frame(ax, M4[0], T, M4[1] - M4[0], B34 - T, '텍스트 파일', ST, sub='재실행 후에도 유지')
    tx, tw = M4[0] + 18, M4[1] - M4[0] - 36
    ia = (r_login[0], 172)          # userInfo.txt 위 · 아래
    sa = (184, B34 - 16)            # userScore.txt
    box(ax, tx, ia[0], tw, ia[1] - ia[0], [M('userInfo.txt'), S('회원 정보')], ST, solid=False)
    edge, bg, fill = TINT[ST]
    kit.rbox(ax, tx, sa[0], tw, sa[1] - sa[0], r=8, fc=WHITE, ec=edge, lw=1.3, z=3)
    say(ax, tx + tw / 2, sa[0] + 20, [M('userScore.txt')], ha='center')
    score_row(ax, tx + 10, 248, (58, 44, 44), 30, 13.5)
    stack(ax, tx + tw / 2, 323, [S('새 점수는 최근 칸에 저장'), S('더 높으면 최고 칸도 갱신')], gap=7)
    # 라이브러리 → 파일
    rx = lx + lw_
    y1 = r_login[0] + r_login[1] / 2
    kit.arrow(ax, [(rx, y1), (tx, y1)])
    say(ax, (M3[1] + M4[0]) / 2, y1 - 13, [A('조회')], ha='center')
    y2 = ia[1] - 12
    kit.arrow(ax, [(rx, y2), (tx, y2)])
    say(ax, (M3[1] + M4[0]) / 2, y2 - 13, [A('회원 줄 추가')], ha='center')
    y3 = sa[0] + 12
    kit.arrow(ax, [(rx, y3), (tx, y3)])
    say(ax, (M3[1] + M4[0]) / 2, y3 + 14, [A('0점 초깃값')], ha='center')
    y4 = r_main[0] + r_main[1] / 2
    kit.arrow(ax, [(rx, y4), (tx, y4)])
    say(ax, (M3[1] + M4[0]) / 2, y4 - 13, [A('기록')], ha='center')

    # ── 협업
    frame(ax, M3[0], G0, M4[1] - M3[0], 564 - G0, '협업', HO, sub='GitHub 브랜치 · 5인')
    cx0, cw_ = M3[0] + 18, M4[1] - M3[0] - 36
    bw = 120
    gap = (cw_ - 3 * bw) / 2
    by, bh = G0 + 50, 60
    br = [([M('feature/*'), S('게임별 기능 개발')], False), ([M('develop'), S('팀원 작업 병합')], True),
          ([M('main'), S('최종 릴리즈')], True)]
    for i, (rr, solid) in enumerate(br):
        x = cx0 + i * (bw + gap)
        box(ax, x, by, bw, bh, rr, HO, solid=solid)
        if i:
            kit.arrow(ax, [(x - gap, by + bh / 2 + 8), (x, by + bh / 2 + 8)])
            say(ax, x - gap / 2, by + bh / 2 - 8, [A(['PR 리뷰 후', '테스트 후'][i - 1])], ha='center')
    say(ax, cx0 + cw_ / 2, by + bh + 26, [S('수정 브랜치 — ', 13.5, 500, MUTE), S('bugfix/score-calculation · hotfix/login-issue')],
        ha='center')
    return fig


# ── 휴대폰 세로 그림 ────────────────────────────────────────────────────────────────────
def phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, R = 10, 350
    IX, IW = L + 14, R - L - 28
    hd = 36                                       # 모듈 이름 칸
    rh, rg = 30, 6

    def m(s, size=ms, w=700, c=INK):
        return (s, size, w, c)

    def s_(s, size=ss, w=500, c=INK2):
        return (s, size, w, c)

    def a_(s, size=ss, w=600, c=INK2):
        return (s, size, w, c)

    def rows(y0, items, tint, kw):
        edge, bg, fill = TINT[tint]
        for i, (k, v, solid) in enumerate(items):
            y = y0 + i * (rh + rg)
            kit.rbox(ax, IX, y, IW, rh, r=7, fc=fill if solid else WHITE, ec=edge, lw=1.2, z=3)
            say_row(ax, y + rh / 2, [(IX + 10, [m(k)], 'left'), (IX + kw, _runs(v), 'left')])

    # 높이 배치
    a0 = 4                                         # 게임 Form 7개
    a1 = a0 + hd + 8 + 2 * rh + rg + 8
    b0 = a1 + 28                                   # 메인 플랫폼
    b1 = b0 + hd + 3 * rh + 2 * rg + 8
    c0 = b1 + 22                                   # UserInfo.dll
    c1 = c0 + hd + 3 * rh + 2 * rg + 8
    d0 = c1 + 22                                   # 텍스트 파일
    d1 = d0 + hd + rh + rg + 88 + 8
    H = d1 + 26
    assert 520 <= H <= 680, H
    fig, ax = kit.canvas(W, H)

    # 1. 게임 Form 7개
    frame(ax, L, a0, R - L, a1 - a0, '게임 Form 7개', SA, size=ts, sub='독립 모듈', sub_size=ss)
    tagb(ax, R - 14 - kit.width('권용현 담당', ss, 600) - 22, a0 + 24, '권용현 담당', size=ss, fc=TINT[SA][0])
    cw = (IW - 3 * 6) / 4
    y = a0 + hd + 8
    for i, s in enumerate(MINE):
        chip(ax, IX + i * (cw + 6), y, cw, rh, s, SA, True, size=ms)
    for i, s in enumerate(TEAM):
        chip(ax, IX + i * (cw + 6), y + rh + rg, cw, rh, s, SA, False, size=ms)
    say(ax, IX + 3 * (cw + 6) + cw / 2, y + rh + rg + rh / 2, [s_('팀원 담당', c=MUTE)], ha='center')

    # 게임 ↔ 메인 폼
    kit.arrow(ax, [(40, b0), (40, a1)], head=7)
    say(ax, 50, (a1 + b0) / 2, [a_('ShowDialog로 실행')])
    kit.arrow(ax, [(206, a1), (206, b0)], head=7)
    say(ax, 216, (a1 + b0) / 2, [a_('종료 시 Score 반환')])

    # 2. 메인 플랫폼
    frame(ax, L, b0, R - L, b1 - b0, '메인 플랫폼', BL, size=ts, sub='MainForm', sub_size=ss)
    rows(b0 + hd, [('메인 폼', [s_('Form1 · 버튼 8개 · 최근 / 최고 점수')], True),
                   ('로그인 폼', [s_('Form3 · 성공하면 메인 폼')], True),
                   ('회원가입 폼', [s_('Form2 · 로그인 폼에서 열기')], False)], BL, 104)

    # 메인 플랫폼 → 라이브러리
    kit.arrow(ax, [(W / 2, b1), (W / 2, c0)], head=7)
    say(ax, W / 2 + 10, (b1 + c0) / 2, [a_('SetScore · 로그인 · 회원 등록')])

    # 3. UserInfo.dll
    frame(ax, L, c0, R - L, c1 - c0, 'UserInfo.dll', PL, size=ts, sub='라이브러리', sub_size=ss)
    rows(c0 + hd, [('UserScore', [s_('최근 저장 · 최고 갱신')], True),
                   ('UserLogin', [s_('Login · 아이디 · 비밀번호 찾기')], True),
                   ('UserRegistration', [s_('중복 아이디 · 비밀번호 확인')], False)], PL, 134)

    # 라이브러리 → 파일
    kit.arrow(ax, [(W / 2, c1), (W / 2, d0)], head=7)
    say(ax, W / 2 + 10, (c1 + d0) / 2, [a_('읽기 · 쓰기')])

    # 4. 텍스트 파일
    frame(ax, L, d0, R - L, d1 - d0, '텍스트 파일', ST, size=ts, sub='재실행 후에도 유지', sub_size=ss)
    rows(d0 + hd, [('userInfo.txt', [s_('회원 정보')], False)], ST, 118)
    y = d0 + hd + rh + rg
    edge, bg, fill = TINT[ST]
    kit.rbox(ax, IX, y, IW, 88, r=7, fc=WHITE, ec=edge, lw=1.2, z=3)
    say(ax, IX + 10, y + 22, [m('userScore.txt')])
    say(ax, IX + 10, y + 46, [s_('새 점수 → 최근')])
    say(ax, IX + 10, y + 66, [s_('높으면 최고 갱신')])
    score_row(ax, IX + 150, y + 34, (52, 40, 40), 28, ss, idx_dy=10)

    # 협업 한 줄
    say(ax, W / 2, d1 + 14, [('협업 ', ss, 700, INK), s_('feature/* → PR 리뷰 → develop → main')], ha='center')
    return fig


def build():
    kit.save(wide(), 'retrofit-game-arch.svg')
    kit.save(phone(), 'retrofit-game-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
