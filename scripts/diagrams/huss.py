"""HUSS 학교폭력 증거 전처리 AI(huss-evidence-ai) — 시스템 구조도와 3차원 배열(인물 × 사건 × 시간) + 포인터 그림.

  huss-evidence-ai-arch.svg / -arch-sm.svg    03 구조도: 입력 · 비식별 → LLM 라벨링 · 요소 분리 → 3차원 배열 저장 → 포인터 연결 → 출력
  huss-evidence-ai-array.svg / -array-sm.svg  기술 풀이 3번(3차원 배열 + 포인터 구조): 겹쳐 놓은 2차원 격자로 그린 배열, 칸 · 포인터 · 빈 칸

사실의 근거: briefs.json huss-evidence-ai의 기술 노트(env · pipeline · deep)와 소유자 진술
('배열은 인물 사건 시간축 … llm 라벨링한 데이터에 따라 관계성 명사 동사 등 분리 … 3차원 배열에 저장한뒤
포인터가 관계를 연결할떄 배열에 접근해서 생성없이 꺼내는 방식'). 배열 크기 · 포인터 구현 · 모델명은 기록이 없어 그리지 않는다 —
격자의 칸 수와 번호(1 · 2 · 3, t1 · t2 · t3)는 축을 보여 주기 위한 그림일 뿐이다. 예시 문장은 기술 풀이 4번의 것(‘예시’ 표시).
"""
import math
from matplotlib.patches import Rectangle, Polygon
from matplotlib.lines import Line2D
import kit
from kit import INK, INK2, MUTE, LINE, TINT

PAPER_HI = '#FFFDF9'
SAGE, HONEY, BLUE, PLUM, STONE = (TINT[k] for k in ('sage', 'honey', 'blue', 'plum', 'stone'))
DASH = (0, (5, 3))
S2 = 13.5          # 넓은 구조도의 보조 글 — 916 px 폭에서 11 px 이상


# ---------- small helpers ----------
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


def chip(ax, x, y, w, h, s, tint, size=13, weight=600, solid=True, color=INK, r=6):
    edge, bg, fill = tint
    kit.rbox(ax, x, y, w, h, r=r, fc=fill if solid else PAPER_HI, ec=edge, lw=1.0, z=5)
    kit.text(ax, x + w / 2, y + h / 2 + size * .36, s, size, weight, color, ha='center', z=6)


def chips_row(ax, cx, y, items, tint, size=13, h=30, pad=10, gap=6, weight=600, solid=True):
    """items centred on cx — returns total width"""
    ws = [kit.width(s, size, weight) + 2 * pad for s in items]
    tot = sum(ws) + gap * (len(items) - 1)
    x = cx - tot / 2
    for s, w in zip(items, ws):
        chip(ax, x, y, w, h, s, tint, size, weight, solid)
        x += w + gap
    return tot


def stack(ax, x, y, rows, cols, cw, ch, dx, dy, layers=3, tint=BLUE, marks=None, z=2.0, lw=1.0, guides='tl tr br bl'):
    """3차원 배열 — 같은 크기의 2차원 격자를 깊이(시간) 방향으로 (dx, dy)씩 밀어 겹쳐 그린다(앞 = 0층).
    marks: {(layer, row, col): (face, edge, ls)} 칸 강조. 칸 (layer, row, col)의 왼쪽 위 좌표를 돌려주는 함수를 돌려준다"""
    edge, bg, fill = tint
    marks = marks or {}
    W, H = cols * cw, rows * ch
    if guides:  # 깊이 방향 점선 — 앞층 모서리(tl · tr · br · bl)에서 뒷층 모서리로
        k = layers - 1
        corner = {'tl': (x, y), 'tr': (x + W, y), 'br': (x + W, y + H), 'bl': (x, y + H)}
        for px, py in (corner[g] for g in guides.split()):
            seg(ax, [(px, py), (px + k * dx, py + k * dy)], color=edge, lw=.9, ls=(0, (3, 3)), z=z - .5)
    for L in range(layers - 1, -1, -1):
        ox, oy = x + L * dx, y + L * dy
        zz = z + (layers - L) * .2
        ax.add_patch(Rectangle((ox, oy), W, H, fc=PAPER_HI, ec='none', zorder=zz))
        for r in range(rows):
            for c in range(cols):
                fc, ec, ls = marks.get((L, r, c), (fill if L == 0 else bg, edge, '-'))
                ax.add_patch(Rectangle((ox + c * cw, oy + r * ch), cw, ch, fc=fc, ec='none', zorder=zz + .01))
        for r in range(rows + 1):
            seg(ax, [(ox, oy + r * ch), (ox + W, oy + r * ch)], color=edge, lw=lw, z=zz + .02)
        for c in range(cols + 1):
            seg(ax, [(ox + c * cw, oy), (ox + c * cw, oy + H)], color=edge, lw=lw, z=zz + .02)
        for (l, r, c), (fc, ec, ls) in marks.items():
            if l == L and ec:
                ax.add_patch(Rectangle((ox + c * cw, oy + r * ch), cw, ch, fc='none', ec=ec, lw=2.0 * kit.PT, ls=ls, zorder=zz + .03))
    return lambda L, r, c: (x + L * dx + c * cw, y + L * dy + r * ch)


