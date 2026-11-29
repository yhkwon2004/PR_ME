"""FACTLINE → 리걸 AI 플랫폼 → 학교폭력 증거 전처리 AI(HUSS) — 세 작업이 이어진 계보 그림(세 프로젝트 페이지에 함께 쓴다).

  legal-lineage.svg / -sm.svg  세 단계를 같은 줄(사용자 · 정리 구조 · AI 역할 · 빠진 정보 · 보호 · 검토 · 결과)로 맞춰 놓고,
                               앞 단계에 없던 것을 더한 칸에 ＋ 표시. 위 시간축에 단계 사이의 이음, 아래 띠에 공통 원칙.

사실의 근거:
  FACTLINE  — GitHub README @b13602e(2026-04-30): 'AI does not judge. AI organizes facts.', 다이어리 · 카카오톡 내보내기, 셀프 기록 ·
              행위 단위 타임라인, 부족한 정보 질문, 육하원칙 누락 · 위험 표현 · 모순 점검, 증거 원문 대신 SHA-256 해시,
              '본 자료는 법률 자문이 아닙니다' 고지, 진술서 초안 · 상담 준비 보고서, 1인 개발(briefs.json).
  리걸 AI    — 출품 포스터(사실 파일 다섯 칸 · 법령 데이터베이스, 포스터 이름도 FACTLINE), Notion 기획(육하원칙 구조화 · 3차원 배열
              검토 · 빠진 개요 · 연결 정보 확인 · 입력된 데이터만 · 환각 개입 최소화 · 법률 판단 없음 · 실제 적용에는 법률 전문가
              검토와 개인정보 보호 설계가 필요), 발표 슬라이드(스토킹 · 명예훼손 · 사기), 원광대 보도(법률 상담 준비 · 16팀 중 4위).
  HUSS      — briefs.json · Notion(광주 창업경진대회 출품작을 발전시킨 학생용 플랫폼 · 3차원 배열(인물 × 사건 × 시간) · LLM 라벨링 ·
              포인터 연결 · 생성 없음 · 누락 정보 탐지 · 대학 내 변호사 · 컨소시엄 외부기관 검토 · 비식별 · 50회 테스트 33.7%),
              awards.json(우수상 · 전국 2위).
  리걸 AI가 FACTLINE 웹앱을 시제품으로 썼는지는 기록이 없어 '같은 이름'으로만 잇는다. HUSS의 시작 달은 기록이 없어 수상 달(2026.07)만 쓴다.
"""
import math
from matplotlib.patches import Circle, Polygon
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import kit
from kit import INK, INK2, MUTE, TINT

