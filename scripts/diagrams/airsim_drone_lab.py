"""AirSim 드론 모방 학습 비행(airsim-drone-lab) — 시스템 구조도.

  airsim-drone-lab-arch.svg / -arch-sm.svg  데이터 수집(전문가 규칙 → 전문가 비행 10회 → 127프레임) → 모방 학습(정책 신경망 · 손실 · best.pt),
                                            비행 루프(관측 → 목표 위치 → 정책 → 근거리 가드 → 속도 · 요 명령 → 다시 관측), 바탕은 초기 실행 결과와 한계.

근거: 저장소 airsim_drone(커밋 79a36fb)의 drone_lab/flight.py · policy.py · sim.py와 README.md(AirSim 초기 실행 결과).
정책 가중치 수 40,910은 policy.py의 층 크기로 센 값. 학습에 걸린 시간 · 검증 오차 값 · 처음 모델의 도착 횟수는 기록이 없어 그리지 않는다.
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
    W, Hh = 1100, 506
    fig, ax = kit.canvas(W, Hh)
    bh = 74

    # 윗줄 — 데이터 수집 · 모방 학습
    t0, th = 16, 142
    by = t0 + 52
    bc = by + bh / 2
    frame(ax, 16, t0, 524, th, '데이터 수집', H, 'pilot-03 · 비행 경로 단위로 나눔')
    frame(ax, 560, t0, 524, th, '모방 학습', P, 'policy.py · 기본 24에폭')
    bw, g = 148, 22
    xa = [34 + i * (bw + g) for i in range(3)]
    xb = [578 + i * (bw + g) for i in range(3)]
    for x, r in zip(xa, (rows('전문가 규칙', '목표 방향 · 거리', '앞이 막히면 감속'), rows('전문가 비행 10회', '학습 7회', '검증 3회'),
                         rows('127프레임', '학습 89', '검증 38'))):
        kit.block(ax, x, by, bw, bh, r, H)
    for x, r in zip(xb, (rows('정책 신경망', 'RGB + 목표 위치', '가중치 40,910개'), rows('손실', '명령 차이', '+ 0.15 × 깊이 차이'),
                         rows('best.pt', '검증 오차가', '가장 작은 에폭'))):
        kit.block(ax, x, by, bw, bh, r, P, solid=r[0][0] != 'best.pt')
    chain = xa + xb
    for a, b in zip(chain, chain[1:]):
        kit.arrow(ax, [(a + bw, bc), (b, bc)])

    # 아랫줄 — 비행 루프 · AirSim
    r0, rh = 188, 252
    y = r0 + 52
    c = y + bh / 2
    frame(ax, 16, r0, 804, rh, '비행 루프', B, '한 걸음 0.24초')
    w2, g2 = 172, 26
    xs = [34 + i * (w2 + g2) for i in range(4)]
    for x, r in zip(xs, (rows('관측', 'RGB · 깊이', '자세 · 충돌 여부'), rows('목표 위치', '기체 좌표 앞 · 오른쪽', '0.85 m 안이면 다음 지점'),
                         rows('학습한 정책', '기본 제어량', '+ 제한된 보정'), rows('근거리 가드', '1.45 m 안이면 막음', '속도 · 각속도 한계'))):
        kit.block(ax, x, y, w2, bh, r, B)
    for a, b in zip(xs, xs[1:]):
        kit.arrow(ax, [(a + w2, c), (b, c)])
    # best.pt → 정책(두 줄 사이로)
    mid, cx = (t0 + th + r0) / 2, xs[2] + w2 / 2
    kit.arrow(ax, [(xb[2] + bw / 2, by + bh), (xb[2] + bw / 2, mid), (cx, mid), (cx, y)])
    # 깊이 → 가드(아래로 돌아서)
    dy = y + bh + 26
    kit.arrow(ax, [(xs[0] + 116, y + bh), (xs[0] + 116, dy), (xs[3] + w2 / 2, dy), (xs[3] + w2 / 2, y + bh)])
    kit.text(ax, (xs[1] + xs[2] + w2) / 2, dy + 22, '깊이 세 구간(왼쪽 · 앞 · 오른쪽)은 가드가 직접 씁니다', SS, 600, INK2, ha='center')
    # AirSim
    frame(ax, 840, r0, 244, rh, 'AirSim', S, 'AirSimNH')
    vx, vw = 858, 208
    kit.block(ax, vx, y, vw, bh, rows('속도 · 요 각속도 명령', 'moveByVelocityZ', '고도 약 5 m 유지'), S)
    ly = r0 + rh - 46
    kit.block(ax, vx, ly - 6, vw, 36, rows('드론'), S)
    lc = ly + 12
    kit.arrow(ax, [(xs[3] + w2, c), (vx, c)])
    kit.arrow(ax, [(vx + vw / 2, y + bh), (vx + vw / 2, ly - 6)])
    kit.arrow(ax, [(vx, lc), (xs[0] + 50, lc), (xs[0] + 50, y + bh)])
    kit.text(ax, (xs[1] + xs[2] + w2) / 2, lc - 9, '움직인 뒤 다음 화면을 다시 관측', SS, 600, INK2, ha='center')

    # 바탕 — 결과 · 한계
    edge, bg, _ = TINT[N]
    y0, h0 = 456, 40
    kit.rbox(ax, 16, y0, W - 32, h0, r=10, fc=bg, ec=edge, lw=1.3, z=1)
    b = y0 + h0 / 2 + MS * .36
    kit.say(ax, 34, b, [('초기 실행', MS, 700, INK), ('  단일 목표 3개 · 경유점 3개 모두 도착, 충돌 기록 0건', SS, 500, INK2)])
    kit.say(ax, W - 34, b, [('한계', MS, 700, INK), ('  같은 지도 · 같은 출발지에서만 확인', SS, 500, INK2)], ha='right')
    return fig


def arch_phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, R = 8, 332
    ix, iw = L + 14, R - L - 28
    out = 348                                            # 오른쪽 길 — 드론 → 관측
    r_ = lambda m, *s: rows(m, *s, ms=ms, ss=ss)
    Hh = 640
    fig, ax = kit.canvas(W, Hh)
    fr = lambda y, h, t, tint, sub: frame(ax, L, y, R - L, h, t, tint, sub, ts=ts, ss=ss)
    g3 = 12
    w3 = (iw - 2 * g3) / 3
    x3 = [ix + i * (w3 + g3) for i in range(3)]

    a0 = 4
    fr(a0, 92, '데이터 수집', H, 'pilot-03')
    for x, r in zip(x3, (r_('전문가 규칙', '방향 · 거리'), r_('비행 10회', '학습 7 · 검증 3'), r_('127프레임', '89 · 38'))):
        kit.block(ax, x, a0 + 40, w3, 42, r, H)
    b0 = a0 + 92 + 16
    fr(b0, 92, '모방 학습', P, None)
    kit.text(ax, x3[2] + w3 / 2 - 14, b0 + 14 + ts, '가중치 40,910개', ss, 500, MUTE, ha='right')
    for x, r in zip(x3, (r_('best.pt', '검증 오차 최소'), r_('손실', '명령 + 깊이'), r_('정책 신경망', 'RGB + 목표'))):
        kit.block(ax, x, b0 + 40, w3, 42, r, P, solid=r[0][0] != 'best.pt')
    for i in (0, 1):
        kit.arrow(ax, [(x3[i] + w3, a0 + 61), (x3[i + 1], a0 + 61)], head=6)
        kit.arrow(ax, [(x3[2 - i], b0 + 61), (x3[1 - i] + w3, b0 + 61)], head=6)
    kit.arrow(ax, [(x3[2] + w3 / 2, a0 + 82), (x3[2] + w3 / 2, b0 + 40)], head=7)

    c0 = b0 + 92 + 16
    fr(c0, 212, '비행 루프', B, None)
    kit.text(ax, ix + iw, c0 + 14 + ts, '한 걸음 0.24초', ss, 500, MUTE, ha='right')
    ys = [c0 + 40 + i * 43 for i in range(4)]
    bx, bw, bh = ix + 26, iw - 26, 32                     # 왼쪽은 best.pt → 정책 길
    for y, r in zip(ys, ([('관측', ms, 700, INK), ('  RGB · 깊이 · 자세', ss, 500, INK2)],
                         [('목표 위치', ms, 700, INK), ('  기체 좌표 · 도착 0.85 m', ss, 500, INK2)],
                         [('학습한 정책', ms, 700, INK), ('  기본 제어량 + 보정', ss, 500, INK2)],
                         [('근거리 가드', ms, 700, INK), ('  깊이 1.45 m · 속도 한계', ss, 500, INK2)])):
        run(ax, bx, y, bw, bh, r, B)
    for a, b in zip(ys, ys[1:]):
        kit.arrow(ax, [(bx + bw / 2, a + bh), (bx + bw / 2, b)], head=6)
    lx = ix + 9
    kit.arrow(ax, [(lx, b0 + 82), (lx, c0 + 8)], head=7) if False else None
    kit.arrow(ax, [(lx, b0 + 82), (lx, c0 + 14), (lx - 0, ys[2] + bh / 2), (bx, ys[2] + bh / 2)], head=7) if False else None
    d0 = c0 + 212 + 16
    fr(d0, 82, 'AirSim', S, 'AirSimNH 주택가')
    run(ax, ix, d0 + 40, iw, 32, [('속도 · 요 각속도 명령', ms, 700, INK), ('  고도 약 5 m', ss, 500, INK2)], S)
    kit.arrow(ax, [(bx + bw / 2, ys[3] + bh), (bx + bw / 2, d0)], head=7)
    kit.arrow(ax, [(R, d0 + 56), (out, d0 + 56), (out, ys[0] + bh / 2), (bx + bw, ys[0] + bh / 2)], head=7)
    e0 = d0 + 82 + 10
    edge, bg, _ = TINT[N]
    kit.rbox(ax, L, e0, R - L, 66, r=8, fc=bg, ec=edge, lw=1.2, z=1)
    kit.lines(ax, (L + R) / 2, e0 + 33, [('초기 실행  목표 3개 · 경유점 3개 모두 도착', ss, 600, INK), ('충돌 기록 0건', ss, 500, INK2),
                                         ('같은 지도 · 같은 출발지에서만 확인', ss, 600, INK2)], lh=1.42)
    # best.pt → 정책: 이름 글자 왼쪽 바깥으로 내려간다
    kit.arrow(ax, [(ix + 4, b0 + 82), (ix + 4, c0 + 8)], head=7) if False else None
    return fig, e0 + 66


def build():
    kit.save(arch_wide(), 'airsim-drone-lab-arch.svg')
    fig, end = arch_phone()
    print('end', end)
    kit.save(fig, 'airsim-drone-lab-arch-sm.svg')
