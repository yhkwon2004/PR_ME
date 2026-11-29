"""AirSim · CARLA 엔드투엔드 자율주행(airsim-driving) — 시스템 구조도.

  airsim-driving-arch.svg / -arch-sm.svg  학습(Training.py · End-to-End Keras 모델 → 전이 학습 · 과적합 조정 → 모델 파일)
                                          → 주행 평가(안정적 주행 환경 10회 동작: 초기 모델 충돌 약 3회 → 조정 후 1회 이하)
                                          실시간 제어 루프(test.py · Road 클래스): ① 접속 · API 제어 모드(시작할 때 한 번)
                                          ② 화면 수신 → NumPy 배열 → 모델 추론 → CarControls → AirSimNH 차량 → 카메라 화면 → 다시 화면 수신

근거: src/data/briefs.json airsim-driving 기술 노트(lead · env · pipeline · deep · records)와 조사 파일(research-airsim.json).
조사 파일의 '모름' 항목 — 모델 층 구성 · 입력 해상도 · 학습 데이터 수집 · 사전학습 기반 모델 · 곡률 계산법 · 10회 시험을 한 시뮬레이터 —
은 그리지 않는다(그래서 주행 평가는 시뮬레이터가 아니라 모델 파일에서 잇는다).
주행 평가는 '초기 모델 → 조정 후' 두 결과를 한 상자에 담는다 — 모델 파일 화살표가 둘 중 한쪽 결과만 가리키지 않도록.
"""
import kit
from kit import INK, INK2, MUTE, TINT
from matplotlib.patches import Circle

WHITE = '#FFFDF9'
P, H, B, S = 'plum', 'honey', 'blue', 'sage'   # 학습 · 평가 · 제어 루프 · 시뮬레이터
MS, SS, TS = 15, 13.5, 18                      # 넓은 그림: 주 글 · 보조 글 · 모듈 이름(916 px 폭에서 보조 글 11.2 px)


# ── 공용 조각 ────────────────────────────────────────────────────────────────────────────
def rows3(main, *subs, ms=MS, ss=SS, mw=700):
    """굵은 첫 줄 + 보조 줄(최대 2줄)"""
    return [(main, ms, mw, INK)] + [(s, ss, 500, INK2) for s in subs]


def run_block(ax, x, y, w, h, runs, tint, solid=True):
    """한 줄 상자 — 이름(굵게) · 설명(보통)을 한 줄에"""
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=8, fc=fill if solid else WHITE, ec=edge, lw=1.3, z=3)
    size = max(r[1] for r in runs)
    kit.say(ax, x + w / 2, y + h / 2 + size * .36, runs, ha='center', z=6)


def badge(ax, cx, cy, n, size=SS, fc=INK):
    """번호 동그라미(참고 그림의 (1)(2) 꼬리표)"""
    ax.add_patch(Circle((cx, cy), size * .82, fc=fc, ec='none', zorder=8))
    kit.text(ax, cx, cy + size * .36, str(n), size, 700, WHITE, ha='center', z=9)


def compare(ax, x, y, w, h, before, after, ss, vs):
    """한 상자 안에 전 → 후 두 결과(각각 이름 · 값). before / after: (이름, 값).
    가운데 '→'는 값 줄에 놓인 글자 — '충돌 약 3회 → 충돌 1회 이하'로 읽힌다"""
    edge = TINT[H][0]
    kit.rbox(ax, x, y, w, h, r=8, fc=WHITE, ec=edge, lw=1.3, z=3)
    cols = [[(before[0], ss, 500, INK2), (before[1], vs, 700, INK2)],
            [(after[0], ss, 500, INK2), (after[1], vs, 700, INK)]]
    cw = [max(kit.width(s, sz, wt) for s, sz, wt, _ in c) for c in cols]
    aw = kit.width('→', vs, 700)
    gap = 12                                            # 글 ↔ 화살표 글자
    pad = (w - sum(cw) - 2 * gap - aw) / 2
    lx = x + pad + cw[0] / 2
    rx = x + pad + cw[0] + gap + aw + gap + cw[1] / 2
    cy = y + h / 2
    kit.lines(ax, lx, cy, cols[0])
    kit.lines(ax, rx, cy, cols[1])
    base = cy + (ss + vs) * 1.35 / 2 - vs * 1.35 * .3   # kit.lines가 놓는 값 줄의 아랫줄
    kit.text(ax, x + pad + cw[0] + gap + aw / 2, base, '→', vs, 700, INK2, ha='center')
    return pad


