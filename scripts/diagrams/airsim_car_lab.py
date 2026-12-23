"""AirSim 차량 예측 · 회피 주행(airsim-car-lab) — 시스템 구조도.

  airsim-car-lab-arch.svg / -arch-sm.svg  AirSim(앞 카메라 깊이 · 자세 · 차량) → 인지(깊이 투영 · 격자 묶기 · 물체 추적) → 예측 · 선택
                                          (왼쪽 · 중앙 · 오른쪽 3초) ← 경로(위치 찾기 · 앞길 곡률 · 목표 속도), 선택 → 제어(Pure Pursuit 조향 ·
                                          속도 PI) → 차량 명령 → 다시 AirSim. 바탕은 기록 파일과 안전 정지 조건.

근거: 저장소 airsim_car(커밋 68301eb)의 car_lab/sim.py · predict.py · route.py · drive.py와 STUDY.md(제어 주기 평균 7.19 Hz).
"""
import kit
from kit import INK, INK2, MUTE, TINT

WHITE = '#FFFDF9'
S, B, H, P, N = 'sage', 'blue', 'honey', 'plum', 'stone'
MS, SS, TS = 15, 13.5, 18


def rows(main, *subs, ms=MS, ss=SS):
    return [(main, ms, 700, INK)] + [(s, ss, 500, INK2) for s in subs]


def run(ax, x, y, w, h, runs, tint, solid=True):
    """한 줄 상자 — 이름(굵게)과 설명(보통)"""
    edge, _, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=8, fc=fill if solid else WHITE, ec=edge, lw=1.3, z=3)
    kit.say(ax, x + w / 2, y + h / 2 + max(r[1] for r in runs) * .36, runs, ha='center', z=6)


def frame(ax, x, y, w, h, title, tint, sub=None, ts=TS, ss=SS):
    kit.module(ax, x, y, w, h, '', tint)
    tw = kit.text(ax, x + 18, y + 14 + ts, title, ts, 700, INK)
    if sub:
        kit.text(ax, x + 18 + tw + 10, y + 14 + ts, sub, ss, 500, MUTE)


