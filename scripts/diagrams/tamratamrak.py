"""탐라탐락(tamratamrak) — 관광 데이터 · GPS · 미션이 이어지는 흐름.

  tamratamrak-arch.svg / -arch-sm.svg
      관광지 순위(제주관광빅데이터플랫폼) · 저장한 응답 → 서버(관광지 고르기 · 로그인과 저장)
      → 화면(첫 설정 → 지도 → 도착 판정 → 미션 → 도감) / 휴대폰 센서(GPS → 도착 판정, 걸음 수)

사실의 근거(yhkwon2004/tamratamrak b4217f8): README, src/app/api/tourist-spots/route.ts(4초 제한 · 스냅샷), src/lib/tourist-spots.ts,
src/lib/session.ts · user-db.ts, src/hooks/use-step-counter.ts, 첫 커밋 40aec82의 src/app/page.tsx(도착 판정 1331–1371줄 · 미션 689–700줄).
"""
import kit
from kit import INK, INK2, MUTE, TINT

MS, SS = 15, 13.5
DASH = (0, (4, 3))


def box(ax, x, y, w, h, main, subs=(), tint='sage', solid=True, ms=MS, ss=SS):
    kit.block(ax, x, y, w, h, [(main, ms, 700, INK)] + [(s, ss, 500, INK2) for s in subs], tint, solid=solid)
    return (x, y, w, h)


def arch_wide():
    W, H = 1096, 548
    fig, ax = kit.canvas(W, H)
    honey, plum, blue = TINT['honey'][0], TINT['plum'][0], TINT['blue'][0]
    # 왼쪽 위: 바깥 자료
    kit.module(ax, 10, 10, 226, 306, '관광 데이터', 'honey')
    s1 = box(ax, 26, 54, 194, 92, '관광지 순위', ['제주관광빅데이터', '플랫폼 공개 응답'], 'honey', False)
    s2 = box(ax, 26, 206, 194, 92, '저장한 응답', ['10곳 · 2026.08.07', '응답이 없을 때만'], 'honey', False)
    # 가운데 위: 서버
    kit.module(ax, 292, 10, 230, 306, '서버', 'blue')
    v1 = box(ax, 308, 54, 198, 92, '관광지 고르기', ['반경 안 · 점수 높은 4곳', '가까운 순서로 잇기'], 'blue')
    v2 = box(ax, 308, 206, 198, 92, '로그인 · 저장', ['서명한 쿠키 30일', 'SQLite 진행 기록'], 'blue', False)
    # 왼쪽 아래: 휴대폰 센서
    kit.module(ax, 10, 352, 512, 186, '휴대폰 센서', 'plum')
    g1 = box(ax, 26, 398, 232, 120, '걸음 수', ['웹: 흔들림의 크기', '안드로이드: Health Connect', '또는 기기 걸음 센서'], 'plum', False)
    g2 = box(ax, 274, 398, 232, 120, 'GPS', ['도착 버튼을 누른 순간', '위치와 오차(m)'], 'plum')
    # 오른쪽: 화면
    kit.module(ax, 580, 10, 506, 528, '화면', 'sage')
    a = box(ax, 598, 54, 220, 92, '첫 설정', ['시작 위치 · 반경', '이야기 테마'], 'sage', False)
    b = box(ax, 848, 54, 220, 92, '지도', ['추천 길 · 사용자 루트', 'Google 또는 OpenStreetMap'], 'sage', False)
    c = box(ax, 598, 236, 220, 112, '도착 판정', ['거리 ≤ 반경이면 해금', '반경: 150 m와 GPS 오차', '가운데 큰 값'], 'sage')
    d = box(ax, 848, 236, 220, 112, '미션', ['퀴즈는 답이 맞아야 완료', '사진 · 위치는 버튼으로 완료'], 'sage')
    e = box(ax, 598, 434, 470, 84, '도감 · 보물방', ['보물 8종 · 챕터 2개 · 끝낸 장소는 한 번만 셈'], 'sage', False)

    y1 = 100
    kit.arrow(ax, [(220, y1), (308, y1)], color=honey)
    kit.arrow(ax, [(220, 252), (264, 252), (264, 124), (308, 124)], color=honey, ls=DASH)
    kit.arrow(ax, [(506, y1), (598, y1)], color=blue, both=True)
    kit.arrow(ax, [(818, y1), (848, y1)])
    kit.arrow(ax, [(506, 252), (580, 252)], color=blue, both=True)
    kit.arrow(ax, [(958, 146), (958, 191), (708, 191), (708, 236)])
    kit.text(ax, 833, 183, '장소로 이동', SS, 600, INK2, ha='center')
    kit.arrow(ax, [(506, 458), (551, 458), (551, 292), (598, 292)], color=plum)
    kit.arrow(ax, [(818, 292), (848, 292)])
    kit.arrow(ax, [(958, 348), (958, 434)])
    kit.text(ax, 970, 396, '보물', SS, 600, INK2)
    kit.save(fig, 'tamratamrak-arch.svg')