def phone_module(ax, x, y, w, h, title, tint, sub=None, ts=16, ss=12.5):
    """휴대폰 모듈 — 이름 옆 작은 글을 보조 글 크기(12.5)에 맞춰 직접 쓴다(kit.module은 이름의 0.78배)"""
    kit.module(ax, x, y, w, h, '', tint)
    tw = kit.text(ax, x + 18, y + 14 + ts, title, ts, 700, INK)
    if sub:
        kit.text(ax, x + 18 + tw + 10, y + 14 + ts, sub, ss, 500, MUTE)


# ── 1. 시스템 구조(넓은 그림) ─────────────────────────────────────────────────────────────
def arch_wide():
    W, Hh = 1100, 514
    fig, ax = kit.canvas(W, Hh)
    blue = TINT[B][0]

    # 윗줄 — 학습(왼쪽) · 주행 평가(오른쪽)
    t0, t1 = 16, 158
    kit.module(ax, 16, t0, 744, t1 - t0, '학습', P, size=TS, sub='Training.py · Keras')
    by, bh = 66, 74
    bc = by + bh / 2
    kit.block(ax, 36, by, 142, bh, rows3('End-to-End 모델', '카메라 화면 → 조향 값', '도로 곡률에 맞춰 학습'), P)
    kit.block(ax, 200, by, 142, bh, rows3('전이 학습 추가', '과적합이 없도록', '가중치 반복 조정'), P)
    m3x, m3w = 366, 226                         # 모델 파일 — 가운데(479)가 아래 '모델 추론'과 같은 세로줄
    kit.block(ax, m3x, by, m3w, bh, rows3('Keras 모델 파일', 'model-001 · 002 · 004.h5', 'Best_model.h5 · model-010.keras'), P, solid=False)
    kit.arrow(ax, [(178, bc), (200, bc)])
    kit.arrow(ax, [(342, bc), (m3x, bc)])

    kit.module(ax, 780, t0, 304, t1 - t0, '주행 평가', H, size=TS, sub='안정적 주행 환경')
    ex, ew = 800, 264
    compare(ax, ex, by, ew, bh, ('초기 모델', '충돌 약 3회'), ('전이 학습 · 조정 후', '충돌 1회 이하'), SS, 17)
    kit.arrow(ax, [(m3x + m3w, bc), (ex, bc)])
    kit.text(ax, (m3x + m3w + 780) / 2, bc - 12, '10회 동작 · 충돌 횟수', SS, 600, INK2, ha='center')

    # 아랫줄 — 실시간 제어 루프(왼쪽) · AirSim 시뮬레이터(오른쪽)
    b0, b1 = 184, 498
    kit.module(ax, 16, b0, 744, b1 - b0, '실시간 제어 루프', B, size=TS, sub='test.py · Road 클래스 · AirSim Python API')
    # ① 시작할 때 한 번
    sy, sh = b0 + 50, 74
    kit.block(ax, 36, sy, 264, sh, rows3('접속 · API 제어 모드', 'CarClient() · confirmConnection()', 'enableApiControl(True)'), B, solid=False)
    badge(ax, 323, sy + sh / 2, 1, fc=blue)
    kit.text(ax, 343, sy + sh / 2 + SS * .36, '시작할 때 한 번', SS, 600, INK2)
    # ② 프레임마다
    py, ph, pw = sy + sh + 28, 74, 158
    pc = py + ph / 2
    xs = [36, 218, 400, 582]
    rows = [rows3('화면 수신', 'getScreenRGB()', 'simGetImages'),
            rows3('NumPy 배열', 'image_data_uint8', '높이 × 너비 reshape'),
            rows3('모델 추론', '프레임마다 한 장', '18–40 ms/step'),
            rows3('CarControls', '가속 0.3 고정', '조향 값 매 프레임')]
    for i, (x, r) in enumerate(zip(xs, rows)):
        kit.block(ax, x, py, pw, ph, r, B)
        if i:
            kit.arrow(ax, [(xs[i - 1] + pw, pc), (x, pc)])
    c1 = xs[0] + pw / 2
    kit.arrow(ax, [(c1, sy + sh), (c1, py)])                       # 접속 → 첫 화면
    c3 = xs[2] + pw / 2                                            # = 479
    kit.arrow(ax, [(c3, by + bh), (c3, py)])                       # 모델 파일 → 모델 추론
    kit.text(ax, c3 + 12, sy + 28, 'load_model', SS, 600, INK2)
    kit.text(ax, c3 + 12, sy + 49, 'model-010.keras', SS, 700, INK)

    # AirSim 시뮬레이터
    kit.module(ax, 780, b0, 304, b1 - b0, 'AirSim 시뮬레이터', S, size=TS)
    kit.text(ax, 798, b0 + 58, 'AirSimNH 주택가 환경', SS, 500, MUTE)
    kit.text(ax, 798, b0 + 79, '언리얼 엔진 · Windows', SS, 500, MUTE)
    vx, vw = 800, 264
    kit.block(ax, vx, py, vw, ph, rows3('차량', 'Control Mode: API', '속도 2.2–2.3 m/s'), S)
    yr = py + ph + 46                                              # 되돌아오는 줄(카메라 화면 → 화면 수신)
    cy, ch = yr - 24, 48
    kit.block(ax, vx, cy, vw, ch, rows3('카메라 화면'), S)
    kit.arrow(ax, [(xs[3] + pw, pc), (vx, pc)])                    # CarControls → 차량
    kit.arrow(ax, [(vx + vw / 2, py + ph), (vx + vw / 2, cy)])     # 차량 → 카메라 화면
    kit.arrow(ax, [(vx, yr), (c1, yr), (c1, py + ph)])             # 카메라 화면 → 다음 화면 수신
    badge(ax, 236, yr - 20, 2, fc=blue)
    kit.text(ax, 256, yr - 20 + SS * .36, '프레임마다 반복', SS, 600, INK2)
    return fig


