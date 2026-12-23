"""Walker E 보행 강화학습 환경(walker-e-locomotion) — 시스템 구조도.

  walker-e-locomotion-arch.svg / -arch-sm.svg  03 구조도: UBTECH URDF → USD 변환 → 로봇 설정(이득 · 기본 자세) →
                                               환경(관측 · 행동 · 보상 · 종료) ⇄ PPO(RSL-RL) → 재생.

사실의 근거(isaac-sim-_2026_test1 커밋 d141543): scripts/*.ps1 · assets/walker_e.py · tasks/locomotion/{rough,flat}_env_cfg.py ·
mdp.py · agents/rsl_rl_ppo_cfg.py · README. 제어 주기 0.02 s는 Isaac Lab v3.0.0 기본값. 학습 결과는 저장소에 기록이 없어 그리지 않는다.
"""
import kit
from kit import INK, INK2, MUTE

S, Hn, B, P, N = 'sage', 'honey', 'blue', 'plum', 'stone'


def two(a, b=None, ms=15, ss=13):
    return [(a, ms, 600, INK)] + ([(x, ss, 500, INK2) for x in ([b] if isinstance(b, str) else b or [])])


def arch_wide():
    W, H = 1100, 536
    fig, ax = kit.canvas(W, H)
    # 로봇 준비
    kit.module(ax, 16, 16, 212, 504, '로봇 준비', S)
    bx, bw = 34, 176
    kit.block(ax, bx, 66, bw, 84, two('UBTECH 공식 URDF', ['설치할 때 내려받음', '저장소에 넣지 않음']), S)
    kit.block(ax, bx, 186, bw, 84, two('USD 변환', ['고정 관절 합치기', '이득은 0으로 비움']), S)
    kit.block(ax, bx, 306, bw, 194, two('로봇 설정', ['생성 높이 0.9 m', '살짝 앉은 기본 자세', '관절 그룹별 kp · kd', '토크 · 속도 한계', '자기 충돌 끔']), S)
    kit.arrow(ax, [(bx + bw / 2, 150), (bx + bw / 2, 186)])
    kit.arrow(ax, [(bx + bw / 2, 270), (bx + bw / 2, 306)])
    # 환경
    ex, ew = 276, 520
    kit.module(ax, ex, 16, ew, 384, '보행 환경', B, sub='Isaac Lab 3.0 · PhysX')
    ix, iw = ex + 18, ew - 36
    hw = (iw - 24) / 2
    c2 = ix + hw + 24
    kit.block(ax, ix, 66, hw, 92, two('속도 명령', ['전진 0 ~ 1 m/s', '회전 −1 ~ 1 rad/s']), B)
    kit.block(ax, c2, 66, hw, 92, two('지형', ['WalkerE-Velocity-Flat 평지', 'WalkerE-Velocity-Rough 거친 지형']), B)
    kit.block(ax, ix, 178, iw, 62, two('관절 위치 목표 = 기본 자세 + 0.25 × 행동', '제어 스텝 0.02 s · PD 구동이 목표를 따라감'), B)
    kit.block(ax, c2, 260, hw, 122, two('보상', ['속도 추종 +1.0 · 생존 +0.5', '한 발씩 들기 · 미끄러짐', '기울기 · 관절 벗어남', '넘어짐 −200']), Hn)
    kit.block(ax, ix, 260, hw, 122, two('종료', ['발이 아닌 링크 접촉', '골반이 발밑 땅에서 0.6 m 아래', '기울기 1 rad 초과', '시간 끝']), Hn)
    kit.arrow(ax, [(ix + hw, 321), (c2, 321)])
    # 학습
    px, pw = 860, 224
    kit.module(ax, px, 16, pw, 384, '학습', P, sub='RSL-RL')
    kit.block(ax, px + 18, 66, pw - 36, 92, two('정책 · 가치 신경망', ['거침 512-256-128', '평지 256-128-128']), P)
    kit.block(ax, px + 18, 178, pw - 36, 122, two('PPO', ['24스텝씩 모아 갱신', '5에폭 · 4미니배치', 'clip 0.2 · 엔트로피 0.005', '목표 KL 0.01']), P)
    kit.block(ax, px + 18, 320, pw - 36, 62, two('반복 상한', '평지 1500 · 거침 3000'), P)
    kit.arrow(ax, [(px + pw / 2, 178), (px + pw / 2, 158)])
    # 점검
    kit.module(ax, ex, 416, px + pw - ex, 104, '실행 스크립트', N)
    sw = (px + pw - ex - 36 - 24 * 3) / 4
    for k, (a, b) in enumerate((('diagnose_stand.py', '행동 0으로 서 있기 점검'), ('train.ps1', '학습 · 이어 하기'), ('play.ps1', '체크포인트 재생'), ('install.ps1', '설치를 한 번에'))):
        kit.block(ax, ix + k * (sw + 24), 456, sw, 50, two(a, b, 14, 12.5), N)
    # 잇는 화살표
    kit.arrow(ax, [(bx + bw, 390), (252, 390), (252, 209), (ix, 209)])
    kit.arrow(ax, [(px + 18, 112), (828, 112), (828, 209), (ix + iw, 209)])
    kit.arrow(ax, [(c2 + hw, 321), (828, 321), (828, 239), (px + 18, 239)])
    kit.tag(ax, 828, 162, '행동', size=13)
    kit.tag(ax, 828, 282, '보상', size=13)
    return fig


