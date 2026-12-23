"""오프라인 Excel R&D 보조 에이전트(excel-rnd-agent) — 읽기 · 찾기 · 초안 · 검증의 경계.

  excel-rnd-agent-arch.svg / -arch-sm.svg
      추가 기능(질문 · 선택 범위 · 읽기 전용 어댑터 · 작업창) → 핵심 엔진(질문 계획 · 검색 · 초안 검사 · 검증) ↔ 모델 자리(규칙 대역, 로컬 LLM은 미연결)

사실의 근거(yhkwon2004/excel-rnd-agent 2c3895a): docs/architecture.md, src/AgentCore/{QuestionPlanner,Retrieval,Agent,Verification}.cs,
src/ExcelAddIn/{ExcelSelectionAdapter,AgentTaskPaneControl}.cs, README.md(실제 로컬 모델은 구현 전).
"""
import kit
from kit import INK, INK2, MUTE, TINT

MS, SS = 15, 13.5
STATES = ['SUPPORTED', 'COMPUTED', 'PARTIAL', 'CONFLICT', 'NOT_FOUND', 'STALE']


def box(ax, x, y, w, h, main, subs=(), tint='sage', solid=True, ms=MS, ss=SS):
    kit.block(ax, x, y, w, h, [(main, ms, 700, INK)] + [(s, ss, 500, INK2) for s in subs], tint, solid=solid)
    return (x, y, w, h)


def mid(b):
    return b[1] + b[3] / 2


