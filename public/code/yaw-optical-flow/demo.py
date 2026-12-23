"""저장소 원본(src/)의 함수를 그대로 불러 실행하는 확인용 파일.

  python3 -I demo.py

src/ 의 .py는 https://github.com/yhkwon2004/airsim-yaw-experiment-data (커밋 4622ff9)에서 한 글자도 고치지 않고
옮긴 사본이다. 여기서 부르는 함수는 NumPy만 쓰므로, 불러올 때만 필요한 torch · cv2 자리에 빈 모듈을 끼운다.
광류 계산과 신경망 추론은 돌리지 않는다 — 그 자리에는 저장소에 기록된 값을 넣는다.

  planar    합성 대응점(audit_geometry.synth()와 같은 규칙 · 난수 씨앗) → audit_geometry.fit()
  fuse      기록된 두 경로의 각도(recorded_clip.csv) → fast_rnd.fast_stream()
  interval  기록된 최종 예측(recorded_yaw.csv) → benchmark.metrics() · neural_benchmark.interval_rows()

recorded_*.csv는 저장소 data/neural-final/predictions.csv에서 필요한 열만 뽑은 것이다(recorded_yaw.csv는 소수 5자리).
"""
import csv
import sys
import types
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True      # src/ 옆에 __pycache__를 남기지 않는다
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'src'))


# ── torch · cv2 자리의 빈 모듈(불러오기용) ─────────────────────────────────────────────
torch, nn, cv2 = types.ModuleType('torch'), types.ModuleType('torch.nn'), types.ModuleType('cv2')
nn.Module = object
torch.nn = nn
torch.from_numpy = lambda a: a
torch.inference_mode = lambda: (lambda f: f)
cv2.TERM_CRITERIA_COUNT, cv2.TERM_CRITERIA_EPS = 1, 2
sys.modules.update({'torch': torch, 'torch.nn': nn, 'cv2': cv2})

import audit_geometry  # noqa: E402
import benchmark  # noqa: E402
import fast_rnd  # noqa: E402
import neural_benchmark  # noqa: E402
from sparse_yaw import Observation  # noqa: E402


def planar():
    """audit_geometry.synth()가 만드는 대응점을 같은 순서로 만들어 fit()에 넣는다(균일 가중치)."""
    rng = np.random.default_rng(1337)
    # 이름: 요각[°], 횡이동 tx, 수직 ty, 전진 tz, pitch, roll, 이상점 비율 — synth()의 cases 앞 네 가지
    cases = {'forward_turn': (1.25, .08, 0., -.24, '전진 회전'), 'low_forward_turn': (1.25, .08, 0., -.001, '전진 거의 없음'),
             'pure_yaw': (1.25, 0., 0., 0., '순수 회전'), 'pure_lateral': (0., .17, 0., 0., '순수 횡이동')}
    print('합성 대응점 120개 × 40회 · 균일 가중치 · 평균 |각도 오차| [°]')
    print(' yaw    tx   |tz|     0px  0.25px     1px  rank(0px)')
    for angle, tx, ty, tz, label in cases.values():
        cells, rank = [], set()
        for noise in (0., .25, 1.):
            err = []
            for trial in range(40):
                yaw = -angle if trial % 2 else angle
                xy = np.c_[rng.uniform(-.65, .65, 120), rng.choice([-1, 1], 120) * rng.uniform(.08, .45, 120)]
                P = np.c_[xy, np.ones(120)] * rng.uniform(2, 15, (120, 1))
                Q = P @ audit_geometry.rotation(yaw).T + [tx, ty, tz]
                p = xy + rng.normal(0, noise / 128, xy.shape)
                q = Q[:, :2] / Q[:, 2, None] + rng.normal(0, noise / 128, xy.shape)
                r = q[:, 1] / p[:, 1]
                rows = np.c_[p, q[:, 0] - r * p[:, 0], 1 - r, r]
                got = audit_geometry.fit(rows, np.ones(120))
                limit = np.degrees(.14)                      # planar_fit()의 자르기 ±0.14 rad
                err.append(abs(np.clip(got['angle'], -limit, limit) - yaw))
                if noise == 0:
                    rank.add(got['rank'])
            cells.append(np.mean(err))
        print(f'{angle:4.2f}  {tx:4.2f}  {abs(tz):5.3f}  ' + '  '.join(f'{c:6.3f}' for c in cells) + f'   {min(rank)}  {label}')