# ---------- 03 구조도 (wide) ----------
def arch():
    W, H = 1100, 520
    fig, ax = kit.canvas(W, H)
    top, bot = 50, 432          # 모듈 위 · 아래
    flow = 236                  # 모듈 사이 화살표 높이
    # 모듈 가로 배치
    A = (10, 160); B = (204, 230); C = (468, 214); D = (726, 208); E = (968, 122)
    for (x, w), title, tint in ((A, '입력 · 비식별', 'stone'), (B, 'LLM 라벨링 · 요소 분리', 'sage'),
                                (C, '3차원 배열 저장', 'blue'), (D, '포인터 연결', 'plum'), (E, '출력', 'honey')):
        kit.module(ax, x, top, w, bot - top, title, tint)

    # A 입력 · 비식별
    ax0, aw = A[0] + 14, A[1] - 28
    kit.block(ax, ax0, 106, aw, 48, ['피해 사실 진술'], 'stone', solid=False)
    kit.block(ax, ax0, 164, aw, 66, ['증거자료 정보', ('메신저 캡처 · 사진 등', S2, 500, INK2)], 'stone', solid=False)
    kit.arrow(ax, [(A[0] + A[1] / 2, 232), (A[0] + A[1] / 2, 282)], color=INK2)
    kit.block(ax, ax0, 284, aw, 68, ['개인정보 보호', '비식별 처리'], 'stone')

    # B LLM 라벨링 · 요소 분리
    bx0, bw = B[0] + 14, B[1] - 28
    kit.block(ax, bx0, 104, bw, 40, ['형태소 · 문장 구조 분석'], 'sage')
    kit.block(ax, bx0, 152, bw, 40, ['LLM 라벨링'], 'sage')
    kit.arrow(ax, [(B[0] + B[1] / 2, 194), (B[0] + B[1] / 2, 220)], color=INK2)
    kit.rbox(ax, bx0, 222, bw, 74, r=8, fc=PAPER_HI, ec=SAGE[0], lw=1.3, z=3)
    kit.text(ax, B[0] + B[1] / 2, 244, '라벨로 나눈 데이터', S2, 500, INK2, ha='center')
    etc = 8 + kit.width('등', S2, 600)   # 칩 뒤 '등'은 칩이 아닌 글 — 칩 테두리에서 8 px
    tot = chips_row(ax, B[0] + B[1] / 2 - etc / 2, 256, ['관계어', '명사', '동사'], SAGE, size=S2, pad=9, gap=6)
    kit.text(ax, B[0] + B[1] / 2 - etc / 2 + tot / 2 + 8, 256 + 15 + S2 * .36, '등', S2, 600, INK2)
    kit.rbox(ax, bx0, 306, bw, 110, r=8, fc=PAPER_HI, ec=SAGE[0], lw=1.3, z=3)
    kit.text(ax, B[0] + B[1] / 2, 328, '여섯 요소', S2, 500, INK2, ha='center')
    chips_row(ax, B[0] + B[1] / 2, 338, ['시간', '장소', '주체'], SAGE, size=S2, pad=12, gap=6)
    chips_row(ax, B[0] + B[1] / 2, 373, ['행위', '대상', '결과'], SAGE, size=S2, pad=12, gap=6)

    # C 3차원 배열 저장 — 작은 배열 그림 + 축
    cw, ch, ddx, ddy = 32, 23, 20, -16
    sx = C[0] + 64; sy = 152
    stack(ax, sx, sy, 3, 3, cw, ch, ddx, ddy, 3, BLUE, marks={(0, 1, 1): (BLUE[0], None, '-')})
    # 축 이름 — 인물(행) · 사건(열) · 시간(깊이)
    kit.text(ax, sx - 10, sy + 1.5 * ch + 5, '인물', S2, 600, INK2, ha='right')
    kit.text(ax, sx + 1.5 * cw, sy + 3 * ch + 20, '사건', S2, 600, INK2, ha='center')
    kit.text(ax, sx + 2 * ddx - 16, sy + 2 * ddy + 4, '시간', S2, 600, INK2, ha='right')
    kit.text(ax, C[0] + C[1] / 2, 272, '인물 × 사건 × 시간', 15, 700, INK, ha='center')
    kit.rbox(ax, C[0] + 14, 290, C[1] - 28, 126, r=8, fc=PAPER_HI, ec=BLUE[0], lw=1.3, z=3)
    kit.text(ax, C[0] + C[1] / 2, 312, '칸에 저장', S2, 500, INK2, ha='center')
    kit.lines(ax, C[0] + C[1] / 2, 362, ['라벨로 나눈 데이터', ('+', S2, 500, MUTE), 'LLM 대화로 모은 증거'], size=15, weight=600)

    # D 포인터 연결
    dx0, dw = D[0] + 14, D[1] - 28
    kit.block(ax, dx0, 104, dw, 94, [('포인터', 15, 700, INK), '배열 칸에 접근해', '저장된 데이터를 꺼냄'], 'plum')
    kit.tag(ax, D[0] + D[1] / 2, 210, '생성 없음', S2, fc=PLUM[0])
    kit.block(ax, dx0, 232, dw, 84, [('AI 연결 판단', 15, 700, INK), '저장된 항목끼리', '이을지만 판단'], 'plum', solid=False)
    kit.block(ax, dx0, 326, dw, 90, [('접속사 · 시간 표현', 15, 700, INK), ('문장 앞뒤를 잡아', S2, 500, INK2), ('사건 순서로 묶음', S2, 500, INK2)], 'plum', solid=False)

    # E 출력
    ex0, ew = E[0] + 12, E[1] - 24
    kit.block(ax, ex0, 104, ew, 46, ['사건 관계도'], 'honey', solid=False)
    kit.block(ax, ex0, 160, ew, 46, ['타임라인'], 'honey', solid=False)
    kit.block(ax, ex0, 216, ew, 62, ['상담용', '정리 자료'], 'honey', solid=False)
    kit.lines(ax, E[0] + E[1] / 2, 308, ['↑ 저장된 항목과', '연결만으로 구성'], size=S2, weight=500, color=MUTE)
    kit.block(ax, ex0, 348, ew, 68, ['누락 정보', '질문'], 'honey')

    # 모듈 사이 흐름
    gx = (A[0] + A[1] + B[0]) / 2
    kit.arrow(ax, [(ax0 + aw, 318), (gx, 318), (gx, flow), (B[0], flow)], color=INK2)
    for (x0, w0), (x1, _) in ((B, C), (D, E)):
        kit.arrow(ax, [(x0 + w0, flow), (x1, flow)], color=INK2)
    # C ⇄ D: 포인터가 칸에 접근(→) · 저장된 데이터를 꺼냄(←)
    cx1, dx_ = C[0] + C[1], D[0]
    kit.arrow(ax, [(dx_, flow - 14), (cx1, flow - 14)], color=PLUM[0])
    kit.arrow(ax, [(cx1, flow + 14), (dx_, flow + 14)], color=PLUM[0])
    kit.text(ax, (cx1 + dx_) / 2, flow - 28, '접근', S2, 600, PLUM[0], ha='center')
    kit.text(ax, (cx1 + dx_) / 2, flow + 37, '꺼냄', S2, 600, PLUM[0], ha='center')

    # 위: 추적선 — 결과의 모든 항목 → 사용자 입력
    ty = 24
    lab = '결과의 모든 항목이 사용자 입력으로 거슬러 올라감 — 할루시네이션이 끼어들 경로를 막음'
    lw_ = kit.width(lab, 15, 600)
    ax_c, ex_c = A[0] + A[1] / 2, E[0] + E[1] / 2
    mid = (ax_c + ex_c) / 2
    seg(ax, [(ex_c, top), (ex_c, ty), (mid + lw_ / 2 + 12, ty)], color=MUTE, lw=1.4, ls=DASH)
    seg(ax, [(mid - lw_ / 2 - 12, ty), (ax_c, ty), (ax_c, top - 1)], color=MUTE, lw=1.4, ls=DASH)
    head(ax, (ax_c, ty), (ax_c, top), color=MUTE)
    kit.text(ax, mid, ty + 5.5, lab, 15, 600, INK2, ha='center')

    # 아래: 누락 정보 질문 → 사용자에게 되묻기
    by = 470
    lab2 = '빈 칸 · 빠진 증거는 사용자에게 되묻기 — ‘언제였는가 · 캡처가 있는가’'
    lw2 = kit.width(lab2, 15, 600)
    mid2 = (ax_c + ex_c) / 2
    seg(ax, [(ex_c, bot), (ex_c, by), (mid2 + lw2 / 2 + 12, by)], color=HONEY[0], lw=1.6)
    seg(ax, [(mid2 - lw2 / 2 - 12, by), (ax_c, by), (ax_c, bot + 1)], color=HONEY[0], lw=1.6)
    head(ax, (ax_c, by), (ax_c, bot), color=HONEY[0])
    kit.text(ax, mid2, by + 5.5, lab2, 15, 600, INK2, ha='center')
    return fig


