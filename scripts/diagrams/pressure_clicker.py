"""발달장애 아동 측정 클리커(pressure-clicker) — 데이터 흐름 + 판단 알고리즘(행동 지수 BS) 구조도.

  pressure-clicker-arch.svg / -arch-sm.svg
      클리커(압력센서 손잡이 · 4채널 · 스위치 삽입구 · USB-C 충전포트) → 센서 측정 데이터 → MQTT 통신 → 데이터베이스 기록 →
      판단 알고리즘: ① 정규화 x_i(t) = (P_i(t) − P_min) / (P_max − P_min) → ② 평균 압력 μ · 압력 변동성 σ(구간 T) ·
      ③ 반복 패턴 FFT → 피크 f_peak · ④ 반응 지연 Latency = t_response − t_stimulus(x > τ) → 행동 지수
      BS = w1·μ + w2·σ + w3·f_peak − w4·Latency → 매주 상태 기록 → 보호자 앱(종합 점수 · 홈 · 주간 · 월간 · 손가락 압력 센서 · 운동 모드).

사실의 근거: 슬라이드 public/media/projects/pressure-clicker/05.webp(보호자 정보 제공 서비스 · MQTT → DB · 앱 화면),
06.webp · 07.webp(판단 알고리즘 수식), 01.webp(하우징 CAD 도면 라벨), Notion 현행 페이지(진단이 아닌 센서 입력 프로토타입),
projects.json(MQTT로 DB에 쌓아 보호자 앱으로).
w1 ~ w4 · τ · T · P_min · P_max 값, 4채널을 BS 하나로 묶는 방법, 알고리즘이 도는 곳(기기 · 서버), AI 모델 성능 수치는
기록이 없어 쓰지 않는다(기호로만). 앱의 종합 점수 81은 화면 시안 값이라 '예시'로 적는다. 진단 표현은 쓰지 않는다.
"""
import math
from matplotlib.patches import Circle, Polygon, PathPatch, Arc
from matplotlib.path import Path
from matplotlib.lines import Line2D
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
S, Hn, B, P, N = 'sage', 'honey', 'blue', 'plum', 'stone'


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def frame(ax, x, y, w, h, title, tint, size=17, inline=None, inline_size=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if inline:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, inline, inline_size, 500, MUTE)


def seg(ax, pts, color=INK2, lw=1.4, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='round', dash_capstyle='butt'))


def _parts(toks, size, sub):
    out = []
    for t in toks:
        if isinstance(t, str):
            out.append((t, size, 0))
        else:
            k, s = t
            out.append((s, sub, size * .26 if k == '_' else -size * .4))
    return out


def mwidth(toks, size, weight=600, sub=13.5):
    return sum(kit.width(s, sz, weight) for s, sz, _ in _parts(toks, size, sub))


def math_(ax, x, y, toks, size=16, weight=600, color=INK, sub=13.5, ha='left', z=6):
    """수식 한 줄 — toks: 글 또는 ('_', 아래첨자) · ('^', 위첨자). 첨자도 sub px 이상(최소 글 크기 규칙). 폭을 돌려준다"""
    parts = _parts(toks, size, sub)
    w = sum(kit.width(s, sz, weight) for s, sz, _ in parts)
    x0 = x - w if ha == 'right' else x - w / 2 if ha == 'center' else x
    for s, sz, dy in parts:
        kit.text(ax, x0, y + dy, s, sz, weight, color, z=z)
        x0 += kit.width(s, sz, weight)
    return w


def frac(ax, x, ybar, num, den, size=16, weight=600, color=INK, sub=13.5, z=6):
    """분수 — 왼쪽 x, 가로줄 높이 ybar. 폭을 돌려준다"""
    w = max(mwidth(num, size, weight, sub), mwidth(den, size, weight, sub)) + 8
    math_(ax, x + w / 2, ybar - 7, num, size, weight, color, sub, ha='center', z=z)
    seg(ax, [(x, ybar), (x + w, ybar)], color, 1.3, z=z)
    math_(ax, x + w / 2, ybar + size + 3, den, size, weight, color, sub, ha='center', z=z)
    return w


def badge(ax, cx, cy, n, size=13.5, fc=INK):
    ax.add_patch(Circle((cx, cy), size * .82, fc=fc, ec='none', zorder=8))
    kit.text(ax, cx, cy + size * .36, str(n), size, 700, WHITE, ha='center', z=9)