class Recorded:
    """fast_stream()이 부르는 광류 · 추적 · 신경망 자리 — 프레임마다 기록된 각도를 돌려준다."""

    def __init__(self, clip):
        self.clip, self.now = clip, None

    # DISOpticalFlow 자리: 새 영상이 몇 번째 프레임인지만 적어 둔다
    def __call__(self, before, image):
        self.now = int(image[0, 0])
        return 0., np.zeros((4, 18, 32), np.float32)

    def spatial(self, x):
        return types.SimpleNamespace(unsqueeze=lambda _: None)

    def memory(self, x, hidden):
        return None, None

    def out(self, _):
        return types.SimpleNamespace(item=lambda: float(self.clip[self.now]['fast_gru']))

    def gray(self, image):
        return image

    def extract(self, before, image):
        return None, None, None

    def sparse(self, tracks, name, net):
        """learned_residual 기록은 프레임당 각도이므로 gap을 곱해 추적 구간 전체 각도로 되돌린다."""
        row = self.clip[self.now]
        return Observation(float(row['learned_residual']) * int(row['gap']), 8)


def fuse():
    with (HERE / 'recorded_clip.csv').open(encoding='utf-8') as f:
        rows = {int(r['frame']): r for r in csv.DictReader(f)}
    # 원본 sequences()로 'hold'(중복 촬영 시각) 입력을 만든다 — 영상 대신 프레임 번호를 담은 1×1 배열
    episode = {'rows': [{'episode': 's20_yaw_left', 'left_time_ns': 1000 * k} for k in range(24)],
               'images': [(np.full((1, 1), k), None) for k in range(24)]}
    source = neural_benchmark.sequences(episode, 'hold')
    rec = Recorded(rows)
    fast_rnd.FastFlow, fast_rnd.Tracker, fast_rnd.prediction = (lambda: rec), (lambda: rec), rec.sparse
    value, log, _ = fast_rnd.fast_stream(source, rec, sparse=True, alpha=.6)
    print('기록된 두 경로 각도 [°] · s20_yaw_left · hold 조건 · α = 0.60')
    print(' i    true     DIS  sparse   fused  gap  source')
    show = lambda s: f'{float(s):+7.3f}' if s else '      –'
    for k in range(8, 15):
        r, fresh = rows[k], log[k - 1][3] == 'observation'
        a, b = (show(r['fast_gru']), show(r['learned_residual'])) if fresh else ('      –', '      –')
        v = f'{value[k - 1]:+7.3f}' if np.isfinite(value[k - 1]) else '      –'
        print(f'{k:2d} {show(r["true_deg"])} {a} {b} {v}  {log[k - 1][4]:3d}  {log[k - 1][3]}')
    want = np.array([float(rows[k]['fusion'] or 'nan') for k in range(1, 24)])
    same = all(x[3] == rows[k]['source'] for k, x in enumerate(log, 1))
    gap = np.nanmax(abs(value - want))
    print(f'저장소의 fusion 기록과 비교: 23프레임 상태 {"일치" if same else "불일치"} · 최대 차 {gap:g}°')


def interval():
    with (HERE / 'recorded_yaw.csv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    grid = lambda col: np.array([float(r[col] or 'nan') for r in rows]).reshape(-1, 23)
    names = [rows[i]['episode'] for i in range(0, len(rows), 23)]
    episodes = [dict(site=int(n[1:3])) for n in names]
    truth = grid('true_deg')
    y = benchmark.states(truth, .35)
    theta = {'dense_cnn_gru': .35, 'fast_gru': .35, 'fusion': .5}      # selection.json에서 고정한 문턱
    conds = neural_benchmark.CONDITIONS
    groups = {c: {m: [(seq, None) for seq in grid(f'{c}:{m}')] for m in theta} for c in conds}
    score = {(c, m): benchmark.metrics(neural_benchmark.angles(groups, c, m), y, truth, theta[m]) for c in conds for m in theta}
    print('E₂ [°]    Farneback         DIS      fusion   (기록된 예측)')
    for c in conds:
        print(f'{c:8s}' + ''.join(f'{score[c, m]["penalized_mae"]:12.4f}' for m in theta))
    for key, name in (('penalized_mae', 'mean E₂'), ('macro_f1', 'mean F1')):
        print(f'{name:8s}' + ''.join(f'{np.mean([score[c, m][key] for c in conds]):12.4f}' for m in theta))
    for a, label in (('dense_cnn_gru', 'Farneback − fusion'), ('fast_gru', 'DIS − fusion')):
        r = neural_benchmark.interval_rows(groups, episodes, a, 'fusion', theta, y, truth)
        lo, hi = r['mae_ci']
        flo, fhi = r['f1_ci']
        print(f'{label:18s} ΔE₂ {r["mae_delta"]:+.4f}  95% [{lo:+.4f}, {hi:+.4f}]')
        print(f'{"fusion − " + label.split(" ")[0]:18s} ΔF1          95% [{flo:+.4f}, {fhi:+.4f}]')


if __name__ == '__main__':
    print('=== planar ===')
    planar()
    print('=== fuse ===')
    fuse()
    print('=== interval ===')
    interval()