WHITE = '#FFFDF9'
DASH = (0, (5, 3))
KEYS = ['사용자', '정리 구조', 'AI 역할', '빠진 정보', '보호 · 검토', '결과']
# (이름, 시기 · 형태, 색, 핵심, 칸들) — 칸: (본문, 보조, 새로 더함)
STAGES = [
    ('FACTLINE', '2026.04 · 개인 웹앱 · 1인 개발', 'sage', '원칙 고정', [
        ('문제가 생긴 개인', '다이어리 · 카카오톡 내보내기', False),
        ('행위 단위 타임라인', '셀프 기록 · 시간순 블록', False),
        ('판단 없이 사실만 정리', 'AI does not judge. AI organizes facts.', False),
        ('부족한 정보를 하나씩 질문', '육하원칙 누락 · 위험 표현 · 모순 점검', False),
        ('증거 원문 대신 SHA-256 해시', '‘법률 자문이 아닙니다’ 고지', False),
        ('모바일 우선 웹앱', '진술서 초안 · 상담 준비 보고서', False)]),
    ('리걸 AI 플랫폼', '2026.05 · 비전문가용 증거정리 기획', 'honey', '법률 전용 구조', [
        ('법률 상담을 준비하는 비전문가', '스토킹 · 명예훼손 · 사기', False),
        ('육하원칙 구조화 · 사실 파일 다섯 칸', '법령 데이터베이스 · 3차원 배열 검토', True),
        ('입력된 데이터만으로 정리', '환각 개입 최소화 · 법률 판단 없음', False),
        ('빠진 개요 · 연결 정보 확인', '사용자가 다시 확인하도록 안내', False),
        ('전문가 검토 · 개인정보 보호', '실제 적용 전 과제로 정리', False),
        ('장려상 · 16팀 중 4위', 'GIST-호남권대학 창업아이디어 경진대회', False)]),
    ('학교폭력 증거 전처리 AI', '2026.07 · HUSS AI 경진대회 · 팀 Palette', 'plum', '생성 없는 연결', [
        ('상담 전 학교폭력 피해 학생', '피해 사실 진술 · 증거자료 정보', False),
        ('3차원 배열 · 인물 × 사건 × 시간', 'LLM 라벨링으로 나눈 데이터 저장', True),
        ('포인터 연결 — 생성 없음', '저장된 항목 간 연결만 판단', True),
        ('누락 정보 탐지', '빈 칸은 질문으로 되묻기', True),
        ('대학 내 변호사 · 외부기관 검토', '입력 비식별 · 학습 데이터 비식별화', True),
        ('우수상 · 전국 2위', '50회 테스트 · 작성 · 정리 속도 33.7% 향상', False)]),
]
LINKS = ['같은 이름 FACTLINE으로 법률 증거 플랫폼 기획', '학생용으로 발전 · 3차원 배열 구체화']
PRINCIPLE = ('공통 원칙', '사용자가 준 사실만 정리하고, 법적 판단은 하지 않는다')
# 휴대폰 — 한 줄 본문(14 px)
PHONE = [
    ['문제가 생긴 개인', '행위 단위 타임라인', '판단 없이 사실만 정리', '부족한 정보를 하나씩 질문', '증거 원문 대신 SHA-256 해시', '2026.04 · 1인 개발 웹앱'],
    ['법률 상담을 준비하는 비전문가', '육하원칙 구조화 · 사실 파일 다섯 칸', '입력된 데이터만으로 정리', '빠진 개요 · 연결 정보 확인', '전문가 검토 · 개인정보 보호는 과제',
     '2026.05 · 장려상 · 16팀 중 4위'],
    ['상담 전 학교폭력 피해 학생', '3차원 배열 · 인물 × 사건 × 시간', '포인터 연결 — 생성 없음', '누락 정보 탐지 → 질문', '변호사 · 외부기관 검토 · 비식별',
     '2026.07 · 우수상 · 전국 2위'],
]
PHONE_KEYS = ['사용자', '정리 구조', 'AI 역할', '빠진 정보', '보호 · 검토', '시기 · 결과']


# ── 조각 ────────────────────────────────────────────────────────────────────────────────
def _ext(runs):
    asc = desc = 0
    for t, sz, wt, _ in runs:
        e = TextPath((0, 0), t, size=sz, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[wt])).get_extents()
        asc, desc = max(asc, e.y1), max(desc, -e.y0)
    return asc, desc


def say_c(ax, x, cy, s, size=15, weight=600, color=INK, ha='center', z=6):
    """잉크 위아래 가운데가 cy인 한 줄"""
    a, d = _ext([(s, size, weight, None)])
    return kit.text(ax, x, cy + (a - d) / 2, s, size, weight, color, ha=ha, z=z)


def seg(ax, pts, color=INK2, lw=1.6, ls='-', z=4):
    xs, ys = zip(*pts)
    ax.add_line(Line2D(xs, ys, color=color, lw=lw * kit.PT, ls=ls, zorder=z, solid_capstyle='butt', dash_capstyle='butt'))


def head(ax, p0, p1, color=INK2, size=9, z=4.1):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    bx, by = p1[0] - ux * size, p1[1] - uy * size
    ax.add_patch(Polygon([p1, (bx - uy * size * .45, by + ux * size * .45), (bx + uy * size * .45, by - ux * size * .45)],
                         closed=True, fc=color, ec='none', zorder=z))