# ---------- 03 구조도 (휴대폰 세로) ----------
def arch_sm():
    W, H = 360, 676
    fig, ax = kit.canvas(W, H)
    MX, MW = 24, 312            # 모듈 x · 폭 (왼쪽 12 px · 오른쪽 348 px는 되돌아가는 선 자리)
    IX, IW = MX + 12, MW - 24   # 안쪽
    cx = MX + MW / 2
    GAP = 9

    def mod(y, h, title, tint, sub=None):
        kit.module(ax, MX, y, MW, h, title, tint, size=16)
        if sub:  # 이름 옆 작은 글 — 휴대폰 최소 12.5 px
            kit.text(ax, MX + 18 + kit.width(title, 16, 700) + 10, y + 30, sub, 12.5, 500, MUTE)
        return y + h

    # M1 입력 · 비식별
    y1 = 28
    b1 = mod(y1, 98, '입력 · 비식별', 'stone')
    kit.block(ax, IX, y1 + 40, 132, 50, ['피해 사실 진술', '증거자료 정보'], 'stone', size=14, solid=False)
    kit.arrow(ax, [(IX + 134, y1 + 65), (IX + 154, y1 + 65)], color=INK2, head=8)
    kit.block(ax, IX + 156, y1 + 40, IW - 156, 50, ['개인정보 보호', '비식별 처리'], 'stone', size=14)

    # M2 LLM 라벨링 · 요소 분리
    y2 = b1 + GAP
    kit.arrow(ax, [(cx, b1), (cx, y2)], color=INK2, head=8)
    b2 = mod(y2, 102, 'LLM 라벨링 · 요소 분리', 'sage', sub='형태소 · 문장 구조 분석')
    kit.rbox(ax, IX, y2 + 40, IW, 54, r=8, fc=PAPER_HI, ec=SAGE[0], lw=1.2, z=3)
    for yy, k, v in ((y2 + 62, '라벨', '관계어 · 명사 · 동사 등'), (y2 + 83, '여섯 요소', '시간 · 장소 · 주체 · 행위 · 대상 · 결과')):
        kit.text(ax, IX + 12, yy, k, 12.5, 600, SAGE[0])
        kit.text(ax, IX + 72, yy, v, 14, 600, INK)

    # M3 3차원 배열 저장
    y3 = b2 + GAP
    kit.arrow(ax, [(cx, b2), (cx, y3)], color=INK2, head=8)
    b3 = mod(y3, 110, '3차원 배열 저장', 'blue')
    kit.text(ax, IX, y3 + 56, '인물 × 사건 × 시간', 14, 700, INK)
    kit.text(ax, IX, y3 + 77, '라벨로 나눈 데이터', 12.5, 500, INK2)
    kit.text(ax, IX, y3 + 95, '+ LLM 대화로 모은 증거', 12.5, 500, INK2)
    cw, ch, ddx, ddy = 24, 15, 14, -9
    sx, sy = 222, y3 + 37
    stack(ax, sx, sy, 3, 3, cw, ch, ddx, ddy, 3, BLUE, marks={(0, 1, 1): (BLUE[0], None, '-')})
    kit.text(ax, sx - 8, sy + 1.5 * ch + 4.5, '인물', 12.5, 600, INK2, ha='right')
    kit.text(ax, sx + 1.5 * cw, sy + 3 * ch + 18, '사건', 12.5, 600, INK2, ha='center')
    kit.text(ax, sx + 2 * ddx - 18, sy + 2 * ddy, '시간', 12.5, 600, INK2, ha='right')

    # M4 포인터 연결
    y4 = b3 + 28
    kit.arrow(ax, [(cx - 14, y4), (cx - 14, b3)], color=PLUM[0], head=8)
    kit.arrow(ax, [(cx + 14, b3), (cx + 14, y4)], color=PLUM[0], head=8)
    kit.text(ax, cx - 26, b3 + 14 + 4.5, '접근', 12.5, 600, PLUM[0], ha='right')
    kit.text(ax, cx + 26, b3 + 14 + 4.5, '꺼냄', 12.5, 600, PLUM[0])
    b4 = mod(y4, 138, '포인터 연결', 'plum')
    kit.tag(ax, MX + MW - 16 - kit.width('생성 없음', 12.5, 600) / 2 - 9, y4 + 25, '생성 없음', 12.5, fc=PLUM[0])
    bw = (IW - 6) / 2
    kit.block(ax, IX, y4 + 40, bw, 70, [('포인터', 14, 700, INK), '배열 칸에 접근해', '저장된 데이터를 꺼냄'], 'plum', size=14)
    kit.block(ax, IX + bw + 6, y4 + 40, bw, 70, [('AI 연결 판단', 14, 700, INK), '저장된 항목끼리', '이을지만 판단'], 'plum', size=14, solid=False)
    kit.text(ax, cx, y4 + 128, '접속사 · 시간 표현으로 문장의 앞뒤를 잡음', 12.5, 500, INK2, ha='center')

    # M5 출력
    y5 = b4 + GAP
    kit.arrow(ax, [(cx, b4), (cx, y5)], color=INK2, head=8)
    b5 = mod(y5, 116, '출력', 'honey', sub='할루시네이션이 끼어들 경로를 막음')
    items = ['사건 관계도', '타임라인', '상담용 정리 자료']
    ws = [kit.width(t, 14, 600) + 16 for t in items]
    x = cx - (sum(ws) + 12) / 2
    for t, w in zip(items, ws):
        kit.block(ax, x, y5 + 40, w, 31, [t], 'honey', size=14, solid=False)
        x += w + 6
    nb = (IX, y5 + 77, 120, 31)
    kit.block(ax, *nb, ['누락 정보 질문'], 'honey', size=14)
    kit.text(ax, IX + 132, y5 + 89, '↑ 저장된 항목과', 12.5, 500, MUTE)
    kit.text(ax, IX + 132, y5 + 106, '연결만으로 구성', 12.5, 500, MUTE)

    # 위: 추적선(점선) — 출력 왼쪽 → 왼쪽 길 → 맨 위 글 → 입력 위
    ty = 13
    lab = '결과의 모든 항목이 사용자 입력으로 거슬러 올라감'
    lw_ = kit.width(lab, 13, 600)
    lx = 26
    seg(ax, [(MX, y5 + 58), (12, y5 + 58), (12, ty), (lx - 6, ty)], color=MUTE, lw=1.3, ls=DASH)
    seg(ax, [(lx + lw_ + 6, ty), (318, ty), (318, y1 - 1)], color=MUTE, lw=1.3, ls=DASH)
    head(ax, (318, ty), (318, y1), color=MUTE, size=8)
    kit.text(ax, lx, ty + 4.7, lab, 13, 600, INK2)

    # 아래: 누락 정보 질문 → 사용자에게 되묻기 — 오른쪽 길로 입력까지
    by = b5 + 15
    lab2 = '빈 칸 · 빠진 증거는 사용자에게 되묻기'
    lw2 = kit.width(lab2, 13, 600)
    nx = nb[0] + nb[2] / 2
    seg(ax, [(nx, nb[1] + nb[3]), (nx, by), (nx + 10, by)], color=HONEY[0], lw=1.5)
    kit.text(ax, nx + 16, by + 4.7, lab2, 13, 600, INK2)
    seg(ax, [(nx + 22 + lw2, by), (348, by), (348, y1 + 65), (MX + MW + 1, y1 + 65)], color=HONEY[0], lw=1.5)
    head(ax, (348, y1 + 65), (MX + MW, y1 + 65), color=HONEY[0], size=8)
    return fig