def arch_small():
    W, H = 360, 986
    fig, ax = kit.canvas(W, H)
    honey, plum, blue = TINT['honey'][0], TINT['plum'][0], TINT['blue'][0]
    X, IW, HW = 22, 316, 151
    cl, cr = X + HW / 2, X + HW + 14 + HW / 2
    kit.module(ax, 6, 6, 348, 132, '관광 데이터', 'honey')
    box(ax, X, 48, HW, 74, '관광지 순위', ['제주관광빅데이터', '플랫폼'], 'honey', False)
    box(ax, X + HW + 14, 48, HW, 74, '저장한 응답', ['10곳', '응답이 없을 때만'], 'honey', False)
    kit.arrow(ax, [(cl, 122), (cl, 216)], color=honey)
    kit.arrow(ax, [(cr, 122), (cr, 156), (cl + 30, 156), (cl + 30, 216)], color=honey, ls=DASH)

    kit.module(ax, 6, 174, 348, 134, '서버', 'blue')
    box(ax, X, 216, HW, 76, '관광지 고르기', ['반경 안 · 4곳', '가까운 순서'], 'blue')
    box(ax, X + HW + 14, 216, HW, 76, '로그인 · 저장', ['서명한 쿠키', 'SQLite 기록'], 'blue', False)
    kit.arrow(ax, [(cl, 292), (cl, 384)], color=blue, both=True)
    kit.arrow(ax, [(cr, 292), (cr, 342)], color=blue, both=True)

    kit.module(ax, 6, 342, 348, 446, '화면', 'sage')
    box(ax, X, 384, HW, 76, '첫 설정', ['위치 · 반경', '테마'], 'sage', False)
    box(ax, X + HW + 14, 384, HW, 76, '지도', ['추천 길', '사용자 루트'], 'sage', False)
    kit.arrow(ax, [(X + HW, 422), (X + HW + 14, 422)], head=7)
    kit.arrow(ax, [(cr, 460), (cr, 500)])
    kit.text(ax, cr - 10, 485, '장소로 이동', SS, 600, INK2, ha='right')
    box(ax, X, 500, IW, 74, '도착 판정', ['거리 ≤ 반경이면 해금', '반경: 150 m와 GPS 오차 중 큰 값'], 'sage')
    kit.arrow(ax, [(180, 574), (180, 604)])
    box(ax, X, 604, IW, 74, '미션', ['퀴즈는 답이 맞아야 완료', '사진 · 위치는 버튼으로 완료'], 'sage')
    kit.arrow(ax, [(180, 678), (180, 716)])
    kit.text(ax, 192, 702, '보물', SS, 600, INK2)
    box(ax, X, 716, IW, 56, '도감 · 보물방', ['보물 8종 · 챕터 2개'], 'sage', False)

    kit.module(ax, 6, 826, 348, 154, '휴대폰 센서', 'plum')
    box(ax, X, 868, HW, 94, '걸음 수', ['웹 흔들림 크기', 'Health Connect', '걸음 센서'], 'plum', False)
    box(ax, X + HW + 14, 868, HW, 94, 'GPS', ['도착 버튼을 누른', '순간의 위치와 오차'], 'plum')
    kit.arrow(ax, [(cr, 868), (cr, 807), (346, 807), (346, 537), (X + IW, 537)], color=plum, head=7)
    kit.save(fig, 'tamratamrak-arch-sm.svg')


def build():
    arch_wide()
    arch_small()