def grip(ax, cx, cy, h, z=5):
    """클리커 손잡이 기호 — 골이 진 손잡이 + 위 커버(도면 01의 모양을 줄인 것)"""
    w = h * .42
    edge, bg, fill = TINT['blue']
    kit.rbox(ax, cx - w / 2, cy - h / 2 + h * .12, w, h * .88, r=w * .45, fc=fill, ec=edge, lw=1.3, z=z)
    for k in range(1, 5):
        yy = cy - h / 2 + h * .12 + h * .88 * k / 5
        ax.add_patch(Arc((cx, yy - 3), w * .9, 7, theta1=200, theta2=340, ec=edge, lw=1.0 * kit.PT, zorder=z + .1))
    sg = TINT['sage']
    kit.rbox(ax, cx - w * .6, cy - h / 2, w * 1.2, h * .14, r=3, fc=sg[2], ec=sg[0], lw=1.2, z=z + .2)
    for k in (-1, 1):  # 4채널 센서 자리 표시(점)
        for j in (0, 1):
            ax.add_patch(Circle((cx + k * w * .22, cy - h * .05 + j * h * .26), 2.2, fc=edge, ec='none', zorder=z + .2))


# ── 넓은 그림 ───────────────────────────────────────────────────────────────────────────
def arch_wide():
    W, H = 1100, 556
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    BE, HE, NE, SE, PE = (TINT[t][0] for t in (B, Hn, N, S, P))
    LW = 250                                   # 왼쪽 줄 폭
    RX = 16 + LW + 44                          # 오른쪽 모듈 시작 x

    # 클리커
    c0, c1 = 16, 266
    frame(ax, 16, c0, LW, c1 - c0, '클리커', B)
    kit.block(ax, 34, 62, LW - 36, 38, [('스위치 삽입구', ms, 600, INK)], B, solid=False)
    kit.block(ax, 34, 110, LW - 36, 38, [('USB-C 충전포트', ms, 600, INK)], B, solid=False)
    k1 = (34, 160, LW - 36, 92)
    kit.rbox(ax, *k1, r=8, fc=TINT[B][2], ec=BE, lw=1.3, z=3)
    grip(ax, k1[0] + 34, k1[1] + k1[3] / 2, 70)
    kit.lines(ax, k1[0] + 66, k1[1] + k1[3] / 2, [('압력센서', ms, 700, INK), ('손잡이', ms, 700, INK), ('4채널', ss, 600, INK2)], ha='left')

    # 전송 · 저장
    d0, d1 = 306, 540
    frame(ax, 16, d0, LW, d1 - d0, '전송 · 저장', N)
    m1 = (34, 356, LW - 36, 52)
    kit.block(ax, *m1, [('MQTT 통신', 17, 700, INK)], N)
    m2 = (34, 432, LW - 36, 64)
    kit.block(ax, *m2, [('데이터베이스', 17, 700, INK), ('기록', ms, 600, INK2)], N)
    xa = 16 + LW / 2
    kit.arrow(ax, [(xa, k1[1] + k1[3]), (xa, m1[1])])
    kit.text(ax, xa + 12, (c1 + d0) / 2 + 5, '센서 측정 데이터', ss, 700, INK2)
    kit.arrow(ax, [(xa, m1[1] + m1[3]), (xa, m2[1])])

    # 보호자 앱
    a0, a1 = 16, 176
    frame(ax, RX, a0, 1084 - RX, a1 - a0, '보호자 앱', Hn, inline='정보 제공 서비스')
    ay, ah = 66, 92
    apps = [('홈 · 주간 · 월간', '탭'), ('손가락', '압력 센서'), ('운동 모드', '토글')]
    ax0 = RX + 20
    aw = 146
    for i, (t, s_) in enumerate(apps):
        kit.block(ax, ax0 + i * (aw + 12), ay, aw, ah, [(t, ms, 700, INK), (s_, ss, 500, INK2)], Hn, solid=False)
    sc = (ax0 + 3 * (aw + 12), ay, 1084 - 20 - (ax0 + 3 * (aw + 12)), ah)
    kit.rbox(ax, *sc, r=8, fc=TINT[Hn][2], ec=HE, lw=1.3, z=3)
    kit.text(ax, sc[0] + 16, sc[1] + 30, '종합 점수', ms, 700, INK)
    kit.text(ax, sc[0] + 16, sc[1] + 74, '81', 34, 700, INK)
    kit.tag(ax, sc[0] + 16 + kit.width('81', 34, 700) + 32, sc[1] + 64, '예시', ss)

    # 판단 알고리즘
    g0, g1 = 216, 540
    frame(ax, RX, g0, 1084 - RX, g1 - g0, '판단 알고리즘', P, inline='4채널 압력 → 행동 지수 BS')
    # ① 정규화
    s1 = (RX + 20, 300, 196, 176)
    kit.rbox(ax, *s1, r=8, fc=TINT[P][2], ec=PE, lw=1.3, z=3)
    badge(ax, s1[0] + 22, s1[1] + 24, 1, fc=PE)
    kit.text(ax, s1[0] + 40, s1[1] + 30, '정규화', ms, 700, INK)
    fx = s1[0] + 16
    w0 = math_(ax, fx, s1[1] + 96, ['x', ('_', 'i'), '(t) = '], 16)
    frac(ax, fx + w0, s1[1] + 90, ['P', ('_', 'i'), '(t) − P', ('_', 'min')], ['P', ('_', 'max'), ' − P', ('_', 'min')], 16)
    kit.text(ax, s1[0] + 16, s1[1] + 146, 'i = 1, 2, 3, 4 채널', ss, 500, INK2)
    kit.text(ax, s1[0] + 16, s1[1] + 164, 't = 시간 샘플', ss, 500, INK2)
    kit.arrow(ax, [(m2[0] + m2[2], m2[1] + 22), (s1[0], m2[1] + 22)])
    # ② ③ ④
    fx0, fw, fh = s1[0] + s1[2] + 50, 262, 82
    fy = [262, 354, 446]
    kit.block(ax, fx0, fy[0], fw, fh, [], P, solid=False)
    badge(ax, fx0 + 22, fy[0] + 24, 2, fc=PE)
    kit.text(ax, fx0 + 40, fy[0] + 30, '강도 · 변동성', ms, 700, INK)
    kit.say(ax, fx0 + 16, fy[0] + 62, [('평균 압력 μ', ms, 600, INK), (' · ', ms, 500, INK2), ('압력 변동성 σ', ms, 600, INK)], z=6)
    kit.block(ax, fx0, fy[1], fw, fh, [], P, solid=False)
    badge(ax, fx0 + 22, fy[1] + 24, 3, fc=PE)
    kit.text(ax, fx0 + 40, fy[1] + 30, '반복 패턴 · FFT', ms, 700, INK)
    w3 = math_(ax, fx0 + 16, fy[1] + 62, ['X(f)의 피크 → f', ('_', 'peak')], ms)
    kit.block(ax, fx0, fy[2], fw, fh, [], P, solid=False)
    badge(ax, fx0 + 22, fy[2] + 24, 4, fc=PE)
    kit.text(ax, fx0 + 40, fy[2] + 30, '반응 지연', ms, 700, INK)
    math_(ax, fx0 + 16, fy[2] + 60, ['Latency = t', ('_', 'response'), ' − t', ('_', 'stimulus')], ms)
    kit.text(ax, fx0 + fw - 16, fy[1] + 30, '구간 T', ss, 500, MUTE, ha='right')
    kit.text(ax, fx0 + fw - 16, fy[2] + 30, 'x > τ', ss, 600, MUTE, ha='right')
    kit.text(ax, fx0 + fw - 16, fy[0] + 30, '구간 T', ss, 500, MUTE, ha='right')
    # ① → ②③④ (갈래)
    jx = s1[0] + s1[2] + 25
    ym1 = s1[1] + s1[3] / 2
    seg(ax, [(s1[0] + s1[2], ym1), (jx, ym1)], INK2, 1.6)
    seg(ax, [(jx, fy[0] + fh / 2), (jx, fy[2] + fh / 2)], INK2, 1.6)
    for y_ in fy:
        kit.arrow(ax, [(jx, y_ + fh / 2), (fx0, y_ + fh / 2)])
    # BS
    bs = (fx0 + fw + 50, 300, 1084 - 20 - (fx0 + fw + 50), 176)
    kit.rbox(ax, *bs, r=8, fc=TINT[P][2], ec=PE, lw=1.6, z=3)
    kit.text(ax, bs[0] + 16, bs[1] + 30, '행동 지수 BS', ms, 700, INK)
    bx = bs[0] + 16
    math_(ax, bx, bs[1] + 70, ['BS = w', ('_', '1'), '·μ + w', ('_', '2'), '·σ'], ms)
    math_(ax, bx, bs[1] + 100, ['+ w', ('_', '3'), '·f', ('_', 'peak')], ms)
    math_(ax, bx, bs[1] + 130, ['− w', ('_', '4'), '·Latency'], ms)
    math_(ax, bx, bs[1] + 160, ['w', ('_', '1'), ' ~ w', ('_', '4'), ' : 가중치'], ss, 500, INK2)
    jx2 = fx0 + fw + 25
    for y_ in fy:
        seg(ax, [(fx0 + fw, y_ + fh / 2), (jx2, y_ + fh / 2)], INK2, 1.6)
    seg(ax, [(jx2, fy[0] + fh / 2), (jx2, fy[2] + fh / 2)], INK2, 1.6)
    kit.arrow(ax, [(jx2, bs[1] + bs[3] / 2), (bs[0], bs[1] + bs[3] / 2)])
    # BS → 종합 점수
    xs_ = bs[0] + bs[2] / 2
    kit.arrow(ax, [(xs_, bs[1]), (xs_, sc[1] + sc[3])], color=HE, lw=2)
    kit.text(ax, xs_ - 10, bs[1] - 14, '매주 상태 기록', ss, 700, HE, ha='right')
    return fig


