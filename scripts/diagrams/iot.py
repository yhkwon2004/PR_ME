"""INFU RETRO · 스마트 IoT 링거폴대 — CNN 기반 수액 이상탐지 구조도.

  iot-iv-pole-arch.svg / -arch-sm.svg  시스템 구조: 측정 · 신호 처리(로드셀 → ADS1232 → 칼만 필터 → 기준 유속 → 3단계 부호화) →
                                       연속 16개 상태 → 4×4 패턴 → 기기 안 경량 CNN 판별 → MQTT 알림, 그리고 학습 데이터(마네킹 · 가상환경) → CNN 학습 → 기기 탑재
  iot-iv-pole-cnn.svg  / -cnn-sm.svg   경량 CNN 층 풀이: 4×4×1 → Conv2D(3×3 · 8, same) → 4×4×8 → MaxPooling 2×2 → 2×2×8
                                       → Dense 16 → Dense 3 · Softmax → 정상 · 급속 · 폐색, 파라미터 80 + 528 + 51 = 659

근거: src/data/briefs.json의 iot-iv-pole 기술 노트(핵심 기술 · 해결 · 결과)와 소유자 진술(학습 데이터 = 원광대 간호학과와
마네킹으로 확보 + 가상환경 실험 데이터로 확대). 칼만 필터 모델 · τ 값 · 윈도 시간 길이 · 학습 프레임워크 · 데이터 규모는
자료에 없어 그리지 않는다(τ는 기호로만).
글자: 넓은 그림 1080 px 폭에 보조 글 13.5 px 이상(916 px 화면에서 11.4 px), 휴대폰 그림 12.5 px 이상(338 px에서 11.7 px). 4×4 칸 값은 논문 그림 2(b)(이상 · 막힘/폐색 패턴)를 옮긴 예시 — 그림에 '예시'로 적는다.
"""
import kit
from kit import INK, INK2, MUTE, LINE, TINT
from matplotlib.patches import Circle

HONEY = '#AD6229'
TONE = {0: '#FBF8F4', 1: '#E9BE8C', -1: HONEY}          # 사이트의 4×4 패턴 그림(cnn-pattern-key)과 같은 칸 색
CELL_INK = {0: MUTE, 1: INK, -1: '#FFFFFF'}
CELL_TXT = {0: '0', 1: '+1', -1: '−1'}
PATTERN = [0, 0, -1, -1, 0, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1]  # 논문 그림 2(b) — 예시
WHITE = '#FFFDF9'


# ── 공용 조각 ────────────────────────────────────────────────────────────────────────────
def frame(ax, x, y, w, h, title, tint, sub=None, size=17, sub_size=13, sub_dy=23):
    """kit.module + 이름 아래 둘째 줄(sub)"""
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18, y + 14 + size + sub_dy, sub, sub_size, 500, MUTE)


def two(main, sub=None, ms=15, ss=13, mw=600):
    rows = [(main, ms, mw, INK)]
    if sub:
        rows.append((sub, ss, 500, INK2))
    return rows


def pattern(ax, x, y, cell, gap, size=None, vals=PATTERN, r=4):
    """4×4 상태 칸(값 −1 · 0 · +1). 한 변 길이를 돌려준다"""
    for i, v in enumerate(vals):
        rr, cc = divmod(i, 4)
        cx, cy = x + cc * (cell + gap), y + rr * (cell + gap)
        kit.rbox(ax, cx, cy, cell, cell, r=r, fc=TONE[v], ec=LINE if v == 0 else TONE[v], lw=.9, z=3)
        if size:
            kit.text(ax, cx + cell / 2, cy + cell / 2 + size * .36, CELL_TXT[v], size, 700 if v else 500, CELL_INK[v], ha='center', z=4)
    return 4 * cell + 3 * gap


