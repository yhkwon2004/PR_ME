"""골목 장사왕(golmok-tycoon) — 배우기 · 하루 장사 · 마을 경제가 맞물리는 구조.

  golmok-tycoon-arch.svg / -arch-sm.svg
      배우기(레슨 → 노하우 · 건물 짓기) → 하루 장사(정하기 → 손님 나누기 → 판매와 비용 → 점수와 순위 → 다음 날) ← 마을 경제(도매시장 → 텃밭 · 공방 → 식품 공장 ↔ AI 경영진)

사실의 근거(yhkwon2004/edutech_2026 5f0d819): README, src/game/sim.ts(simulateDay · scoreLines), src/game/progress.ts(closeSeason),
src/world/items.ts(시세), src/world/map.ts(BUILDS), src/world/company.ts, src/world/ai.ts · aiClient.ts.
"""
import kit
from kit import INK, INK2, MUTE, TINT

MS, SS = 15, 13.5


def box(ax, x, y, w, h, main, subs=(), tint='sage', solid=True, ms=MS, ss=SS):
    kit.block(ax, x, y, w, h, [(main, ms, 700, INK)] + [(s, ss, 500, INK2) for s in subs], tint, solid=solid)
    return (x, y, w, h)


def arch_wide():
    W, H = 1096, 548
    fig, ax = kit.canvas(W, H)
    honey, blue = TINT['honey'][0], TINT['blue'][0]
    kit.module(ax, 10, 10, 250, 528, '배우기', 'honey')
    box(ax, 26, 56, 218, 96, '분야별 노하우', ['받을 수 있는 손님 · 임대료', '홍보 효과가 달라짐'], 'honey', False)
    box(ax, 26, 224, 218, 108, '3분 레슨 27개', ['카드 읽기 · 퀴즈 3문제', '하트 3개 · 별 · 코인'], 'honey')
    box(ax, 26, 412, 218, 108, '건물 짓기', ['정해진 레슨', '레벨과 돈'], 'honey', False)
    kit.arrow(ax, [(135, 224), (135, 152)], color=honey)
    kit.arrow(ax, [(135, 332), (135, 412)], color=honey)

    kit.module(ax, 318, 10, 446, 410, '하루 장사', 'sage', sub='화면과 떨어진 계산')
    box(ax, 336, 56, 190, 96, '정하기', ['가격 · 준비량 · 홍보', '그날의 상황 카드'], 'sage', False)
    box(ax, 556, 56, 190, 96, '손님 나누기', ['가게 8곳의 매력을', '1.3제곱한 비율대로'], 'sage')
    box(ax, 556, 200, 190, 96, '판매와 비용', ['받을 수 있는 인원 · 재고', '재료비 · 임대료 · 급여'], 'sage')
    box(ax, 336, 200, 190, 96, '점수와 순위', ['이익 40 · 평판 25', '손님 20 · 성장 15'], 'sage')
    box(ax, 336, 340, 410, 64, '7일 시즌', ['3위 안이면 다음 리그로 승급'], 'sage', False)
    kit.arrow(ax, [(526, 104), (556, 104)])
    kit.arrow(ax, [(651, 152), (651, 200)])
    kit.arrow(ax, [(556, 248), (526, 248)])
    kit.arrow(ax, [(431, 200), (431, 152)])
    kit.text(ax, 443, 181, '다음 날', SS, 600, INK2)
    kit.arrow(ax, [(431, 296), (431, 340)])

    kit.module(ax, 824, 10, 262, 528, '마을 경제', 'blue')
    box(ax, 840, 56, 230, 84, '도매시장', ['시세 0.8 ~ 1.25배', '날짜가 같으면 같은 값'], 'blue')
    box(ax, 840, 176, 230, 84, '텃밭 · 공방', ['작물 9종 · 레시피', '재료로 상품 만들기'], 'blue', False)
    box(ax, 840, 296, 230, 84, '식품 공장', ['제품 13종 · 연구 19종', '납품 채널 5가지'], 'blue')
    box(ax, 840, 436, 230, 84, 'AI 경영진', ['부서장 5명 · 게임 행동 실행', '키가 없으면 규칙 조언'], 'blue', False)
    kit.arrow(ax, [(955, 140), (955, 176)], color=blue)
    kit.arrow(ax, [(955, 260), (955, 296)], color=blue)
    kit.arrow(ax, [(955, 380), (955, 436)], color=blue, both=True)
    kit.arrow(ax, [(840, 218), (764, 218)], color=blue)
    kit.text(ax, 794, 208, '상품', SS, 600, blue, ha='center')

    kit.arrow(ax, [(244, 104), (318, 104)], color=honey)
    kit.text(ax, 289, 94, '효과', SS, 600, honey, ha='center')
    kit.arrow(ax, [(244, 466), (824, 466)], color=honey)
    kit.text(ax, 541, 456, '도매시장 · 공방 · 식품 공장이 열림', SS, 600, honey, ha='center')
    kit.text(ax, 541, 512, '기록은 이 기기에만 저장(서버 없음)', SS, 500, MUTE, ha='center')
    kit.save(fig, 'golmok-tycoon-arch.svg')