def badge(ax, cx, cy, n, color, r=13, size=15):
    ax.add_patch(Circle((cx, cy), r, fc=color, ec='none', zorder=7))
    say_c(ax, cx, cy, str(n), size, 700, WHITE, z=8)


def plus(ax, cx, cy, color, r=8):
    """앞 단계에 없던 것을 더한 칸 표시 — 색 동그라미 안 흰 ＋"""
    ax.add_patch(Circle((cx, cy), r, fc=color, ec='none', zorder=6))
    k = r * .5
    seg(ax, [(cx - k, cy), (cx + k, cy)], color=WHITE, lw=1.6, z=6.5)
    seg(ax, [(cx, cy - k), (cx, cy + k)], color=WHITE, lw=1.6, z=6.5)


def pill(ax, cx, cy, s, size, fc, color=WHITE, pad=12):
    a, d = _ext([(s, size, 600, None)])
    h = a + d + 17
    w = kit.width(s, size, 600) + 2 * pad
    kit.rbox(ax, cx - w / 2, cy - h / 2, w, h, r=h / 2, fc=fc, ec='none', lw=0, z=6)
    say_c(ax, cx, cy, s, size, 600, color, z=7)
    return w, h


# ── 1. 계보(넓은 그림) ────────────────────────────────────────────────────────────────────
def lineage():
    W, H = 1100, 562
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    GX = 108                        # 줄 이름 칸 오른쪽 끝
    X0, CW, CG = 120, 306, 23       # 카드 왼쪽 · 폭 · 사이
    top, card_bot = 60, 490
    hdr = 64                        # 머리(번호 · 이름 · 시기)
    theme_y = top + hdr + 4         # 핵심 알약 줄
    row0, RH, RG = theme_y + 40, 48, 5
    xs = [X0 + i * (CW + CG) for i in range(3)]
    cxs = [x + CW / 2 for x in xs]

    # 위 시간축 — 카드 가운데를 잇는 선 + 이음 글
    ay = 40
    for i, (x, cx) in enumerate(zip(xs, cxs)):
        edge = TINT[STAGES[i][2]][0]
        ax.add_patch(Circle((cx, ay), 6, fc=edge, ec='none', zorder=6))
        seg(ax, [(cx, ay + 6), (cx, top)], color=edge, lw=1.4, z=4)
    for i in range(2):
        a, b = cxs[i] + 6, cxs[i + 1] - 6
        seg(ax, [(a, ay), (b - 2, ay)], color=INK2, lw=1.6, z=4)
        head(ax, (a, ay), (b, ay), color=INK2)
        say_c(ax, (a + b) / 2, ay - 18, LINKS[i], ss, 600, INK2)

    # 줄 이름
    say_c(ax, GX, theme_y + 14, '핵심', 14, 700, INK2, ha='right')
    for r, k in enumerate(KEYS):
        say_c(ax, GX, row0 + r * (RH + RG) + RH / 2, k, 14, 700, INK2, ha='right')

    for i, (name, when, tint, theme, cells) in enumerate(STAGES):
        edge, bg, fill = TINT[tint]
        x = xs[i]
        kit.rbox(ax, x, top, CW, card_bot - top, r=16, fc=bg, ec=edge, lw=1.6, ls=DASH, z=1)
        badge(ax, x + 30, top + 27, i + 1, edge)
        say_c(ax, x + 52, top + 27, name, 18, 700, INK, ha='left')
        say_c(ax, x + 18, top + 52, when, ss, 500, MUTE, ha='left')
        pill(ax, x + CW / 2, theme_y + 14, theme, 14, edge)
        ix, iw = x + 13, CW - 26
        for r, (main, sub, new) in enumerate(cells):
            y = row0 + r * (RH + RG)
            kit.rbox(ax, ix, y, iw, RH, r=8, fc=fill if new else WHITE, ec=edge, lw=1.2 if new else 1.0, z=3)
            tx = ix + 14
            if new:
                plus(ax, ix + 16, y + RH / 2, edge)
                tx = ix + 33
            say_c(ax, tx, y + RH / 2 - 9, main, ms, 700, INK, ha='left')
            say_c(ax, tx, y + RH / 2 + 9, sub, ss, 500, INK2, ha='left')

    # 아래 띠 — 공통 원칙
    by0, by1 = card_bot + 14, H - 16
    kit.rbox(ax, 16, by0, W - 32, by1 - by0, r=14, fc=TINT['stone'][1], ec=TINT['stone'][0], lw=1.4, ls=DASH, z=1)
    cy = (by0 + by1) / 2
    w1 = kit.width(PRINCIPLE[0], 16, 700)
    w2 = kit.width(PRINCIPLE[1], 16, 700)
    lx = W / 2 - (w1 + 16 + w2) / 2
    say_c(ax, lx, cy, PRINCIPLE[0], 16, 700, MUTE, ha='left')
    say_c(ax, lx + w1 + 16, cy, PRINCIPLE[1], 16, 700, INK, ha='left')
    # ＋ 범례 — 띠 오른쪽
    lgx = W - 36
    tw = say_c(ax, lgx, cy, '앞 단계에 더한 것', ss, 600, INK2, ha='right')
    plus(ax, lgx - tw - 16, cy, INK2, r=8)
    return fig