def tensor(ax, x, y, n, cell, gap, depth, d, tint='blue', hl=()):
    """n×n×depth 텐서 — 앞면(왼쪽 위 x, y)은 칸으로, 뒤 판은 (+d, −d)씩 비켜 쌓는다(참고 그림의 깊이 쌓기)"""
    edge, bg, fill = TINT[tint]
    side = n * cell + (n - 1) * gap
    for k in range(depth - 1, 0, -1):
        kit.rbox(ax, x + k * d - 2, y - k * d - 2, side + 4, side + 4, r=4, fc=fill, ec=edge, lw=.9, z=3)
    kit.rbox(ax, x - 2, y - 2, side + 4, side + 4, r=4, fc=WHITE, ec=edge, lw=1.1, z=3)
    for i in range(n * n):
        rr, cc = divmod(i, n)
        kit.rbox(ax, x + cc * (cell + gap), y + rr * (cell + gap), cell, cell, r=2,
                 fc=fill if i in hl else bg, ec=edge, lw=.8, z=3.2)
    return side


def vector(ax, x, y, n, cell, gap, tint='blue', horizontal=False):
    """n칸 벡터(Dense 출력) — 세로(기본) 또는 가로"""
    edge, bg, fill = TINT[tint]
    for i in range(n):
        cx, cy = (x + i * (cell + gap), y) if horizontal else (x, y + i * (cell + gap))
        kit.rbox(ax, cx, cy, cell, cell, r=2, fc=bg, ec=edge, lw=.8, z=3)
    return n * cell + (n - 1) * gap


def ring(ax, x, y, w, h, color, lw=2.2, r=5):
    kit.rbox(ax, x, y, w, h, r=r, fc='none', ec=color, lw=lw, z=5)


def badge(ax, cx, cy, n, size=13, fc=INK):
    """번호 동그라미(참고 그림의 (1)(2) 꼬리표)"""
    ax.add_patch(Circle((cx, cy), size * .82, fc=fc, ec='none', zorder=8))
    kit.text(ax, cx, cy + size * .36, str(n), size, 700, WHITE, ha='center', z=9)


def legend(ax, x, y, size=13, sw=14, step=None, horizontal=False, gap=14):
    """−1 느림 · 0 정상 · +1 빠름 칸 범례 — y는 첫 줄 글자 아랫줄"""
    items = [(-1, '−1 느림'), (0, '0 정상'), (1, '+1 빠름')]
    step = step or size * 1.75
    cx = x
    for i, (v, t) in enumerate(items):
        yy = y if horizontal else y + i * step
        kit.rbox(ax, cx, yy - sw + 2, sw, sw, r=3, fc=TONE[v], ec=LINE if v == 0 else TONE[v], lw=.9, z=3)
        w = kit.text(ax, cx + sw + 6, yy, t, size, 600, INK2)
        if horizontal:
            cx += sw + 6 + w + gap


def run_block(ax, x, y, w, h, runs, tint):
    """한 줄 상자 — 앞은 굵게(이름), 뒤는 보통(설명)처럼 굵기 · 색이 다른 조각을 한 줄에"""
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=8, fc=fill, ec=edge, lw=1.3, z=3)
    size = max(r[1] for r in runs)
    kit.say(ax, x + w / 2, y + h / 2 + size * .36, runs, ha='center', z=6)


