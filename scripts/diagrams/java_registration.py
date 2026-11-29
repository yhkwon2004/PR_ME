"""객체지향 수강신청 프로그램(java-registration) — 클래스 구조도.

  java-registration-arch.svg / -arch-sm.svg  화면(view · Swing)의 «create» 화면 흐름(LoginFrame → SignupFrame · TeacherMainFrame
                                             → TeacherEnrollmentFrame · StudentMainFrame → StudentInfoFrame · StudentGradesFrame ·
                                             EnrollmentFrame), 소켓 서버 · 스레드(EnrollmentServer «create» ClientHandler,
                                             EnrollmentRequest — lock), 서비스(LoginService · StudentService.getAverageGrade ·
                                             EnrollmentService의 세 조건 — 중복 신청 · 시간표 겹침 · 평균 4.0 기준 21/18학점),
                                             util(ScheduleUtils «create» TimeSlot · DatabaseUtil), model(Student · Teacher),
                                             SQLite university DB의 네 테이블.

사실의 근거: Notion '객체지향프로그래밍 (JAVA) 수강신청 알고리즘'(주요 기능 · 핵심 로직 · DB · 적용 기술),
public/media/projects/java-registration/02.webp(패키지 구조) · 09.webp(클래스 다이어그램 — 메서드 · «create» 관계) ·
03.webp(SQLite 테이블 · LoginService) · 01/07.webp(courses의 schedule · credit, enrollments의 status).
세 조건의 검사 순서 · 소켓 메시지 형식 · ClientHandler와 EnrollmentRequest의 호출 관계는 기록이 없어 화살표로 잇지 않는다 —
조건은 순서 없는 목록, 서버 → 서비스는 모듈 사이 흐름으로만 그린다.
"""
from matplotlib.patches import Circle, Polygon, Ellipse
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import math
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
BL, HO, SA, PL, ST = 'blue', 'honey', 'sage', 'plum', 'stone'
# 화면 생성 나무 — (이름, 깊이, 부모 번호)
TREE = [('LoginFrame', 0, None), ('SignupFrame', 1, 0), ('TeacherMainFrame', 1, 0), ('TeacherEnrollmentFrame', 2, 2),
        ('StudentMainFrame', 1, 0), ('StudentInfoFrame', 2, 4), ('StudentGradesFrame', 2, 4), ('EnrollmentFrame', 2, 4)]
GATES = [('중복 신청 아님', 'isCourseEnrolled'), ('시간표 겹침 없음', 'isScheduleConflict'), ('학점 상한 이내', '평균 4.0 이상 21 · 미만 18')]
TABLES = [('students', ''), ('teachers', ''), ('courses', 'schedule · credit'), ('enrollments', 'status')]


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


def head(ax, p0, p1, color=INK2, size=9, z=4.1):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    bx, by = p1[0] - ux * size, p1[1] - uy * size
    ax.add_patch(Polygon([p1, (bx - uy * size * .45, by + ux * size * .45), (bx + uy * size * .45, by - ux * size * .45)],
                         closed=True, fc=color, ec='none', zorder=z))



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




def check(ax, cx, cy, r=11, fc=None):
    """조건 통과 표시 — 원 안 체크"""
    fc = fc or TINT[PL][0]
    ax.add_patch(Circle((cx, cy), r, fc=fc, ec='none', zorder=6))
    ax.add_line(Line2D([cx - r * .45, cx - r * .1, cx + r * .5], [cy + r * .02, cy + r * .38, cy - r * .36],
                       color=WHITE, lw=1.8 * kit.PT, zorder=7, solid_capstyle='round', solid_joinstyle='round'))