def arch_phone():
    W, H = 360, 830
    fig, ax = kit.canvas(W, H)
    ms, ss = 14, 12.5
    L, w = 22, 300
    ix, iw = L + 14, w - 28
    t = lambda a, *b: two(a, list(b), ms, ss)
    bw = (iw - 20) / 2
    c2 = ix + bw + 20
    kit.module(ax, L, 4, w, 164, '로봇 준비', S, size=16)
    kit.block(ax, ix, 42, bw, 46, t('UBTECH URDF', '설치 때 내려받음'), S)
    kit.block(ax, c2, 42, bw, 46, t('USD 변환', '고정 관절 합치기'), S)
    kit.block(ax, ix, 106, iw, 48, t('로봇 설정', '생성 0.9 m · 기본 자세 · kp · kd'), S)
    kit.arrow(ax, [(ix + bw, 65), (c2, 65)], head=7)
    kit.arrow(ax, [(c2 + bw / 2, 88), (c2 + bw / 2, 106)], head=7)
    # 환경
    kit.module(ax, L, 190, w, 330, '보행 환경', B, size=16, sub='Isaac Lab 3.0')
    kit.block(ax, ix, 228, iw, 48, t('관절 목표 = 기본 자세 + 0.25 × 행동', '제어 스텝 0.02 s · PD 구동'), B)
    kit.block(ax, ix, 288, bw, 64, t('속도 명령', '전진 0 ~ 1 m/s', '회전 ±1 rad/s'), B)
    kit.block(ax, c2, 288, bw, 64, t('지형', 'Flat 평지', 'Rough 거친 지형'), B)
    kit.block(ax, ix, 364, iw, 64, t('종료', '발이 아닌 링크 접촉 · 기울기 1 rad 초과', '골반이 발밑 땅에서 0.6 m 아래'), Hn)
    kit.block(ax, ix, 444, iw, 64, t('보상', '속도 추종 +1.0 · 생존 +0.5', '넘어짐 −200 · 자세 벌점'), Hn)
    kit.arrow(ax, [(250, 154), (250, 228)], head=7)
    kit.arrow(ax, [(180, 428), (180, 444)], head=7)
    # 학습
    kit.module(ax, L, 546, w, 166, '학습', P, size=16, sub='RSL-RL')
    kit.block(ax, ix, 584, iw, 64, t('PPO', '24스텝씩 · 5에폭 · 4미니배치', 'clip 0.2 · 엔트로피 0.005'), P)
    kit.block(ax, ix, 664, iw, 36, [('정책 · 가치 신경망 (3층)', ms, 600, INK)], P)
    kit.arrow(ax, [(180, 648), (180, 664)], head=7)
    kit.arrow(ax, [(180, 508), (180, 584)], head=7)
    kit.arrow(ax, [(ix + iw, 682), (341, 682), (341, 252), (ix + iw, 252)], head=7)
    kit.tag(ax, 334, 532, '행동', size=12)
    # 스크립트
    kit.module(ax, L, 730, w, 96, '실행 스크립트', N, size=16)
    kit.lines(ax, 172, 788, [('diagnose_stand.py  서 있기 점검', 13, 600, INK), ('train.ps1 · play.ps1  학습 · 재생', 13, 600, INK)], lh=1.6)
    return fig


def build():
    kit.save(arch_wide(), 'walker-e-locomotion-arch.svg')
    kit.save(arch_phone(), 'walker-e-locomotion-arch-sm.svg')