# ── 1-sm. 계보(휴대폰 세로) ───────────────────────────────────────────────────────────────
def lineage_sm():
    W, H = 360, 670
    fig, ax = kit.canvas(W, H)
    ms, ss, ts = 14, 12.5, 16
    MX, MW = 12, 336
    IX, IW = MX + 14, MW - 28
    KX = IX + 66                    # 본문 시작(줄 이름 칸 뒤)
    hdr, RP, pad = 42, 21, 8
    CH = hdr + 6 * RP + pad
    G = 28
    y = 8
    for i, (name, when, tint, theme, cells) in enumerate(STAGES):
        edge, bg, fill = TINT[tint]
        kit.rbox(ax, MX, y, MW, CH, r=14, fc=bg, ec=edge, lw=1.5, ls=DASH, z=1)
        badge(ax, IX + 11, y + 22, i + 1, edge, r=11, size=13)
        say_c(ax, IX + 30, y + 22, name, ts, 700, INK, ha='left')
        pw = kit.width(theme, ss, 600) + 20
        pill(ax, MX + MW - 12 - pw / 2, y + 22, theme, ss, edge, pad=10)
        for r, (k, s) in enumerate(zip(PHONE_KEYS, PHONE[i])):
            cy = y + hdr + r * RP + RP / 2
            say_c(ax, IX, cy, k, ss, 600, MUTE, ha='left')
            new = cells[r][2]
            tx = KX
            if new:
                plus(ax, KX + 7, cy, edge, r=7)
                tx = KX + 20
            say_c(ax, tx, cy, s, ms, 700 if new else 600, INK, ha='left')
        yb = y + CH
        if i < 2:
            ax_x = IX + 20
            kit.arrow(ax, [(ax_x, yb), (ax_x, yb + G)], head=8)
            say_c(ax, ax_x + 12, yb + G / 2, LINKS[i], 13, 600, INK2, ha='left')
            y = yb + G
        else:
            y = yb
    # 공통 원칙 · ＋ 범례
    y5 = y + 10
    kit.rbox(ax, MX, y5, MW, H - 8 - y5, r=14, fc=TINT['stone'][1], ec=TINT['stone'][0], lw=1.3, ls=DASH, z=1)
    say_c(ax, IX, y5 + 19, PRINCIPLE[0], ms, 700, MUTE, ha='left')
    plus(ax, MX + MW - 14 - kit.width('앞 단계에 더한 것', ss, 600) - 16, y5 + 19, INK2, r=7)
    say_c(ax, MX + MW - 14, y5 + 19, '앞 단계에 더한 것', ss, 600, INK2, ha='right')
    say_c(ax, IX, y5 + 41, '사용자가 준 사실만 정리하고, 법적 판단은 하지 않는다', ms, 700, INK, ha='left')
    return fig


def build():
    kit.save(lineage(), 'legal-lineage.svg')
    kit.save(lineage_sm(), 'legal-lineage-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