# ── 1-sm. 시스템 구조(휴대폰 세로) ────────────────────────────────────────────────────────
def arch_phone():
    ms, ss, ts = 14, 12.5, 16
    L, R = 12, 348                    # 모듈 왼쪽 · 오른쪽 끝
    lane_l, lane_r = 24, 334          # 왼쪽 길: 카메라 화면 → 화면 수신 · 오른쪽 길: 모델 파일 → 모델 추론
    bdx = 43                          # 번호 동그라미 줄
    bx, bw = 62, 256                  # 제어 루프 · 시뮬레이터 상자 줄
    G = 5                             # 모듈 사이
    # 세로 자리(위 → 아래) — 글자와 상자 테두리 사이를 8px 넘게
    a0 = 6
    b12y, b12h = a0 + 42, 48          # End-to-End · 전이 학습
    m3y, m3h = b12y + b12h + 10, 32   # 모델 파일
    ah = m3y + m3h + 10 - a0
    d0 = a0 + ah + G
    ey, eh = d0 + 40, 50
    dh = ey + eh + 10 - d0
    l0 = d0 + dh + G
    sy, sh = l0 + 42, 66              # 접속 · API 제어 모드
    rh, step = 32, 42
    ry = [sy + sh + 12 + i * step for i in range(4)]
    ly = ry[3] + rh + 22              # 번호 풀이 줄(글자 아랫줄)
    lh = ly + 12 - l0
    c0 = l0 + lh + G
    vy, vh = c0 + 38, 48
    Hh = vy + vh + 8 + 6

    W = 360
    fig, ax = kit.canvas(W, Hh)
    blue = TINT[B][0]

    # A 학습
    phone_module(ax, L, a0, R - L, ah, '학습', P, sub='Training.py · Keras', ts=ts, ss=ss)
    kit.block(ax, 26, b12y, 140, b12h, rows3('End-to-End 모델', '화면 곡률 → 조향 값', ms=ms, ss=ss), P)
    kit.block(ax, 178, b12y, 140, b12h, rows3('전이 학습 추가', '과적합 방지 가중치 조정', ms=ms, ss=ss), P)
    kit.arrow(ax, [(166, b12y + b12h / 2), (178, b12y + b12h / 2)], head=7)
    m3c = m3y + m3h / 2
    run_block(ax, 26, m3y, 292, m3h, [('Keras 모델 파일', ms, 700, INK), (' · .h5 · .keras', ms, 500, INK2)], P, solid=False)
    kit.arrow(ax, [(248, b12y + b12h), (248, m3y)], head=7)

    # D 주행 평가 — 전 → 후를 한 상자에
    phone_module(ax, L, d0, R - L, dh, '주행 평가', H, sub='안정적 주행 환경 · 10회 동작', ts=ts, ss=ss)
    compare(ax, 26, ey, 292, eh, ('초기 모델', '충돌 약 3회'), ('전이 학습 · 조정 후', '충돌 1회 이하'), ss, 15)
    kit.arrow(ax, [(296, m3y + m3h), (296, ey)], head=7)          # 모델 파일 → 평가

    # B 실시간 제어 루프
    kit.module(ax, L, l0, R - L, lh, '', B)
    tw = kit.text(ax, L + 18, l0 + 30, '실시간 제어 루프', ts, 700, INK)
    kit.text(ax, L + 18 + tw + 8, l0 + 30, 'test.py', ss, 500, MUTE)
    kit.text(ax, lane_r - 12, l0 + 30, 'model-010.keras', ss, 700, INK, ha='right')
    kit.block(ax, bx, sy, bw, sh, rows3('접속 · API 제어 모드', 'CarClient() · confirmConnection()', 'enableApiControl(True)', ms=ms, ss=ss), B, solid=False)
    badge(ax, bdx, sy + sh / 2, 1, size=ss, fc=blue)
    runs = [[('화면 수신', ms, 700, INK), (' · simGetImages', ms, 500, INK2)],
            [('NumPy 배열', ms, 700, INK), (' · 높이 × 너비 reshape', ms, 500, INK2)],
            [('모델 추론', ms, 700, INK), (' · 한 장씩 · 18–40 ms/step', ms, 500, INK2)],
            [('CarControls', ms, 700, INK), (' · 가속 0.3 · 조향 매 프레임', ms, 500, INK2)]]
    cxr = 120                                                       # 줄 사이 화살표 x
    for i, (y, r) in enumerate(zip(ry, runs)):
        run_block(ax, bx, y, bw, rh, r, B)
        kit.arrow(ax, [(cxr, (sy + sh) if i == 0 else ry[i - 1] + rh), (cxr, y)], head=7)
    ycn = ry[2] + rh / 2                                            # 모델 추론 가운데
    kit.arrow(ax, [(318, m3c), (lane_r, m3c), (lane_r, ycn), (bx + bw, ycn)], head=7)
    badge(ax, bdx, (ry[1] + ry[2] + rh) / 2, 2, size=ss, fc=blue)
    x = bx + 10.25                                                  # 번호 풀이
    for n, t in ((1, '시작할 때 한 번'), (2, '프레임마다 반복')):
        badge(ax, x, ly - 4.5, n, size=ss, fc=blue)
        x += 10.25 + 8 + kit.text(ax, x + 10.25 + 8, ly, t, ss, 600, INK2) + 16 + 10.25

    # C AirSim 시뮬레이터
    kit.module(ax, L, c0, R - L, Hh - 6 - c0, '', S)
    tw = kit.text(ax, bx, c0 + 28, 'AirSim 시뮬레이터', ts, 700, INK)
    kit.text(ax, bx + tw + 8, c0 + 28, 'AirSimNH 주택가', ss, 500, MUTE)
    camx, camw = bx, 92
    vx, vw = 178, bx + bw - 178
    kit.block(ax, camx, vy, camw, vh, rows3('카메라 화면', ms=ms, mw=600), S)
    kit.block(ax, vx, vy, vw, vh, rows3('차량', 'Control Mode: API', ms=ms, ss=ss), S)
    kit.arrow(ax, [(vx, vy + vh / 2), (camx + camw, vy + vh / 2)], head=7)   # 차량 → 카메라 화면
    kit.arrow(ax, [(300, ry[3] + rh), (300, vy)], head=7)                    # CarControls → 차량
    y1 = ry[0] + rh / 2
    kit.arrow(ax, [(camx, vy + vh / 2), (lane_l, vy + vh / 2), (lane_l, y1), (bx, y1)], head=7)
    return fig


def build():
    kit.save(arch_wide(), 'airsim-driving-arch.svg')
    kit.save(arch_phone(), 'airsim-driving-arch-sm.svg')
