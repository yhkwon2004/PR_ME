"""전방 카메라 요각 추정(yaw-optical-flow) — 시스템 구조도.

  yaw-optical-flow-arch.svg / -arch-sm.svg  03 구조도: 왼쪽 RGB 두 프레임 + 촬영 시각 → 새 영상인지 확인 →
                                            (새 영상) 밀집 경로 · 희소 경로 → 0.40 : 0.60 결합 → 요각 · 방향,
                                            (같은 시각) 직전 값 × 0.9 · 최대 두 프레임 → 그 뒤 보류.

사실의 근거(airsim-yaw-experiment-data 커밋 4622ff9): fast_rnd.py fast_stream · neural_benchmark.py FastFlow/FastFlowNet ·
sparse_yaw.py Tracker/TrackNet/planar_fit · data/neural-final/selection.json(α 0.6, 문턱 0.50) · README 표.
"""
import kit
from kit import INK, INK2, MUTE

S, Hn, B, P, N = 'sage', 'honey', 'blue', 'plum', 'stone'


def two(a, b=None, ms=15, ss=13):
    return [(a, ms, 600, INK)] + ([(x, ss, 500, INK2) for x in ([b] if isinstance(b, str) else b or [])])


def label(ax, x, y, s, size=13, ha='center'):
    kit.text(ax, x, y, s, size, 600, INK2, ha=ha)


def arch_wide():
    W, H = 1100, 536
    fig, ax = kit.canvas(W, H)
    # 입력
    kit.module(ax, 16, 16, 186, 504, '입력', S)
    kit.block(ax, 32, 66, 154, 92, two('전방 카메라 영상', ['왼쪽 RGB → 흑백', '256×144 px']), S)
    kit.block(ax, 32, 176, 154, 74, two('촬영 시각', 'AirSim 응답 시각'), S)
    kit.block(ax, 32, 302, 154, 92, two('새 영상인가', ['지금 시각 >', '마지막 시각']), S, solid=False)
    kit.arrow(ax, [(109, 250), (109, 302)])
    kit.lines(ax, 109, 458, [('지나간 프레임 수', 13, 500, INK2), ('gap도 함께 셈', 13, 500, INK2)])

    # 밀집 경로
    x0, w0 = 272, 566
    kit.module(ax, x0, 16, w0, 150, '밀집 경로', B, sub='파라미터 6,203개')
    bw, g = 158, 28
    xs = [x0 + 18 + i * (bw + g) for i in range(3)]
    for x, a, b in zip(xs, ('DIS 광류', '소형 CNN', 'GRU'), (['ULTRAFAST 설정', '32×18로 줄임'], ['광류 · 절댓값 4채널', '6 → 8채널'], ['상태 12개', '빠진 프레임이면 비움'])):
        kit.block(ax, x, 64, bw, 84, two(a, b), B)
    for i in (0, 1):
        kit.arrow(ax, [(xs[i] + bw, 106), (xs[i + 1], 106)])
    # 희소 경로
    kit.module(ax, x0, 182, w0, 150, '희소 경로', Hn, sub='파라미터 482개')
    for x, a, b in zip(xs, ('LK 추적점', '점별 가중치', '평면 운동식'), (['최대 120점', '왕복 오차 < 2.5 px'], ['작은 신경망', '0.05 ~ 1'], ['가중 최소제곱 3회', '+ 학습 잔차'])):
        kit.block(ax, x, 230, bw, 84, two(a, b), Hn)
    for i in (0, 1):
        kit.arrow(ax, [(xs[i] + bw, 272), (xs[i + 1], 272)])
    # 보류
    kit.module(ax, x0, 370, w0, 150, '같은 영상이 다시 온 경우', N)
    kit.block(ax, xs[0], 418, 251, 84, two('직전 값 × 0.9', ['프레임이 지날 때마다 한 번 더 곱함', '최대 두 프레임']), N)
    kit.block(ax, xs[2] - 65, 418, 223, 84, two('보류', ['세 번째 프레임부터 답하지 않음', '평가에서 2° 비용']), N)
    kit.arrow(ax, [(xs[0] + 251, 460), (xs[2] - 65, 460)])

    # 결합 · 출력
    rx, rw = 884, 200
    kit.module(ax, rx, 16, rw, 316, '결합', P, sub='α = 0.60')
    kit.block(ax, rx + 18, 64, rw - 36, 84, two('밀집 0.40', ['희소가 보류되면', '밀집만 사용']), P)
    kit.block(ax, rx + 18, 230, rw - 36, 84, two('희소 0.60', ['gap으로 나눠', '프레임당 각도로']), P)
    kit.lines(ax, rx + rw / 2, 189, [('더하기', 15, 700, INK)])
    kit.arrow(ax, [(rx + rw / 2, 148), (rx + rw / 2, 174)], head=8)
    kit.arrow(ax, [(rx + rw / 2, 230), (rx + rw / 2, 204)], head=8)
    kit.module(ax, rx, 370, rw, 150, '출력', S)
    kit.block(ax, rx + 18, 418, rw - 36, 84, two('프레임당 요각 [°]', ['방향: ±0.50° 문턱', '좌 · 없음 · 우']), S)

    # 잇는 화살표
    lane = (202 + x0) / 2
    kit.arrow(ax, [(186, 330), (lane, 330), (lane, 106), (xs[0], 106)])
    kit.arrow(ax, [(lane, 272), (xs[0], 272)])
    kit.arrow(ax, [(186, 372), (lane, 372), (lane, 460), (xs[0], 460)])
    kit.tag(ax, lane, 214, '예', size=13)
    kit.tag(ax, lane, 416, '아니오', size=13)
    kit.arrow(ax, [(xs[2] + bw, 106), (rx + 18, 106)])
    kit.arrow(ax, [(xs[2] + bw, 272), (rx + 18, 272)])
    kit.arrow(ax, [(rx + rw / 2 + 34, 184), (rx + rw - 9, 184), (rx + rw - 9, 351), (rx + rw / 2, 351), (rx + rw / 2, 418)])
    kit.arrow(ax, [(xs[2] + bw, 460), (rx + 18, 460)])
    return fig