# ── 1. 시스템 구조(넓은 그림) ─────────────────────────────────────────────────────────────
def arch_wide():
    W, H = 1080, 540
    fig, ax = kit.canvas(W, H)
    S, B, P, N = 'sage', 'blue', 'plum', 'stone'
    ms, ss = 15, 13.5                        # 916 px 화면에서 13.5 px → 11.4 px

    # A 측정 · 신호 처리 — 왼쪽 세로 줄(위 → 아래)
    frame(ax, 16, 16, 296, H - 32, '측정 · 신호 처리', S, sub='ESP32-WROOM-32E · 60×35mm 자체 PCB', sub_size=ss)
    bx, bw, bh, step, top = 36, 256, 56, 80, 92
    rows = [two('로드셀 1개', '수액 무게', ms, ss),
            two('ADS1232 · 24비트 ADC', 'ESP32가 1초마다 무게 기록', ms, ss),
            two('칼만 필터', '흔들림 노이즈 거르기', ms, ss),
            two('기준 유속 v_n 자가측정', '거치 직후 T 동안 줄어든 무게', ms, ss)]
    for i, r in enumerate(rows):
        kit.block(ax, bx, top + i * step, bw, bh, r, S)
        if i:
            kit.arrow(ax, [(bx + bw / 2, top + (i - 1) * step + bh), (bx + bw / 2, top + i * step)])
    b5y, b5h = top + 4 * step, 80
    kit.block(ax, bx, b5y, bw, b5h, [('3단계 부호화', ms, 600, INK), ('r(t)를 허용 오차 τ와 비교', ss, 500, INK2),
                                     ('느림(−1) · 정상(0) · 빠름(+1)', ss, 500, INK2)], S)
    kit.arrow(ax, [(bx + bw / 2, top + 3 * step + bh), (bx + bw / 2, b5y)])
    ym = b5y + b5h / 2                       # 아래 줄(패턴 → CNN → 알림)의 가운데 높이

    # D 학습 데이터 · CNN 학습 — 오른쪽 위
    frame(ax, 330, 16, W - 16 - 330, 190, '학습 데이터 · CNN 학습', P)
    dx, dw = 350, 152
    kit.block(ax, dx, 62, dw, 52, two('마네킹 실험 데이터', '원광대 간호학과와 협력', ms, ss), P)
    kit.block(ax, dx, 134, dw, 52, two('가상환경 실험 데이터', '학습 데이터 확대', ms, ss), P)
    cx0, cw = 540, 140                       # CNN 학습 · 경량 CNN이 같은 세로줄
    d3y, d3h = 96, 56
    kit.block(ax, cx0, d3y, cw, d3h, two('CNN 학습', None, ms), P)
    ex = dx + dw + 19
    kit.arrow(ax, [(dx + dw, 88), (ex, 88), (ex, d3y + 14), (cx0, d3y + 14)])
    kit.arrow(ax, [(dx + dw, 160), (ex, 160), (ex, d3y + d3h - 14), (cx0, d3y + d3h - 14)])
    rx, rw = 752, 250
    kit.block(ax, rx, d3y, rw, d3h, [('검증 정확도 97.3%', 17, 700, INK), ('최근 6 epoch 평균', ss, 500, INK2)], P, solid=False)
    kit.arrow(ax, [(cx0 + cw, d3y + d3h / 2), (rx, d3y + d3h / 2)])

    # B 기기 안 경량 CNN 판별 — 아래 가운데
    frame(ax, 330, 224, 370, H - 16 - 224, '기기 안 경량 CNN 판별', B)
    cell, gap = 26, 3
    side = 4 * cell + 3 * gap
    gx, gy = 350, ym - side / 2
    tw = kit.text(ax, gx, gy - 14, '연속 16개 상태 → 4×4', ms, 700, INK)
    kit.tag(ax, gx + tw + 30, gy - 19, '예시', ss)
    pattern(ax, gx, gy, cell, gap, size=ss)
    kit.arrow(ax, [(bx + bw, ym), (gx - 3, ym)])
    b1h = 84
    kit.block(ax, cx0, ym - b1h / 2, cw, b1h,
              [('경량 CNN', 17, 700, INK), ('정상 · 급속 · 폐색', ms, 600, INK), ('파라미터 659개', ss, 500, INK2)], B)
    kit.arrow(ax, [(gx + side + 3, ym), (cx0, ym)])
    kit.text(ax, (gx + side + 3 + cx0) / 2, ym - 10, '4×4×1', ss, 600, INK2, ha='center')
    ax_c = cx0 + cw / 2
    kit.arrow(ax, [(ax_c, d3y + d3h), (ax_c, ym - b1h / 2)])
    kit.text(ax, ax_c - 12, 298, 'TensorFlow Lite Micro', ss, 600, INK2, ha='right')
    kit.text(ax, ax_c - 12, 318, '약 10KB · 기기 탑재', ss, 500, MUTE, ha='right')

    # C 알림 — 아래 오른쪽
    nx = 718
    kit.module(ax, nx, 224, W - 16 - nx, H - 16 - 224, '알림', N)
    kit.text(ax, nx + 18 + kit.width('알림', 17, 700) + 10, 224 + 14 + 17, '잔량 · 유속 · 예상 종료 시각과 함께', ss, 500, MUTE)
    mx, mw, mh = 738, 140, 56
    kit.block(ax, mx, ym - mh / 2, mw, mh, two('MQTT 이벤트', '이상 판별 시 전송', ms, ss), N)
    kit.text(ax, mx + mw / 2, ym + mh / 2 + 24, '트래픽 80% 이상 감소', ss, 500, MUTE, ha='center')
    kit.arrow(ax, [(cx0 + cw, ym), (mx, ym)])
    ox, ow, oh = 914, 130, 46
    for oy, t in ((ym - 34, '스테이션 대시보드'), (ym + 34, '휴대폰 앱')):
        kit.block(ax, ox, oy - oh / 2, ow, oh, two(t, None, ms), N)
        kit.arrow(ax, [(mx + mw, ym), (896, ym), (896, oy), (ox, oy)])
    return fig