def tree(ax, x0, cy0, step, indent, h, size, pad=12, head_=6):
    """«create» 화면 나무 — 부모 왼쪽 아래에서 내려오는 줄기, 자식 왼쪽 끝에 화살촉. 상자 좌표 목록을 돌려준다"""
    boxes = []
    edge, bg, fill = TINT[BL]
    for i, (name, d, p) in enumerate(TREE):
        x = x0 + d * indent
        cy = cy0 + i * step
        w = kit.width(name, size, 600) + 2 * pad
        kit.rbox(ax, x, cy - h / 2, w, h, r=7, fc=fill if d < 2 else WHITE, ec=edge, lw=1.2, z=3)
        say(ax, x + w / 2, cy, [(name, size, 600, INK)], ha='center')
        boxes.append((x, cy - h / 2, w, h))
    for i, (name, d, p) in enumerate(TREE):
        if p is None:
            continue
        px, py, pw, ph = boxes[p]
        sx = px + 11
        cx, cy = boxes[i][0], boxes[i][1] + h / 2
        seg(ax, [(sx, py + ph), (sx, cy), (cx - head_, cy)], color=INK2, lw=1.1, z=2.5)
        head(ax, (sx, cy), (cx, cy), color=INK2, size=head_, z=2.6)
    return boxes


def table(ax, x, y, w, h, name, cols, ms, ss):
    edge, bg, fill = TINT[ST]
    kit.rbox(ax, x, y, w, h, r=6, fc=WHITE, ec=edge, lw=1.1, z=3)
    ax.add_patch(Polygon([(x + 12, y + h / 2 - 5), (x + 22, y + h / 2 - 5), (x + 22, y + h / 2 + 5), (x + 12, y + h / 2 + 5)],
                         closed=True, fc=fill, ec=edge, lw=.9 * kit.PT, zorder=4))
    say(ax, x + 32, y + h / 2, [(name, ms, 700, INK)])
    if cols:
        say(ax, x + w - 12, y + h / 2, [(cols, ss, 500, MUTE)], ha='right')