def arch_small():
    W, H = 360, 946
    fig, ax = kit.canvas(W, H)
    honey, blue = TINT['honey'][0], TINT['blue'][0]
    X, IW, HW = 22, 316, 146
    XR = X + IW - HW
    cl, cr = X + HW / 2, XR + HW / 2
    kit.module(ax, 6, 6, 348, 224, '배우기', 'honey')
    box(ax, X, 48, IW, 62, '3분 레슨 27개', ['카드 읽기 · 퀴즈 3문제 · 하트 3개'], 'honey')
    box(ax, X, 142, HW, 72, '분야별 노하우', ['수용량 · 임대료', '홍보 효과'], 'honey', False)
    box(ax, XR, 142, HW, 72, '건물 짓기', ['정해진 레슨', '레벨과 돈'], 'honey', False)
    kit.arrow(ax, [(cl, 110), (cl, 142)], color=honey)
    kit.arrow(ax, [(cr, 110), (cr, 142)], color=honey)
    kit.arrow(ax, [(cl, 214), (cl, 268)], color=honey)
    kit.text(ax, cl + 12, 253, '효과', SS, 600, honey)

    kit.module(ax, 6, 268, 348, 316, '하루 장사', 'sage')
    box(ax, X, 310, HW, 76, '정하기', ['가격 · 준비량', '홍보 · 상황 카드'], 'sage', False)
    box(ax, XR, 310, HW, 76, '손님 나누기', ['가게 8곳의', '매력 비율대로'], 'sage')
    box(ax, XR, 420, HW, 76, '판매와 비용', ['인원 · 재고', '재료비 · 임대료'], 'sage')
    box(ax, X, 420, HW, 76, '점수와 순위', ['이익 40 · 평판 25', '손님 20 · 성장 15'], 'sage')
    box(ax, X, 524, IW, 46, '7일 시즌 · 3위 안이면 승급', [], 'sage', False)
    kit.arrow(ax, [(X + HW, 348), (XR, 348)])
    kit.arrow(ax, [(cr, 386), (cr, 420)])
    kit.arrow(ax, [(XR, 458), (X + HW, 458)])
    kit.arrow(ax, [(cl, 420), (cl, 386)])
    kit.text(ax, cl + 10, 408, '다음 날', SS, 600, INK2)
    kit.arrow(ax, [(cl, 496), (cl, 524)])

    kit.arrow(ax, [(cl, 622), (cl, 584)], color=blue)
    kit.text(ax, cl + 12, 608, '상품', SS, 600, blue)
    kit.module(ax, 6, 622, 348, 288, '마을 경제', 'blue')
    box(ax, X, 664, IW, 56, '도매시장', ['시세 0.8 ~ 1.25배 · 날짜로 정해짐'], 'blue')
    box(ax, X, 744, IW, 56, '텃밭 · 공방', ['작물 9종 · 재료로 상품 만들기'], 'blue', False)
    box(ax, X, 824, HW, 72, '식품 공장', ['제품 13종', '연구 19종'], 'blue')
    box(ax, XR, 824, HW, 72, 'AI 경영진', ['부서장 5명', '게임 행동 실행'], 'blue', False)
    kit.arrow(ax, [(cl, 720), (cl, 744)], color=blue)
    kit.arrow(ax, [(cl, 800), (cl, 824)], color=blue)
    kit.arrow(ax, [(X + HW, 860), (XR, 860)], color=blue, both=True, head=7)
    kit.arrow(ax, [(338, 178), (346, 178), (346, 692), (338, 692)], color=honey, head=7)
    kit.text(ax, 180, 934, '기록은 이 기기에만 저장(서버 없음)', SS, 500, MUTE, ha='center')
    kit.save(fig, 'golmok-tycoon-arch-sm.svg')


def build():
    arch_wide()
    arch_small()