# ── 1-sm. 시스템 구조(휴대폰 세로) ────────────────────────────────────────────────────────
def arch_phone():
    W, H = 360, 675
    fig, ax = kit.canvas(W, H)
    S, B, P, N = 'sage', 'blue', 'plum', 'stone'
    ms, ss, ts = 14, 12.5, 16
    L, R, G = 12, 320, 8                         # 모듈 왼쪽 · 오른쪽 끝, 모듈 사이
    lane = 341                                   # 학습 → 경량 CNN 화살표가 내려가는 오른쪽 길

    # D 학습(맨 위)
    ph = 158
    frame(ax, L, 8, R - L, ph, '학습 데이터 · CNN 학습', P, size=ts)
    kit.block(ax, 26, 47, 136, 48, two('마네킹 실험 데이터', '원광대 간호학과와 협력', ms, ss), P)
    kit.block(ax, 170, 47, 136, 48, two('가상환경 실험 데이터', '학습 데이터 확대', ms, ss), P)
    d3x, d3y, d3w, d3h = 46, 107, 240, 48
    kit.block(ax, d3x, d3y, d3w, d3h, [('CNN 학습', ms, 600, INK), ('검증 정확도 97.3% · 최근 6 epoch 평균', ss, 500, INK2)], P)
    kit.arrow(ax, [(94, 95), (94, d3y)], head=7)
    kit.arrow(ax, [(238, 95), (238, d3y)], head=7)

    # A 측정 · 신호 처리
    ay = 8 + ph + G
    cell, gap = 22, 2
    side = 4 * cell + 3 * gap
    gx = 26
    gxc = gx + side / 2                          # 왼쪽 흐름 화살표 · 4×4 패턴의 가운데 x
    ah = 254
    kit.module(ax, L, ay, R - L, ah, '측정 · 신호 처리', S, size=ts)
    kit.text(ax, L + 18 + kit.width('측정 · 신호 처리', ts, 700) + 10, ay + 14 + ts, 'ESP32 · 60×35mm 자체 PCB', ss, 500, MUTE)
    rows = [('로드셀 1개', ' · 수액 무게'), ('ADS1232 · 24비트 ADC', ' · 1초마다 무게'), ('칼만 필터', ' · 흔들림 노이즈 거르기'),
            ('기준 유속 v_n', ' · 거치 직후 자가측정'), ('3단계 부호화', ' · 느림(−1) · 정상(0) · 빠름(+1)')]
    bx, bw, bh, step, by = 26, 280, 32, 42, ay + 44
    for i, (a, b) in enumerate(rows):
        run_block(ax, bx, by + i * step, bw, bh, [(a, ms, 600, INK), (b, ms, 500, INK2)], S)
        if i:
            kit.arrow(ax, [(gxc, by + (i - 1) * step + bh), (gxc, by + i * step)], head=7)
    a5b = by + 4 * step + bh

    # B 기기 안 경량 CNN 판별 — 왼쪽 4×4 패턴(값 표기), 오른쪽 이름 + CNN 상자
    byy = ay + ah + G
    bhh = 151
    kit.module(ax, L, byy, R - L, bhh, '', B)
    gy = byy + 12
    pattern(ax, gx, gy, cell, gap, size=ss, r=3)
    kit.arrow(ax, [(gxc, a5b), (gxc, gy - 2)], head=7)
    kit.text(ax, gxc, gy + side + 17, '연속 16개 상태', ss, 600, INK2, ha='center')
    kit.text(ax, gxc, gy + side + 33, '4×4 패턴 · 예시', ss, 500, MUTE, ha='center')
    cnx, cnw, cnh = 150, 156, 70
    kit.text(ax, cnx, byy + 29, '기기 안 경량 CNN 판별', ts, 700, INK)
    cny = byy + 44
    kit.block(ax, cnx, cny, cnw, cnh, [('정상 · 급속 · 폐색', ms, 700, INK), ('파라미터 659개 · 약 10KB', ss, 500, INK2),
                                        ('TensorFlow Lite Micro', ss, 500, INK2)], B)
    kit.arrow(ax, [(gx + side + 3, cny + cnh / 2), (cnx, cny + cnh / 2)], head=7)
    kit.arrow(ax, [(d3x + d3w, d3y + d3h / 2), (lane, d3y + d3h / 2), (lane, cny + 14), (cnx + cnw, cny + 14)], head=7)

    # C 알림 — 이름은 줄 왼쪽에(세로 길이를 아끼려고)
    cy0 = byy + bhh + G
    chh = H - 8 - cy0
    kit.module(ax, L, cy0, R - L, chh, '', N)
    kit.text(ax, L + 16, cy0 + chh / 2 + 6, '알림', ts, 700, INK)
    c1x, c1w = 72, 100
    kit.block(ax, c1x, cy0 + 10, c1w, chh - 20, two('MQTT 이벤트', None, ms), N)
    kit.block(ax, 190, cy0 + 10, 116, chh - 20, [('스테이션 대시보드', ms, 600, INK), ('휴대폰 앱', ms, 600, INK)], N)
    kit.arrow(ax, [(c1x + c1w, cy0 + chh / 2), (190, cy0 + chh / 2)], head=7)
    kit.arrow(ax, [(161, cny + cnh), (161, cy0 + 10)], head=7)
    return fig