# ---------- 기술 풀이 3번: 3차원 배열(인물 × 사건 × 시간) + 포인터 ----------
def badge(ax, cx, cy, n, color, r=12, size=14):
    from matplotlib.patches import Circle
    ax.add_patch(Circle((cx, cy), r, fc=color, ec='none', zorder=7))
    kit.text(ax, cx, cy + size * .36, str(n), size, 700, '#FFFDF9', ha='center', z=8)


def bezier(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def example_chips(ax, x0, y0, cw, chh, gap, cols, word=15, lab=13):
    """예시 문장을 LLM 라벨로 나눈 칩 — 네 번째 칸은 입력에 없는 시간(?)"""
    items = [('친구', '명사 · 주체'), ('단체 채팅방', '명사 · 장소'), ('욕을 했다', '동사 · 행위'), ('?', '시간 · 입력에 없음')]
    boxes = []
    for i, (w_, l_) in enumerate(items):
        r, c = divmod(i, cols)
        x, y = x0 + c * (cw + gap), y0 + r * (chh + gap)
        if w_ == '?':
            kit.rbox(ax, x, y, cw, chh, r=8, fc=PAPER_HI, ec=HONEY[0], lw=1.4, ls=DASH, z=3)
            kit.lines(ax, x + cw / 2, y + chh / 2, [(w_, word + 2, 800, HONEY[0]), (l_, lab, 500, INK2)])
        else:
            kit.rbox(ax, x, y, cw, chh, r=8, fc=PAPER_HI, ec=SAGE[0], lw=1.3, z=3)
            kit.lines(ax, x + cw / 2, y + chh / 2, [(w_, word, 700, INK), (l_, lab, 500, INK2)])
        boxes.append((x, y, cw, chh))
    return boxes


def array_marks():
    q = (PAPER_HI, HONEY[0], DASH)
    return {(0, 0, 3): q, (1, 0, 3): q, (2, 0, 3): q,
            (0, 2, 3): (BLUE[0], None, '-'),
            (2, 2, 3): (PLUM[2], PLUM[0], '-')}


def array_fig():
    W, H = 780, 566
    fig, ax = kit.canvas(W, H)
    L, R = 28, 752
    # 1. 예시 문장 → LLM 라벨
    kit.tag(ax, L + kit.width('예시', 14, 600) / 2 + 9, 30, '예시', 14, fc=INK)
    tw = kit.text(ax, 86, 36, '‘친구가 단체 채팅방에서 욕을 했다’', 17, 700, INK)
    kit.text(ax, 86 + tw + 14, 35, '→ LLM 라벨로 나눔', 14, 500, INK2)
    cw_ = (R - L - 3 * 12) / 4
    boxes = example_chips(ax, L, 54, cw_, 56, 12, 4, lab=14)

    # 2. 배열 — 앞층 t1, 뒤로 갈수록 나중 시점
    x0, y0, cw, ch, dx, dy = 96, 272, 64, 44, 46, -34
    at = stack(ax, x0, y0, 3, 4, cw, ch, dx, dy, 3, BLUE, marks=array_marks(), guides='tl tr bl')
    # 칩 → 예시가 들어갈 칸(시간 ?) : 칩 아래 묶음선 → 뒷층 ? 칸 위
    by = 126
    for (bx, byy, bw, bh) in boxes:
        seg(ax, [(bx + bw / 2, byy + bh), (bx + bw / 2, by)], color=INK2, lw=1.2)
    seg(ax, [(boxes[0][0] + boxes[0][2] / 2, by), (boxes[-1][0] + boxes[-1][2] / 2, by)], color=INK2, lw=1.2)
    qx, qy = at(2, 0, 3)
    tx = qx + cw / 2
    kit.arrow(ax, [(tx, by), (tx, qy)], color=INK2, lw=1.3, head=8)
    kit.text(ax, tx + 10, 168, '저장', 14, 600, INK2)
    # ? 표시 — 칸마다 보이는 부분 가운데
    for (lx, ly), (ox, oy) in (((0, 0), (cw / 2, ch / 2)), ((1, 0), (cw / 2, (-dy) / 2)), ((2, 0), (cw / 2, (-dy) / 2))):
        cx_, cy_ = at(lx, 0, 3)
        kit.text(ax, cx_ + ox, cy_ + oy + 6, '?', 17, 800, HONEY[0], ha='center', z=7)

    # 축 이름 · 번호
    for r, n in enumerate('ABC'):
        kit.text(ax, x0 - 12, y0 + (r + .5) * ch + 5, n, 15, 600, MUTE, ha='right')
    for c in range(4):
        kit.text(ax, x0 + (c + .5) * cw, y0 + 3 * ch + 22, str(c + 1), 15, 600, MUTE, ha='center')
    for k in range(3):
        kit.text(ax, x0 + k * dx - 10, y0 + k * dy - 8, f't{k + 1}', 15, 600, MUTE, ha='right')
    kit.text(ax, x0 - 34, y0 + 1.5 * ch + 5, '인물', 15, 700, INK2, ha='right')
    kit.arrow(ax, [(x0 - 50, y0 + 1.5 * ch + 16), (x0 - 50, y0 + 1.5 * ch + 46)], color=INK2, lw=1.2, head=7)
    kit.text(ax, x0 + 2 * cw - 14, y0 + 3 * ch + 48, '사건', 15, 700, INK2, ha='right')
    kit.arrow(ax, [(x0 + 2 * cw - 4, y0 + 3 * ch + 43), (x0 + 2 * cw + 30, y0 + 3 * ch + 43)], color=INK2, lw=1.2, head=7)
    gx, gy = x0 + 2 * dx, y0 + 2 * dy
    u = math.hypot(dx, dy)
    kit.arrow(ax, [(gx, gy), (gx + dx / u * 30, gy + dy / u * 30)], color=INK2, lw=1.2, head=7)
    kit.text(ax, gx + dx / u * 30 + 8, gy + dy / u * 30 + 2, '시간', 15, 700, INK2)

    # 3. 풀이 ①②③ (오른쪽, 위에서 아래로 읽는 순서)
    CX = 512
    # ① 빈 칸 — 예시는 시간이 없어 어느 시점 칸인지 정해지지 않음
    ex = qx + cw
    seg(ax, [(ex, qy + 22), (CX - 12, qy + 22)], color=HONEY[0], lw=1.2)
    badge(ax, CX, qy + 22, 1, HONEY[0])
    kit.text(ax, CX + 21, qy + 27, '빈 칸(?) — 예시에는 시간이 없음', 15, 700, INK)
    kit.text(ax, CX + 21, qy + 49, '사실을 채워 넣지 않고', 14, 500, INK2)
    kit.text(ax, CX + 21, qy + 68, '‘언제 발생했는가?’ 질문으로', 14, 500, INK2)
    # ② 포인터 ③ 칸 → 뒷층 칸
    ax1, ay1 = at(0, 2, 3)
    ax2, ay2 = at(2, 2, 3)
    mid_bot = y0 + dy + 3 * ch
    p0, p3 = (ax1 + cw, mid_bot + 9), (ax2 + cw, ay2 + ch / 2)
    pts = bezier(p0, (p0[0] + 150, p0[1]), (p0[0] + 150, p3[1]), p3)
    seg(ax, pts[:-1], color=PLUM[0], lw=2.2, z=6)
    head(ax, pts[-3], p3, color=PLUM[0], size=10, z=6.1)
    ty2 = ay2 + 26
    badge(ax, CX, ty2 - 5, 2, PLUM[0])
    pw = kit.text(ax, CX + 21, ty2, '포인터', 15, 700, PLUM[0])
    kit.tag(ax, CX + 21 + pw + 12 + kit.width('생성 없음', 14, 600) / 2 + 9, ty2 - 5, '생성 없음', 14, fc=PLUM[0])
    kit.text(ax, CX + 21, ty2 + 26, '관계를 이을 때 칸에 접근해', 14, 500, INK2)
    kit.text(ax, CX + 21, ty2 + 46, '저장된 데이터를 꺼냄', 15, 600, INK)
    # ③ 칸
    ly1 = y0 + 3 * ch - 10
    seg(ax, [(ax1 + cw, ly1), (CX - 12, ly1)], color=BLUE[0], lw=1.2)
    badge(ax, CX, ly1, 3, BLUE[0])
    kit.text(ax, CX + 21, ly1 + 5, '인물 · 사건 · 시간이 만나는 칸', 15, 700, INK)
    kit.text(ax, CX + 21, ly1 + 27, '라벨로 나눈 관계어 · 명사 · 동사 등', 14, 500, INK2)
    kit.text(ax, CX + 21, ly1 + 46, '데이터를 저장', 14, 500, INK2)

    # 4. 출력
    oy = 504
    b1w = kit.width('사건 관계도 · 타임라인', 15, 600) + 28
    kit.block(ax, L, oy, b1w, 42, ['사건 관계도 · 타임라인'], 'honey', solid=False)
    kit.text(ax, L + b1w + 12, oy + 26, '← 포인터가 꺼낸 데이터로만', 14, 500, INK2)
    b2x = 440
    b2w = kit.width('누락 정보 질문', 15, 600) + 28
    kit.block(ax, b2x, oy, b2w, 42, ['누락 정보 질문'], 'honey')
    kit.text(ax, b2x + b2w + 12, oy + 26, '← 빈 칸(?)에서', 14, 500, INK2)
    kit.text(ax, R, oy - 20, '칸 수 · 번호는 설명용 예시', 14, 500, MUTE, ha='right')
    return fig


def array_sm():
    W, H = 360, 668
    fig, ax = kit.canvas(W, H)
    L, R = 12, 348
    # 1. 예시 문장 → LLM 라벨
    kit.tag(ax, 34, 22, '예시', 12.5, fc=INK)
    kit.text(ax, 62, 27.5, '‘친구가 단체 채팅방에서 욕을 했다’', 15, 700, INK)
    kit.text(ax, L, 54, 'LLM 라벨로 나눔', 12.5, 500, INK2)
    gx0, gy0 = L, 64
    cw_ = (R - L - 20 - 8) / 2
    boxes = example_chips(ax, gx0 + 10, gy0 + 9, cw_, 50, 8, 2, word=14, lab=12.5)
    gb = gy0 + 9 + 2 * 50 + 8 + 9
    kit.rbox(ax, gx0, gy0, R - L, gb - gy0, r=10, fc='none', ec=INK2, lw=1.0, z=2)

    # 2. 배열
    x0, y0, cw, ch, dx, dy = 74, 284, 42, 30, 32, -28
    at = stack(ax, x0, y0, 3, 4, cw, ch, dx, dy, 3, BLUE, marks=array_marks(), guides='tl tr bl')
    qx, qy = at(2, 0, 3)
    tx = qx + cw / 2
    kit.arrow(ax, [(tx, gb), (tx, qy)], color=INK2, lw=1.3, head=8)
    kit.text(ax, tx - 8, gb + 20, '저장', 12.5, 600, INK2, ha='right')
    for lx, oy in ((0, ch / 2), (1, -dy / 2), (2, -dy / 2)):
        cx_, cy_ = at(lx, 0, 3)
        kit.text(ax, cx_ + cw / 2, cy_ + oy + 5, '?', 14, 800, HONEY[0], ha='center', z=7)
    for r, n in enumerate('ABC'):
        kit.text(ax, x0 - 9, y0 + (r + .5) * ch + 4.5, n, 13, 600, MUTE, ha='right')
    for c in range(4):
        kit.text(ax, x0 + (c + .5) * cw, y0 + 3 * ch + 19, str(c + 1), 13, 600, MUTE, ha='center')
    for k in range(3):
        kit.text(ax, x0 + k * dx - 8, y0 + k * dy - 6, f't{k + 1}', 13, 600, MUTE, ha='right')
    kit.text(ax, x0 - 26, y0 + 1.5 * ch + 5, '인물', 14, 700, INK2, ha='right')
    kit.arrow(ax, [(x0 - 40, y0 + 1.5 * ch + 14), (x0 - 40, y0 + 1.5 * ch + 38)], color=INK2, lw=1.1, head=6)
    kit.text(ax, x0 + 2 * cw - 10, y0 + 3 * ch + 40, '사건', 14, 700, INK2, ha='right')
    kit.arrow(ax, [(x0 + 2 * cw - 2, y0 + 3 * ch + 35), (x0 + 2 * cw + 26, y0 + 3 * ch + 35)], color=INK2, lw=1.1, head=6)
    gx, gy = x0 + 2 * dx, y0 + 2 * dy
    u = math.hypot(dx, dy)
    kit.arrow(ax, [(gx, gy), (gx + dx / u * 24, gy + dy / u * 24)], color=INK2, lw=1.1, head=6)
    kit.text(ax, gx + dx / u * 24 + 9, gy + dy / u * 24 + 2, '시간', 14, 700, INK2)

    # 번호 — 오른쪽 한 줄
    BX = 336
    seg(ax, [(qx + cw, qy + 15), (BX - 10, qy + 15)], color=HONEY[0], lw=1.1)
    badge(ax, BX, qy + 15, 1, HONEY[0], r=10, size=12.5)
    a1x, a1y = at(0, 2, 3)
    a2x, a2y = at(2, 2, 3)
    p0, p3 = (a1x + cw, y0 + dy + 3 * ch + 9), (a2x + cw, a2y + ch / 2)
    pts = bezier(p0, (p0[0] + 78, p0[1]), (p0[0] + 78, p3[1]), p3)
    seg(ax, pts[:-1], color=PLUM[0], lw=2.0, z=6)
    head(ax, pts[-3], p3, color=PLUM[0], size=8, z=6.1)
    badge(ax, BX, (p0[1] + p3[1]) / 2, 2, PLUM[0], r=10, size=12.5)
    fb = y0 + 3 * ch
    ex1 = a1x + cw - 8
    seg(ax, [(ex1, fb), (ex1, fb + 16), (BX - 10, fb + 16)], color=BLUE[0], lw=1.1)
    badge(ax, BX, fb + 16, 3, BLUE[0], r=10, size=12.5)

    # 3. 풀이
    y = y0 + 3 * ch + 70
    def note(y, n, color, title, sub, tagtxt=None):
        badge(ax, L + 10, y - 5, n, color, r=10, size=12.5)
        w = kit.text(ax, L + 28, y, title, 14, 700, color if n == 2 else INK)
        if tagtxt:
            kit.tag(ax, L + 28 + w + 10 + kit.width(tagtxt, 12.5, 600) / 2 + 9, y - 5, tagtxt, 12.5, fc=PLUM[0])
        kit.text(ax, L + 28, y + 24, sub, 12.5, 500, INK2)
    note(y, 1, HONEY[0], '빈 칸(?) — 예시에는 시간이 없음', '채워 넣지 않고 ‘언제 발생했는가?’ 질문으로')
    note(y + 50, 2, PLUM[0], '포인터', '관계를 이을 때 칸에 접근해 저장된 데이터를 꺼냄', '생성 없음')
    note(y + 100, 3, BLUE[0], '인물 · 사건 · 시간이 만나는 칸', '라벨로 나눈 관계어 · 명사 · 동사 등 데이터를 저장')

    # 4. 출력
    oy = y + 138
    b1w = kit.width('사건 관계도 · 타임라인', 14, 600) + 22
    kit.block(ax, L, oy, b1w, 34, ['사건 관계도 · 타임라인'], 'honey', size=14, solid=False)
    kit.text(ax, L + b1w + 8, oy + 22, '← 포인터가 꺼낸 데이터로만', 12.5, 500, INK2)
    b2w = kit.width('누락 정보 질문', 14, 600) + 22
    kit.block(ax, L, oy + 42, b2w, 34, ['누락 정보 질문'], 'honey', size=14)
    kit.text(ax, L + b2w + 8, oy + 64, '← 빈 칸(?)에서', 12.5, 500, INK2)
    kit.text(ax, R, oy + 64, '칸 수 · 번호는 예시', 12.5, 500, MUTE, ha='right')
    return fig


def build():
    kit.save(arch(), 'huss-evidence-ai-arch.svg')
    kit.save(arch_sm(), 'huss-evidence-ai-arch-sm.svg')
    kit.save(array_fig(), 'huss-evidence-ai-array.svg')
    kit.save(array_sm(), 'huss-evidence-ai-array-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