def arch_wide():
    W, Hh = 1100, 538
    fig, ax = kit.canvas(W, Hh)
    r1, r2, r3, mh = 16, 174, 332, 142                  # 세 줄의 위 끝 · 모듈 높이
    off, bh = 52, 74                                    # 모듈 위 끝 → 상자, 상자 높이
    c1, c2, c3 = (r + off + bh / 2 for r in (r1, r2, r3))

    # AirSim — 줄마다 한 상자
    frame(ax, 16, r1, 206, r3 + mh - r1, 'AirSim', S, 'AirSimNH')
    ax_, aw = 34, 170
    kit.block(ax, ax_, r1 + off, aw, bh, rows('앞 카메라 깊이', 'simGetImages'), S)
    kit.block(ax, ax_, r2 + off, aw, bh, rows('차량 자세 · 속도', 'getCarState'), S)
    kit.block(ax, ax_, r3 + off, aw, bh, rows('차량', '조향 · 가속 · 제동'), S)

    # 인지 · 경로 — 상자 셋씩
    mx, mw = 262, 402
    ix, bw, g = mx + 18, 108, 21
    xs = [ix + i * (bw + g) for i in range(3)]
    frame(ax, mx, r1, mw, mh, '인지', B, '깊이 점 → 움직이는 물체와 정지 칸')
    for x, r in zip(xs, (rows('깊이 투영', '노면 위', '0.22–2.6 m'), rows('격자 묶기', '0.5 m 칸', '2점 이상'),
                         rows('물체 추적', '속도 추정', '정지 1.7초 기억'))):
        kit.block(ax, x, r1 + off, bw, bh, r, B)
    frame(ax, mx, r2, mw, mh, '경로', H, 'neighborhood.json · 500.1 m 폐곡선')
    for x, r in zip(xs, (rows('위치 찾기', '경로 위 거리', '옆 벗어남'), rows('앞길 곡률', '앞 15 m까지', '방향 변화'),
                         rows('목표 속도', '코너 감속', '상한 8.2 m/s'))):
        kit.block(ax, x, r2 + off, bw, bh, r, H)
    for c in (c1, c2):
        kit.arrow(ax, [(ax_ + aw, c), (xs[0], c)])
        kit.arrow(ax, [(xs[0] + bw, c), (xs[1], c)])
        kit.arrow(ax, [(xs[1] + bw, c), (xs[2], c)])

    # 예측 · 선택
    px, pw = 702, 382
    frame(ax, px, r1, pw, r2 + mh - r1, '예측 · 선택', P, '3초 앞 · 0.2초 간격')
    qx, qw = px + 18, pw - 36
    cw, cg = 106, 14
    qs = [qx + i * (cw + cg) for i in range(3)]
    for x, r in zip(qs, (rows('왼쪽', '옆 −1.85 m', '4.0 m/s 이하'), rows('중앙', '기준 경로', '목표 속도'),
                         rows('오른쪽', '옆 +1.85 m', '4.0 m/s 이하'))):
        kit.block(ax, x, r1 + off, cw, bh, r, P, solid=False)
    ty, th = 162, 34
    run(ax, qx, ty, qw, th, [('경로마다 충돌 시간(TTC)', MS, 700, INK), ('  계산', SS, 500, INK2)], P)
    for x in qs:
        kit.arrow(ax, [(x + cw / 2, r1 + off + bh), (x + cw / 2, ty)])
    kit.block(ax, qx, r2 + off, qw, bh, rows('길 고르기', '그대로 주행 · 왼쪽 우회 · 오른쪽 우회', '양보(목표 0) · 긴급제동'), P)
    kit.arrow(ax, [(qx + qw / 2, ty + th), (qx + qw / 2, r2 + off)])
    kit.arrow(ax, [(xs[2] + bw, c1), (qs[0], c1)])
    kit.arrow(ax, [(xs[2] + bw, c2), (qx, c2)])

    # 제어 — 오른쪽에서 왼쪽으로
    frame(ax, mx, r3, W - 16 - mx, mh, '제어', H, 'route.py · drive.py')
    lx, lw_, lh = 500, 566, 33
    ya, yb = r3 + off, r3 + off + bh - lh
    run(ax, lx, ya, lw_, lh, [('Pure Pursuit 조향', MS, 700, INK), ('  앞 2.7 + 0.46 v m 지점 · 고른 옆 이동 폭 반영', SS, 500, INK2)], H)
    run(ax, lx, yb, lw_, lh, [('속도 PI', MS, 700, INK), ('  목표와 실제 속도의 차이 · 가속 0–0.78 · 제동 0–1.0', SS, 500, INK2)], H)
    kit.block(ax, ix, r3 + off, 170, bh, rows('차량 명령', 'setCarControls', '실측 평균 7.19 Hz'), H, solid=False)
    for y in (ya, yb):
        kit.arrow(ax, [(lx, y + lh / 2), (ix + 170, y + lh / 2)])
    kit.arrow(ax, [(ix, c3), (ax_ + aw, c3)])
    kit.arrow(ax, [(qx + qw / 2, r2 + off + bh), (qx + qw / 2, r3)])

    # 바탕 — 기록 · 안전 정지
    edge, bg, _ = TINT[N]
    y0, h0 = 488, 40
    kit.rbox(ax, 16, y0, W - 32, h0, r=10, fc=bg, ec=edge, lw=1.3, z=1)
    b = y0 + h0 / 2 + MS * .36
    kit.say(ax, 34, b, [('기록', MS, 700, INK), ('  telemetry.csv(제어 주기마다) · report.json', SS, 500, INK2)])
    kit.say(ax, W - 34, b, [('정지 조건', MS, 700, INK), ('  경로에서 2.6 m 초과 · 충돌 · 오래된 센서 값', SS, 500, INK2)], ha='right')
    return fig