# ── 넓은 그림 ──────────────────────────────────────────────────────────────────────────
def wide():
    W, H = 1100, 560
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    t1, b1 = 16, 304
    t2, b2 = 334, 544
    Ax, Aw = 16, 288
    Bx, Bw = 344, 436
    Cx, Cw = 820, 264

    # 화면 — view · Swing
    vb = 458
    frame(ax, Ax, t1, Aw, vb - t1, '화면', BL, sub='view · Swing')
    login_cy, enroll_cy = 85, 404
    boxes = tree(ax, Ax + 18, login_cy, (enroll_cy - login_cy) / 7, 22, 32, ms)
    lgx, lgy = Ax + 18, 438
    seg(ax, [(lgx, lgy), (lgx + 22, lgy)], color=INK2, lw=1.1)
    head(ax, (lgx, lgy), (lgx + 28, lgy), color=INK2, size=6)
    say(ax, lgx + 38, lgy, [('«create»', ss, 600, INK2), ('  화면이 다음 화면을 만듦', ss, 500, MUTE)])

    # model
    my0 = vb + 22
    frame(ax, Ax, my0, Aw, b2 - my0, 'model', ST)
    mx = Ax + 18 + kit.width('model', 17, 700) + 18
    mw_ = (Ax + Aw - 18 - mx - 10) / 2
    box(ax, mx, my0 + 13, mw_, 36, 'Student', None, ST, solid=False)
    box(ax, mx + mw_ + 10, my0 + 13, mw_, 36, 'Teacher', None, ST, solid=False)

    # 서비스 — service
    frame(ax, Bx, t1, Bw, b1 - t1, '서비스', PL, sub='service')
    lx, lw_ = Bx + 18, 170
    box(ax, lx, login_cy - 25, lw_, 50, 'LoginService', 'PreparedStatement 조회', PL, mw=700)
    kit.rbox(ax, lx, 120, lw_, 72, r=8, fc=WHITE, ec=TINT[PL][0], lw=1.1, z=3)
    for i, s_ in enumerate(['SignupService', 'TeacherService', 'UpdateService']):
        say(ax, lx + lw_ / 2, 136 + i * 20, [(s_, ss, 500, INK2)], ha='center')
    px, pw = lx + lw_ + 20, Bx + Bw - 18 - (lx + lw_ + 20)
    py0, py1 = 60, 288
    gy = [96 + i * 54 for i in range(3)]
    box(ax, lx, gy[2], lw_, 48, 'StudentService', 'getAverageGrade', PL, mw=700)
    edge, bg, fill = TINT[PL]
    kit.rbox(ax, px, py0, pw, py1 - py0, r=10, fc=fill, ec=edge, lw=1.3, z=2.5)
    say(ax, px + 16, py0 + 18, [('EnrollmentService', ms, 700, INK)])
    for i, (k, v) in enumerate(GATES):
        y = gy[i]
        kit.rbox(ax, px + 10, y, pw - 20, 48, r=7, fc=WHITE, ec=edge, lw=1.0, z=3)
        check(ax, px + 30, y + 24, r=10)
        say(ax, px + 48, y + 15, [(k, ms, 600, INK)])
        say(ax, px + 48, y + 34, [(v, ss, 500, INK2)])
    pass_cy = py1 - 16
    say(ax, px + pw / 2, pass_cy, [('모두 통과 → ', ss, 500, INK2), ('in_progress', ss, 700, INK), (' 기록', ss, 500, INK2)], ha='center')
    # 평균 성적 → 학점 상한
    kit.arrow(ax, [(lx + lw_, gy[2] + 24), (px + 10, gy[2] + 24)], head=7)

    # util
    frame(ax, Cx, t1, Cw, b1 - t1, 'util', SA)
    ux, uw = Cx + 18, Cw - 36
    box(ax, ux, 60, uw, 50, 'ScheduleUtils', 'parseSchedule · isTimeConflict', SA, solid=False, mw=700)
    tsy = gy[1]
    box(ax, ux, tsy, uw, 48, 'TimeSlot', 'day · startTime · endTime', SA, mw=700, gap=5)
    kit.arrow(ax, [(ux + 40, 110), (ux + 40, tsy)], head=7)
    say(ax, ux + 52, (110 + tsy) / 2, [('«create»', ss, 600, INK2)])
    dby = pass_cy - 24
    box(ax, ux, dby, uw, 48, 'DatabaseUtil', 'connect()', SA, mw=700, gap=5)
    # 시간표 조건 → TimeSlot 비교, 통과 → DB 기록
    kit.arrow(ax, [(px + pw, gy[1] + 24), (ux, gy[1] + 24)])
    kit.arrow(ax, [(px + pw, pass_cy), (ux, pass_cy)])

    # SQLite
    frame(ax, Cx, t2, Cw, b2 - t2, 'SQLite', ST, sub='university DB')
    dcx = ux + uw / 2 + 50
    kit.arrow(ax, [(dcx, dby + 48), (dcx, t2)])
    say(ax, dcx + 10, (b1 + t2) / 2, [('SQL', ss, 600, INK2)])
    th, tg = 34, 6
    for i, (k, v) in enumerate(TABLES):
        table(ax, ux, t2 + 46 + i * (th + tg), uw, th, k, v, ms, ss)

    # 소켓 서버 · 스레드
    frame(ax, Bx, t2, Bw, b2 - t2, '소켓 서버 · 스레드', HO)
    sx, sw = Bx + 18, 186
    sy = enroll_cy - 27
    box(ax, sx, sy, sw, 54, 'EnrollmentServer', 'Main이 화면과 함께 실행', HO, mw=700)
    cy_ = sy + 54 + 34
    box(ax, sx, cy_, sw, 54, 'ClientHandler', '소켓마다 생성', HO, solid=False, mw=700)
    kit.arrow(ax, [(sx + 40, sy + 54), (sx + 40, cy_)], head=7)
    say(ax, sx + 52, sy + 54 + 17, [('«create»', ss, 600, INK2)])
    rx, rw = sx + sw + 26, Bx + Bw - 18 - (sx + sw + 26)
    box(ax, rx, sy, rw, 54, 'EnrollmentRequest', 'lock 객체 · 스레드 실행', HO, mw=700)
    kit.rbox(ax, rx, cy_, rw, 54, r=8, fc=WHITE, ec=TINT[HO][0], lw=1.1, z=3)
    say(ax, rx + rw / 2, cy_ + 18, [('동시 접근 제어', ms, 600, INK)], ha='center')
    say(ax, rx + rw / 2, cy_ + 38, [('수강신청 대기 처리', ss, 500, INK2)], ha='center')
    # 서버 → 서비스(규칙 검사)
    ax_ = px + pw / 2
    kit.arrow(ax, [(ax_, t2), (ax_, b1)])
    say(ax, ax_ + 10, (b1 + t2) / 2, [('규칙 검사', ss, 600, INK2)])

    # 화면 → 서비스 · 서버
    lb = boxes[0]
    kit.arrow(ax, [(lb[0] + lb[2], login_cy), (lx, login_cy)])
    say(ax, (lb[0] + lb[2] + Ax + Aw) / 2, login_cy - 13, [('ID · 비밀번호', ss, 600, INK2)], ha='center')
    eb = boxes[7]
    kit.arrow(ax, [(eb[0] + eb[2], enroll_cy), (sx, enroll_cy)])
    say(ax, Ax + Aw - 10, enroll_cy - 13, [('소켓 요청', ss, 600, INK2)], ha='right')
    return fig