# ── 2. 경량 CNN 층 풀이(넓은 그림) ────────────────────────────────────────────────────────
def cnn_wide():
    W, H = 1080, 520
    fig, ax = kit.canvas(W, H)
    edge = TINT['blue'][0]
    ss = 13.5                                      # 916 px 화면에서 13.5 px → 11.4 px
    yt = 205                                       # 텐서 줄 가운데
    row = 332                                      # 모양 글 줄(아랫줄)

    # 입력 패턴
    mw = 230
    frame(ax, 16, 16, mw, 488, '입력 패턴', 'honey', sub='연속 16개 상태 → 4×4', sub_size=ss)
    kit.tag(ax, 16 + 18 + kit.width('입력 패턴', 17, 700) + 30, 41, '예시', ss)
    cell, gap = 36, 4
    side = 4 * cell + 3 * gap
    gx, gy = 16 + (mw - side) / 2, yt - side / 2
    pattern(ax, gx, gy, cell, gap, size=15, r=5)
    win = 3 * cell + 2 * gap + 8
    ring(ax, gx - 4, gy - 4, win, win, edge)
    badge(ax, gx - 15, gy - 15, 1, size=ss, fc=edge)
    kit.text(ax, gx + side / 2, row, '4×4×1', 15, 700, INK, ha='center')
    legend(ax, gx, 372, size=ss, step=23)
    kit.text(ax, gx, 456, '흩어진 칸 = 순간 노이즈', ss, 500, INK2)
    kit.text(ax, gx, 478, '−1 덩어리 = 지속 이상', ss, 500, INK2)

    # 경량 CNN
    x0 = 264
    frame(ax, x0, 16, W - 16 - x0, 488, '경량 CNN', 'blue')
    kit.text(ax, x0 + 18 + kit.width('경량 CNN', 17, 700) + 10, 47, 'ESP32 안 · TensorFlow Lite Micro · 메모리 약 10KB', ss, 500, MUTE)

    # Conv2D → 4×4×8
    c1, g1, dd = 28, 2, 7
    s1 = 4 * c1 + 3 * g1
    t1x = 424
    t1y = yt - (s1 - 7 * dd) / 2
    tensor(ax, t1x, t1y, 4, c1, g1, 8, dd, hl=(8, 9, 12, 13))
    ring(ax, t1x - 3, t1y + 2 * (c1 + g1) - 3, 2 * c1 + g1 + 6, 2 * c1 + g1 + 6, INK2, lw=1.8, r=4)
    kit.arrow(ax, [(gx + side + 4, yt), (t1x - 4, yt)])
    lx = (x0 + 14 + t1x - 4) / 2
    kit.text(ax, lx, yt - 34, 'Conv2D', 15, 700, INK, ha='center')
    kit.text(ax, lx, yt - 13, '3×3 필터 8개', ss, 500, INK2, ha='center')
    kit.text(ax, lx, yt + 26, '크기 유지(same)', ss, 500, MUTE, ha='center')
    kit.text(ax, t1x + (s1 + 7 * dd) / 2, row, '4×4×8', 15, 700, INK, ha='center')
    badge(ax, t1x - 18, t1y + s1 + 8, 2, size=ss, fc=edge)

    # MaxPooling → 2×2×8
    s2 = 2 * c1 + g1
    t2x = 696
    t2y = yt - (s2 - 7 * dd) / 2
    tensor(ax, t2x, t2y, 2, c1, g1, 8, dd, hl=(2,))
    ring(ax, t2x - 3, t2y + c1 + g1 - 3, c1 + 6, c1 + 6, INK2, lw=1.8, r=4)
    a2 = t1x + s1 + 7 * dd + 4
    kit.arrow(ax, [(a2, yt), (t2x - 4, yt)])
    lx2 = (a2 + t2x - 4) / 2
    kit.text(ax, lx2, yt - 34, 'MaxPooling', 15, 700, INK, ha='center')
    kit.text(ax, lx2, yt - 13, '2×2', ss, 500, INK2, ha='center')
    kit.text(ax, t2x + (s2 + 7 * dd) / 2, row, '2×2×8', 15, 700, INK, ha='center')
    badge(ax, t2x - 18, t2y + s2 + 8, 2, size=ss, fc=edge)

    # Dense 16 → Dense 3 · Softmax → 정상 · 급속 · 폐색
    vc, vg = 10, 2
    vh = 16 * vc + 15 * vg
    v1x = 842
    vector(ax, v1x, yt - vh / 2, 16, vc, vg)
    kit.arrow(ax, [(t2x + s2 + 7 * dd + 4, yt), (v1x - 2, yt)])
    kit.text(ax, v1x + vc / 2, row, 'Dense 16', 15, 700, INK, ha='center')
    v3c, v3g = 24, 12
    v3h = 3 * v3c + 2 * v3g
    v3x = 914
    vector(ax, v3x, yt - v3h / 2, 3, v3c, v3g)
    kit.arrow(ax, [(v1x + vc + 2, yt), (v3x - 2, yt)])
    kit.text(ax, v3x + v3c / 2, row, 'Dense 3', 15, 700, INK, ha='center')
    kit.text(ax, v3x + v3c / 2, row + 21, 'Softmax', ss, 500, INK2, ha='center')
    ox, ow, oh = 974, 70, 32
    for i, t in enumerate(['정상', '급속', '폐색']):
        cy = yt - v3h / 2 + i * (v3c + v3g) + v3c / 2
        kit.block(ax, ox, cy - oh / 2, ow, oh, [(t, 15, 700, INK)], 'blue')
        kit.arrow(ax, [(v3x + v3c + 2, cy), (ox, cy)], head=7)

    # 풀이 · 파라미터
    tx = x0 + 22
    badge(ax, tx + 10, 401, 1, size=ss, fc=edge)
    kit.text(ax, tx + 28, 406, '3×3 창 · 필터 8개 — 크기를 유지하는(same) 합성곱 → 4×4×8', ss, 500, INK2)
    badge(ax, tx + 10, 431, 2, size=ss, fc=edge)
    kit.text(ax, tx + 28, 436, '2×2 칸마다 가장 큰 값 하나만 남김 → 2×2×8', ss, 500, INK2)
    from matplotlib.lines import Line2D
    ax.add_line(Line2D([tx, W - 36], [456, 456], color=LINE, lw=1 * kit.PT, zorder=2))
    kit.say(ax, tx, 486, [('파라미터 659개', 15, 700, INK), (' = 합성곱 ', 15, 500, INK2), ('80', 15, 700, INK),
                          (' + Dense(16) ', 15, 500, INK2), ('528', 15, 700, INK), (' + Dense(3) ', 15, 500, INK2), ('51', 15, 700, INK)])
    return fig