def arch_phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, R = 8, 326                                       # 오른쪽에 길 둘을 비운다 — 물체 추적 → 예측(안쪽) · 차량 명령 → AirSim(바깥쪽)
    ix, iw = L + 14, R - L - 28
    in_, out = 337, 351
    r3 = lambda m, s: rows(m, s, ms=ms, ss=ss)
    Hh = 662
    fig, ax = kit.canvas(W, Hh)
    fr = lambda y, h, t, tint, sub: frame(ax, L, y, R - L, h, t, tint, sub, ts=ts, ss=ss)
    w3, g3 = (iw - 16) / 3, 8
    x3 = [ix + i * (w3 + g3) for i in range(3)]
    wh, gh = (iw - 12) / 2, 12

    # AirSim
    a0 = 4
    fr(a0, 92, 'AirSim', S, 'AirSimNH 주택가')
    kit.block(ax, ix, a0 + 40, wh, 42, r3('앞 카메라 깊이', 'simGetImages'), S)
    kit.block(ax, ix + wh + gh, a0 + 40, wh, 42, r3('자세 · 속도', 'getCarState'), S)
    # 인지
    b0 = a0 + 92 + 16
    fr(b0, 92, '인지', B, None)
    kit.text(ax, ix + iw, b0 + 14 + ts, '깊이 점 → 물체와 정지 칸', ss, 500, MUTE, ha='right')
    for x, r in zip(x3, (r3('깊이 투영', '노면 제외'), r3('격자 묶기', '0.5 m 칸'), r3('물체 추적', '1.7초 기억'))):
        kit.block(ax, x, b0 + 40, w3, 42, r, B)
    for i in (0, 1):
        kit.arrow(ax, [(x3[i] + w3, b0 + 61), (x3[i + 1], b0 + 61)], head=6)
    kit.arrow(ax, [(x3[0] + w3 - 16, a0 + 82), (x3[0] + w3 - 16, b0 + 40)], head=7)
    # 경로
    c0 = b0 + 92 + 16
    fr(c0, 78, '경로', H, '500.1 m 폐곡선 · 지금 위치에서 앞 15 m')
    run(ax, ix, c0 + 40, iw, 28, [('목표 속도', ms, 700, INK), ('  코너 감속 · 상한 8.2 m/s', ss, 500, INK2)], H)
    # 예측 · 선택
    d0 = c0 + 78 + 16
    fr(d0, 158, '예측 · 선택', P, '3초 앞 · 0.2초 간격')
    for x, r in zip(x3, (r3('왼쪽', '−1.85 m'), r3('중앙', '기준 경로'), r3('오른쪽', '+1.85 m'))):
        kit.block(ax, x, d0 + 40, w3, 42, r, P, solid=False)
        kit.arrow(ax, [(x + w3 / 2, d0 + 82), (x + w3 / 2, d0 + 98)], head=6)
    kit.block(ax, ix, d0 + 98, iw, 50, r3('충돌 시간(TTC)으로 길 고르기', '주행 · 좌우 우회 · 양보 · 긴급제동'), P)
    kit.arrow(ax, [(ix + iw / 2, c0 + 68), (ix + iw / 2, d0)], head=7)
    # 추적 → 예측
    kit.arrow(ax, [(ix + iw, b0 + 61), (in_, b0 + 61), (in_, d0 + 61), (ix + iw, d0 + 61)], head=7)
    # 제어
    e0 = d0 + 158 + 16
    fr(e0, 112, '제어', H, 'setCarControls · 평균 7.19 Hz')
    run(ax, ix, e0 + 40, iw, 28, [('Pure Pursuit 조향', ms, 700, INK), ('  앞 2.7 + 0.46 v m', ss, 500, INK2)], H)
    run(ax, ix, e0 + 74, iw, 28, [('속도 PI', ms, 700, INK), ('  가속 0–0.78 · 제동 0–1.0', ss, 500, INK2)], H)
    kit.arrow(ax, [(ix + iw / 2, d0 + 148), (ix + iw / 2, e0)], head=7)
    # 차량 명령 → AirSim
    ye = e0 + 71
    kit.arrow(ax, [(R, ye), (out, ye), (out, a0 + 61), (R, a0 + 61)], head=7)
    # 바탕
    edge, bg, _ = TINT[N]
    f0 = e0 + 112 + 10
    kit.rbox(ax, L, f0, R - L, 48, r=8, fc=bg, ec=edge, lw=1.2, z=1)
    kit.lines(ax, (L + R) / 2, f0 + 24, [('기록 telemetry.csv · report.json', ss, 600, INK), ('2.6 m 이탈 · 충돌 · 오래된 센서 값이면 정지', ss, 500, INK2)], lh=1.45)
    return fig


def build():
    kit.save(arch_wide(), 'airsim-car-lab-arch.svg')
    kit.save(arch_phone(), 'airsim-car-lab-arch-sm.svg')