# ── 휴대폰 세로 그림 ────────────────────────────────────────────────────────────────────
def phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, R = 10, 350
    IX, IW = L + 14, R - L - 28
    G = 16
    a0 = 4
    a1 = a0 + 198
    b0 = a1 + G
    b1 = b0 + 42 + 30 + 8 + 30 + 10
    c0 = b1 + G
    rh, rg = 32, 6
    c1 = c0 + 42 + 3 * rh + 2 * rg + 8 + 18 + 8
    d0 = c1 + G
    th, tg = 30, 6
    d1 = d0 + 42 + 2 * th + tg + 10
    H = d1 + 4
    assert 520 <= H <= 680, H
    fig, ax = kit.canvas(W, H)
    edge, bg, fill = TINT[BL]

    def fbox(x, cy, name, solid=True):
        w = kit.width(name, ms, 600) + 16
        kit.rbox(ax, x, cy - 15, w, 30, r=7, fc=fill if solid else WHITE, ec=edge, lw=1.2, z=3)
        say(ax, x + w / 2, cy, [(name, ms, 600, INK)], ha='center')
        return (x, cy - 15, w, 30)

    def stem(pts, h=6):
        seg(ax, pts[:-1] + [(pts[-1][0] - (h if pts[-1][0] > pts[-2][0] else 0), pts[-1][1] - (h if pts[-1][1] > pts[-2][1] else 0))],
            color=INK2, lw=1.1, z=2.5)
        head(ax, pts[-2], pts[-1], color=INK2, size=h, z=2.6)

    # 화면 — «create» 나무(두 갈래)
    frame(ax, L, a0, R - L, a1 - a0, '화면', BL, size=ts, sub='view · Swing', sub_size=ss)
    lf = fbox(IX, a0 + 56, 'LoginFrame')
    stem([(lf[0] + lf[2], a0 + 56), (lf[0] + lf[2] + 24, a0 + 56)])
    say(ax, lf[0] + lf[2] + 30, a0 + 56, [('SignupFrame', ss, 600, INK)])
    sm = fbox(IX, a0 + 98, 'StudentMainFrame')
    tm = fbox(sm[0] + sm[2] + 8, a0 + 98, 'TeacherMainFrame')
    sx_ = lf[0] + 11
    stem([(sx_, lf[1] + 30), (sx_, sm[1])])
    stem([(sx_, a0 + 77), (tm[0] + 11, a0 + 77), (tm[0] + 11, tm[1])])
    lx_ = sm[0] + 11
    for i, nm in enumerate(['StudentInfoFrame', 'StudentGradesFrame']):
        cy = a0 + 128 + i * 20
        stem([(lx_, sm[1] + 30), (lx_, cy), (lx_ + 14, cy)])
        say(ax, lx_ + 19, cy, [(nm, ss, 600, INK)])
    ef = fbox(lx_ + 14, a0 + 172, 'EnrollmentFrame', solid=False)
    stem([(lx_, sm[1] + 30), (lx_, a0 + 172), (ef[0], a0 + 172)])
    tx_ = tm[0] + 9
    stem([(tx_, tm[1] + 30), (tx_, a0 + 128), (tx_ + 10, a0 + 128)])
    say(ax, tx_ + 14, a0 + 128, [('TeacherEnrollmentFrame', ss, 600, INK)])
    say(ax, R - 16, a0 + 172, [('선 = «create»', ss, 500, MUTE)], ha='right')

    # 소켓 서버 · 스레드
    frame(ax, L, b0, R - L, b1 - b0, '소켓 서버 · 스레드', HO, size=ts)
    hx, hw = IX, kit.width('EnrollmentServer', ms, 700) + 18
    box(ax, hx, b0 + 42, hw, 30, 'EnrollmentServer', None, HO, ms=ms, mw=700)
    cw_ = kit.width('ClientHandler', ms, 700) + 18
    box(ax, IX + IW - cw_, b0 + 42, cw_, 30, 'ClientHandler', None, HO, solid=False, ms=ms, mw=700)
    kit.arrow(ax, [(hx + hw, b0 + 57), (IX + IW - cw_, b0 + 57)], head=6)
    say(ax, (hx + hw + IX + IW - cw_) / 2, b0 + 46 - 0, [('«create»', ss, 600, INK2)], ha='center')
    kit.rbox(ax, IX, b0 + 80, IW, 30, r=8, fc=TINT[HO][2], ec=TINT[HO][0], lw=1.3, z=3)
    say(ax, IX + IW / 2, b0 + 95, [('EnrollmentRequest', ms, 700, INK), ('  lock · 동시 접근 제어', ss, 500, INK2)], ha='center')
    ax_ = L + 18 + kit.width('소켓 서버 · 스레드', ts, 700) + 14
    kit.arrow(ax, [(ax_, ef[1] + 30), (ax_, b0 + 42)], head=7)
    say(ax, ax_ + 10, (a1 + b0) / 2, [('소켓 요청', ss, 600, INK2)])

    # EnrollmentService — 세 조건
    frame(ax, L, c0, R - L, c1 - c0, 'EnrollmentService', PL, size=ts, sub='세 조건', sub_size=ss)
    kit.arrow(ax, [(300, b1), (300, c0)], head=7)
    say(ax, 290, (b1 + c0) / 2, [('규칙 검사', ss, 600, INK2)], ha='right')
    pe = TINT[PL][0]
    rows = [('중복 신청 아님', 'isCourseEnrolled'), ('시간표 겹침 없음', 'TimeSlot 비교'), ('학점 상한 이내', '평균 4.0 이상 21 · 미만 18')]
    for i, (k, v) in enumerate(rows):
        y = c0 + 42 + i * (rh + rg)
        kit.rbox(ax, IX, y, IW, rh, r=7, fc=WHITE, ec=pe, lw=1.1, z=3)
        check(ax, IX + 16, y + rh / 2, r=9)
        w = say(ax, IX + 32, y + rh / 2, [(k, ms, 600, INK)])
        say(ax, IX + IW - 10, y + rh / 2, [(v, ss, 500, INK2)], ha='right')
    py = c0 + 42 + 3 * rh + 2 * rg + 8 + 9
    say(ax, IX, py, [('모두 통과 → ', ss, 500, INK2), ('enrollments', ss, 700, INK), ('에 ', ss, 500, INK2), ('in_progress', ss, 700, INK), (' 기록', ss, 500, INK2)])

    # SQLite
    frame(ax, L, d0, R - L, d1 - d0, 'SQLite', ST, size=ts, sub='university · DatabaseUtil', sub_size=ss)
    kit.arrow(ax, [(300, c1), (300, d0)], head=7)
    say(ax, 290, (c1 + d0) / 2, [('SQL', ss, 600, INK2)], ha='right')
    tw = (IW - 8) / 2
    for i, (k, v) in enumerate(TABLES):
        r_, c_ = divmod(i, 2)
        table(ax, IX + c_ * (tw + 8), d0 + 42 + r_ * (th + tg), tw, th, k, '', ms, ss)
    return fig


def build():
    kit.save(wide(), 'java-registration-arch.svg')
    kit.save(phone(), 'java-registration-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