# ── 휴대폰 세로 ─────────────────────────────────────────────────────────────────────────
def arch_phone():
    W, H = 360, 680
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    L, R = 12, 348
    IL, IR = 26, 334
    BE, HE, NE, SE, PE = (TINT[t][0] for t in (B, Hn, N, S, P))
    G = 24

    # 클리커
    y1 = 8
    frame(ax, L, y1, R - L, 100, '클리커', B, size=ts)
    k1 = (IL, y1 + 34, 150, 56)
    kit.rbox(ax, *k1, r=8, fc=TINT[B][2], ec=BE, lw=1.2, z=3)
    grip(ax, k1[0] + 20, k1[1] + 28, 42)
    kit.lines(ax, k1[0] + 42, k1[1] + 28, [('압력센서 손잡이', ms, 700, INK), ('4채널', ss, 600, INK2)], ha='left')
    kit.block(ax, IL + 160, y1 + 34, IR - IL - 160, 26, [('스위치 삽입구', ss, 600, INK)], B, solid=False)
    kit.block(ax, IL + 160, y1 + 64, IR - IL - 160, 26, [('USB-C 충전포트', ss, 600, INK)], B, solid=False)

    # 전송 · 저장
    y2 = y1 + 100 + G
    frame(ax, L, y2, R - L, 78, '전송 · 저장', N, size=ts)
    m1 = (IL, y2 + 34, 150, 34)
    kit.block(ax, *m1, [('MQTT 통신', ms, 700, INK)], N)
    m2 = (IR - 136, y2 + 34, 136, 34)
    kit.block(ax, *m2, [('데이터베이스 기록', ms, 700, INK)], N)
    kit.arrow(ax, [(m1[0] + m1[2], m1[1] + 17), (m2[0], m1[1] + 17)], head=7)
    xa = k1[0] + 128
    kit.arrow(ax, [(xa, k1[1] + k1[3]), (xa, m1[1])], head=7)
    kit.text(ax, xa + 10, y2 - 9, '센서 측정 데이터', ss, 700, INK2)

    # 판단 알고리즘
    y3 = y2 + 78 + G
    ph3 = 326
    frame(ax, L, y3, R - L, ph3, '판단 알고리즘', P, size=ts)
    xd = m2[0] + m2[2] / 2
    s1 = (IL, y3 + 38, IR - IL, 64)
    kit.rbox(ax, *s1, r=8, fc=TINT[P][2], ec=PE, lw=1.2, z=3)
    kit.arrow(ax, [(xd, m2[1] + m2[3]), (xd, s1[1])], head=7)
    kit.text(ax, xd - 10, y3 - 9, '기록된 데이터', ss, 700, INK2, ha='right')
    badge(ax, s1[0] + 18, s1[1] + 22, 1, size=ss, fc=PE)
    kit.text(ax, s1[0] + 34, s1[1] + 27, '정규화', ms, 700, INK)
    kit.text(ax, s1[0] + 12, s1[1] + 51, 'i = 1 … 4 채널', ss, 500, INK2)
    fx = s1[0] + 124
    w0 = math_(ax, fx, s1[1] + 38, ['x', ('_', 'i'), '(t) = '], ms, sub=12.5)
    frac(ax, fx + w0, s1[1] + 33, ['P', ('_', 'i'), '(t) − P', ('_', 'min')], ['P', ('_', 'max'), ' − P', ('_', 'min')], ms, sub=12.5)
    # ② ③ ④
    rx0, rx1 = IL + 20, IR - 20
    ry, rh, rs = s1[1] + s1[3] + 16, 36, 42
    for k in range(3):
        yy = ry + k * rs
        kit.rbox(ax, rx0, yy, rx1 - rx0, rh, r=8, fc=WHITE, ec=PE, lw=1.2, z=3)
        badge(ax, rx0 + 18, yy + rh / 2, k + 2, size=ss, fc=PE)
        tb = yy + rh / 2 + 5
        if k == 0:
            kit.text(ax, rx0 + 36, tb, '평균 압력 μ · 압력 변동성 σ', ms, 600, INK)
        elif k == 1:
            math_(ax, rx0 + 36, tb, ['반복 패턴 피크 → f', ('_', 'peak')], ms, sub=12.5)
            kit.text(ax, rx1 - 10, tb, 'FFT', ss, 600, MUTE, ha='right')
        else:
            math_(ax, rx0 + 36, tb, ['Latency = t', ('_', 'response'), ' − t', ('_', 'stimulus')], ms, sub=12.5)
    # ① → ②③④ 갈래(왼쪽) · ②③④ → BS 모음(오른쪽)
    jx = IL + 9
    seg(ax, [(jx, s1[1] + s1[3]), (jx, ry + 2 * rs + rh / 2)], INK2, 1.4)
    for k in range(3):
        kit.arrow(ax, [(jx, ry + k * rs + rh / 2), (rx0, ry + k * rs + rh / 2)], head=6)
    jx2 = IR - 9
    by = ry + 2 * rs + rh + 14
    for k in range(3):
        seg(ax, [(rx1, ry + k * rs + rh / 2), (jx2, ry + k * rs + rh / 2)], INK2, 1.4)
    kit.arrow(ax, [(jx2, ry + rh / 2), (jx2, by)], head=6)
    bs = (IL, by, IR - IL, 64)
    kit.rbox(ax, *bs, r=8, fc=TINT[P][2], ec=PE, lw=1.5, z=3)
    math_(ax, bs[0] + 12, by + 25, ['행동 지수 BS = w', ('_', '1'), '·μ + w', ('_', '2'), '·σ'], ms, sub=12.5)
    math_(ax, bs[0] + 12, by + 48, ['+ w', ('_', '3'), '·f', ('_', 'peak'), ' − w', ('_', '4'), '·Latency'], ms, sub=12.5)

    # 보호자 앱
    y4 = y3 + ph3 + G
    frame(ax, L, y4, R - L, H - 8 - y4, '보호자 앱', Hn, size=ts)
    sc = (IR - 124, y4 + 12, 124, H - 8 - y4 - 22)
    kit.rbox(ax, *sc, r=8, fc=TINT[Hn][2], ec=HE, lw=1.2, z=3)
    kit.text(ax, sc[0] + 12, sc[1] + 21, '종합 점수', ms, 700, INK)
    kit.text(ax, sc[0] + 12, sc[1] + 50, '81', 24, 700, INK)
    kit.tag(ax, sc[0] + 12 + kit.width('81', 24, 700) + 28, sc[1] + 42, '예시', ss)
    xs_ = sc[0] + 40
    kit.arrow(ax, [(xs_, bs[1] + bs[3]), (xs_, sc[1])], color=HE, lw=1.8, head=7)
    kit.text(ax, xs_ - 10, y4 - 9, '매주 상태 기록', ss, 700, HE, ha='right')
    kit.text(ax, IL, y4 + 58, '홈 · 주간 · 월간', ss, 600, INK)
    kit.text(ax, IL, y4 + 77, '손가락 압력 센서 · 운동 모드', ss, 600, INK)
    return fig


def build():
    kit.save(arch_wide(), 'pressure-clicker-arch.svg')
    kit.save(arch_phone(), 'pressure-clicker-arch-sm.svg')