def arch_wide():
    W, H = 1096, 548
    fig, ax = kit.canvas(W, H)
    kit.module(ax, 10, 10, 250, 528, '엑셀 추가 기능', 'honey', sub='Excel-DNA')
    l1 = box(ax, 28, 56, 214, 64, '질문', ['정확도의 월 · 기준값 · 평균'], 'honey', False)
    l2 = box(ax, 28, 160, 214, 72, '선택 범위 고정', ['연속 범위 하나 · 1만 셀까지'], 'honey', False)
    l3 = box(ax, 28, 268, 214, 92, '읽기 전용 어댑터', ['값 · 수식 · 표시 형식', '셀마다 SHA-256'], 'honey', False)
    l4 = box(ax, 28, 436, 214, 86, '작업창', ['상태가 붙은 주장 · 그래프', '근거 이동 · 재검증'], 'honey', False)

    kit.module(ax, 330, 10, 430, 528, '핵심 엔진', 'sage', sub='엑셀 · 네트워크 참조 없음')
    m1 = box(ax, 348, 56, 190, 64, '질문 계획', ['검색 조건으로'], 'sage')
    m2 = box(ax, 348, 160, 190, 72, '검색', ['맞는 행마다 근거 ID'], 'sage')
    m3 = box(ax, 556, 276, 186, 76, '초안 검사', ['없는 근거 ID 거부'], 'sage')
    m4 = box(ax, 348, 436, 394, 86, '검증', ['해시 비교 → 값 비교 · 집계 다시 계산', '상태는 모델이 아니라 코드가 정함'], 'sage')

    kit.module(ax, 836, 10, 250, 238, '모델 자리', 'plum')
    r0 = box(ax, 854, 56, 214, 68, '로컬 LLM', ['아직 연결하지 않음'], 'plum', False)
    r1 = box(ax, 854, 150, 214, 82, '규칙 대역', ['근거만 받아 주장 작성', 'deterministic-fake:v1'], 'plum')
    kit.module(ax, 836, 400, 250, 138, '검증 상태', 'blue')
    for k, s in enumerate(STATES):
        kit.tag(ax, 898 + 126 * (k % 2), 454 + 30 * (k // 2), s, 12, fc=TINT['blue'][0])

    kit.arrow(ax, [(l1[0] + l1[2], mid(l1)), (m1[0], mid(l1))])
    kit.arrow(ax, [(135, l2[1] + l2[3]), (135, l3[1])])
    kit.arrow(ax, [(242, 298), (295, 298), (295, mid(m2)), (m2[0], mid(m2))])
    kit.arrow(ax, [(443, m1[1] + m1[3]), (443, m2[1])])
    kit.arrow(ax, [(m2[0] + m2[2], mid(m2)), (r1[0], mid(m2))])
    kit.text(ax, 647, mid(m2) - 10, '근거 행', SS, 600, INK2, ha='center')
    kit.arrow(ax, [(961, r1[1] + r1[3]), (961, mid(m3)), (m3[0] + m3[2], mid(m3))])
    kit.text(ax, 865, mid(m3) - 10, '주장 초안', SS, 600, INK2, ha='center')
    kit.arrow(ax, [(649, m3[1] + m3[3]), (649, m4[1])])
    kit.arrow(ax, [(242, 338), (443, 338), (443, m4[1])], ls=(0, (4, 3)))
    kit.text(ax, 346, 328, '재검증 때 지금 셀', SS, 600, INK2)
    kit.arrow(ax, [(m4[0], mid(m4)), (l4[0] + l4[2], mid(m4))])
    kit.arrow(ax, [(m4[0] + m4[2], mid(m4)), (836, mid(m4))], color=TINT['blue'][0])
    kit.save(fig, 'excel-rnd-agent-arch.svg')


def arch_small():
    W, H = 360, 966
    fig, ax = kit.canvas(W, H)
    X, IW, HW = 22, 316, 151
    R = X + HW + 14
    cl, cr = X + HW / 2, R + HW / 2
    gx = 150  # 모듈 이름을 비켜 내려가는 길
    kit.module(ax, 6, 6, 348, 208, '엑셀 추가 기능', 'honey', sub='Excel-DNA')
    box(ax, X, 48, HW, 62, '질문', ['월 · 기준값 · 평균'], 'honey', False)
    box(ax, R, 48, HW, 62, '선택 범위', ['1만 셀까지'], 'honey', False)
    box(ax, R, 134, HW, 66, '읽기 전용 어댑터', ['셀마다 SHA-256'], 'honey', False)
    kit.arrow(ax, [(cr, 110), (cr, 134)])

    kit.module(ax, 6, 250, 348, 170, '핵심 엔진', 'sage', sub='찾기')
    box(ax, X, 292, IW, 46, '질문 계획', [], 'sage')
    box(ax, X, 360, IW, 48, '검색 — 맞는 행마다 근거 ID', [], 'sage')
    kit.arrow(ax, [(gx, 110), (gx, 292)])
    kit.arrow(ax, [(gx, 338), (gx, 360)])
    # 어댑터의 스냅샷은 질문 계획을 지나지 않고 검색으로 — 상자 오른쪽 바깥 길
    kit.arrow(ax, [(cr, 200), (cr, 232), (346, 232), (346, 384), (338, 384)])

    kit.module(ax, 6, 456, 348, 118, '모델 자리', 'plum')
    box(ax, X, 496, HW, 64, '규칙 대역', ['지금 쓰는 답변기'], 'plum')
    box(ax, R, 496, HW, 64, '로컬 LLM', ['아직 연결 안 함'], 'plum', False)
    kit.arrow(ax, [(gx, 408), (gx, 496)])
    kit.text(ax, gx + 12, 443, '근거 행', SS, 600, INK2)

    kit.module(ax, 6, 610, 348, 186, '핵심 엔진', 'sage', sub='검증')
    box(ax, X, 652, IW, 46, '초안 검사 — 없는 근거 ID 거부', [], 'sage')
    box(ax, X, 720, IW, 64, '검증', ['해시 비교 → 값 비교 · 다시 계산'], 'sage')
    kit.arrow(ax, [(gx, 560), (gx, 652)])
    kit.text(ax, gx + 12, 598, '주장 초안', SS, 600, INK2)
    kit.arrow(ax, [(180, 698), (180, 720)])

    kit.module(ax, 6, 832, 348, 128, '작업창', 'honey', sub='상태가 붙은 주장')
    kit.arrow(ax, [(180, 784), (180, 832)])
    for k, s in enumerate(STATES):
        kit.tag(ax, 66 + 114 * (k % 3), 892 + 34 * (k // 3), s, 12, fc=TINT['blue'][0])
    kit.save(fig, 'excel-rnd-agent-arch-sm.svg')


def build():
    arch_wide()
    arch_small()