def arch_phone():
    W, H = 360, 812
    fig, ax = kit.canvas(W, H)
    ms, ss = 14, 12.5
    L, w = 34, 292
    ix, iw = L + 14, w - 28
    t = lambda a, b=None: two(a, b, ms, ss)
    kit.module(ax, L, 4, w, 138, '입력', S, size=16)
    bw = (iw - 10) / 2
    kit.block(ax, ix, 42, bw, 44, t('왼쪽 RGB', '256×144 px'), S)
    kit.block(ax, ix + bw + 10, 42, bw, 44, t('촬영 시각', 'AirSim 응답'), S)
    kit.block(ax, ix, 94, iw, 36, [('새 영상인가 · 지금 시각 > 마지막 시각', ms - .5, 600, INK)], S, solid=False)
    # 밀집
    kit.module(ax, L, 176, w, 150, '밀집 경로', B, size=16, sub='파라미터 6,203개')
    kit.block(ax, ix, 214, iw, 40, [('DIS 광류', ms, 600, INK), ('32×18로 줄임 · 4채널', ss, 500, INK2)], B)
    kit.block(ax, ix, 272, bw - 4, 42, t('소형 CNN', '6 → 8채널'), B)
    kit.block(ax, ix + bw + 14, 272, bw - 4, 42, t('GRU', '상태 12개'), B)
    kit.arrow(ax, [(ix + bw / 2, 254), (ix + bw / 2, 272)], head=7)
    kit.arrow(ax, [(ix + bw - 4, 293), (ix + bw + 14, 293)], head=7)
    # 희소
    kit.module(ax, L, 340, w, 150, '희소 경로', Hn, size=16, sub='파라미터 482개')
    kit.block(ax, ix, 378, iw, 40, t('LK 추적점', '최대 120점 · 왕복 오차 < 2.5 px'), Hn)
    kit.block(ax, ix, 436, bw - 4, 42, t('점별 가중치', '작은 신경망'), Hn)
    kit.block(ax, ix + bw + 14, 436, bw - 4, 42, t('평면 운동식', '최소제곱 + 잔차'), Hn)
    kit.arrow(ax, [(ix + bw / 2, 418), (ix + bw / 2, 436)], head=7)
    kit.arrow(ax, [(ix + bw - 4, 457), (ix + bw + 14, 457)], head=7)
    # 결합
    kit.module(ax, L, 520, w, 86, '결합', P, size=16, sub='α = 0.60')
    kit.block(ax, ix, 556, iw, 38, [('0.40 × 밀집 + 0.60 × 희소', ms, 700, INK)], P)
    # 보류
    kit.module(ax, L, 620, w, 86, '같은 영상이 다시 온 경우', N, size=16)
    kit.block(ax, ix, 656, iw, 38, [('직전 값 × 0.9, 최대 두 프레임 → 보류', ms - .5, 600, INK)], N)
    # 출력
    kit.module(ax, L, 724, w, 84, '출력', S, size=16)
    kit.block(ax, ix, 758, iw, 40, t('프레임당 요각 [°]', '방향은 ±0.50° 문턱'), S)
    # 길: 왼쪽 = 새 영상(예), 바깥 오른쪽 = 같은 시각(아니오)
    kit.arrow(ax, [(110, 130), (110, 159), (16, 159), (16, 234), (ix, 234)], head=7)
    kit.arrow(ax, [(16, 234), (16, 398), (ix, 398)], head=7)
    kit.tag(ax, 72, 159, '예', size=12)
    kit.arrow(ax, [(250, 130), (250, 159), (349, 159), (349, 675), (ix + iw, 675)], head=7)
    kit.tag(ax, 298, 159, '아니오', size=12)
    kit.arrow(ax, [(ix + iw, 293), (337, 293), (337, 540), (290, 540), (290, 556)], head=7)
    kit.arrow(ax, [(ix + iw - 62, 478), (ix + iw - 62, 505), (150, 505), (150, 556)], head=7)
    kit.arrow(ax, [(ix, 575), (16, 575), (16, 778), (ix, 778)], head=7)
    kit.arrow(ax, [(180, 694), (180, 758)], head=7)
    return fig


def build():
    kit.save(arch_wide(), 'yaw-optical-flow-arch.svg')
    kit.save(arch_phone(), 'yaw-optical-flow-arch-sm.svg')