# ── 2-sm. 경량 CNN 층 풀이(휴대폰 세로) — 글은 왼쪽, 그림은 오른쪽 ─────────────────────────
def cnn_phone():
    W, H = 360, 670
    fig, ax = kit.canvas(W, H)
    edge = TINT['blue'][0]
    ms, ss = 14, 12.5
    L, R = 12, 348
    vc = 266                                     # 그림 줄 가운데 x
    tx = 28                                      # 글 줄 왼쪽 x

    # 입력
    frame(ax, L, 8, R - L, 180, '입력 패턴', 'honey', size=16)
    kit.tag(ax, L + 18 + kit.width('입력 패턴', 16, 700) + 28, 31, '예시', ss)
    cell, gap = 25, 3
    side = 4 * cell + 3 * gap
    gx, gy = vc - side / 2, 56
    pattern(ax, gx, gy, cell, gap, size=ss, r=4)
    win = 3 * cell + 2 * gap + 6
    ring(ax, gx - 3, gy - 3, win, win, edge, lw=2)
    badge(ax, gx - 14, gy - 12, 1, size=ss, fc=edge)
    kit.text(ax, tx, 66, '연속 16개 상태 → 4×4×1', ss, 600, INK)
    legend(ax, tx, 92, size=ss, sw=13, step=19)
    kit.text(ax, tx, 155, '흩어진 칸 = 순간 노이즈', ss, 500, INK2)
    kit.text(ax, tx, 174, '−1 덩어리 = 지속 이상', ss, 500, INK2)

    # CNN
    top = 198
    frame(ax, L, top, R - L, H - 8 - top, '경량 CNN', 'blue', size=16, sub='ESP32 안 · TensorFlow Lite Micro', sub_size=ss, sub_dy=19)
    c1, g1, dd = 18, 2, 5
    s1 = 4 * c1 + 3 * g1
    bw1 = s1 + 7 * dd
    t1x = vc - bw1 / 2
    t1y = top + 66 + 7 * dd
    kit.arrow(ax, [(vc, gy + side + 2), (vc, t1y - 7 * dd - 3)], head=7)
    tensor(ax, t1x, t1y, 4, c1, g1, 8, dd, hl=(8, 9, 12, 13))
    ring(ax, t1x - 3, t1y + 2 * (c1 + g1) - 3, 2 * c1 + g1 + 6, 2 * c1 + g1 + 6, INK2, lw=1.6, r=3)
    badge(ax, t1x - 15, t1y + s1 + 2, 2, size=ss, fc=edge)
    ly = t1y - 7 * dd / 2 + s1 / 2
    badge(ax, tx + 8, ly - 32, 1, size=ss, fc=edge)
    kit.text(ax, tx + 24, ly - 27, 'Conv2D', ms, 700, INK)
    kit.text(ax, tx, ly - 7, '3×3 필터 8개', ss, 500, INK2)
    kit.text(ax, tx, ly + 12, '크기 유지(same) → 4×4×8', ss, 500, INK2)
    kit.text(ax, tx, ly + 31, '파라미터 80', ss, 500, INK2)

    s2 = 2 * c1 + g1
    bw2 = s2 + 7 * dd
    t2x = vc - bw2 / 2
    t2y = t1y + s1 + 34 + 7 * dd
    kit.arrow(ax, [(vc, t1y + s1 + 3), (vc, t2y - 7 * dd - 3)], head=7)
    tensor(ax, t2x, t2y, 2, c1, g1, 8, dd, hl=(2,))
    ring(ax, t2x - 3, t2y + c1 + g1 - 3, c1 + 6, c1 + 6, INK2, lw=1.6, r=3)
    badge(ax, t2x - 15, t2y + s2 + 2, 2, size=ss, fc=edge)
    ly2 = t2y - 7 * dd / 2 + s2 / 2
    badge(ax, tx + 8, ly2 - 16, 2, size=ss, fc=edge)
    kit.text(ax, tx + 24, ly2 - 11, 'MaxPooling 2×2', ms, 700, INK)
    kit.text(ax, tx, ly2 + 9, '2×2마다 가장 큰 값 → 2×2×8', ss, 500, INK2)

    d1y = t2y + s2 + 32
    kit.arrow(ax, [(vc, t2y + s2 + 3), (vc, d1y - 2)], head=7)
    n, cw_, cg = 16, 7, 1.6
    vw = n * cw_ + (n - 1) * cg
    vector(ax, vc - vw / 2, d1y, n, cw_, cg, horizontal=True)
    kit.text(ax, tx, d1y + 1, 'Dense 16', ms, 700, INK)
    kit.text(ax, tx, d1y + 20, '파라미터 528', ss, 500, INK2)

    d3y = d1y + 46
    kit.arrow(ax, [(vc, d1y + cw_ + 2), (vc, d3y)], head=7)
    ow, oh, og = 48, 32, 3
    for i, t in enumerate(['정상', '급속', '폐색']):
        kit.block(ax, vc - (3 * ow + 2 * og) / 2 + i * (ow + og), d3y, ow, oh, [(t, ms, 700, INK)], 'blue')
    kit.text(ax, tx, d3y + 11, 'Dense 3 · Softmax', ms, 700, INK)
    kit.text(ax, tx, d3y + 30, '파라미터 51', ss, 500, INK2)
    from matplotlib.lines import Line2D
    ax.add_line(Line2D([tx, R - 16], [d3y + 48, d3y + 48], color=LINE, lw=1 * kit.PT, zorder=2))
    kit.say(ax, tx, d3y + 74, [('파라미터 659개', ms, 700, INK), (' = 80 + 528 + 51', ms, 500, INK2)])
    return fig


def build():
    kit.save(arch_wide(), 'iot-iv-pole-arch.svg')
    kit.save(arch_phone(), 'iot-iv-pole-arch-sm.svg')
    kit.save(cnn_wide(), 'iot-iv-pole-cnn.svg')
    kit.save(cnn_phone(), 'iot-iv-pole-cnn-sm.svg')
