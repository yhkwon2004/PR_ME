"""생동감 있는 GAN TTS 제작(gan-tts) — 연구 진행 흐름 구조도.

  gan-tts-arch.svg / -arch-sm.svg   학습 환경(카카오 공공 GPU 접속 테스트 · WSL Ubuntu · CUDA 12.0 · Anaconda · Python 3.8 ·
                                    PyTorch · TensorFlowTTS) → 음성 데이터(tts-mb_melgan-kss-ko 응용 학습 → wav 제작,
                                    클로바노트 녹음 · 음성인식 → 목소리 학습 착수) → 정렬(MFARunner가 KoNLPy MeCab 호출 —
                                    'Install MeCab' 오류를 자료 조사로 해결) → TextGrid(약 7.15초 문장, words · phones 티어),
                                    그리고 2023.04–10 월별 진행.

사실의 근거: Notion '생동감있는 GAN TTS 제작'(월별 진행 · 오류 traceback · TextGrid 저장 내용), projects.json · briefs.json gan-tts,
public/media/projects/gan-tts/01.webp(단어별 자모 분해 목록 — 동화 ㄷㅗㅇㅎㅘ · 어린 ㅇㅓㄹㅣ — 받침 ㄴ은 연음되어 '왕자에서'의 첫 음소로).
자모 수 5 + 4 + 9 + 6 + 6 + 8 = 38로 TextGrid phones 티어의 자모 38개와 맞는다.
GAN 모델 구조 · 학습 하이퍼파라미터 · 음질 지표 · 정렬한 음성의 출처는 기록이 없어 그리지 않는다.
TextGrid 그림의 구간 폭은 시간 비례가 아니며, 처음 두 단어 뒤의 음소는 '…'로 줄였다.
"""
from matplotlib.patches import Circle, Polygon
from matplotlib.lines import Line2D
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
import math
import kit
from kit import INK, INK2, MUTE, LINE, TINT

WHITE = '#FFFDF9'
BL, HO, SA, PL, ST = 'blue', 'honey', 'sage', 'plum', 'stone'
WORDS = ['동화', '어린', '왕자에서', '여우가', '했던', '말이에요']
JAMO = [['ㄷ', 'ㅗ', 'ㅇ', 'ㅎ', 'ㅘ'], ['ㅇ', 'ㅓ', 'ㄹ', 'ㅣ']]  # 01.webp: 어린의 받침 ㄴ은 연음되어 다음 단어(왕자에서 → ㄴㅘㅇ…)로 넘어간다
STACK = [('프레임워크', 'PyTorch · TensorFlowTTS'), ('Python 환경', 'Anaconda · Python 3.8'), ('OS · 드라이버', 'WSL Ubuntu · CUDA 12.0')]
STEPS = [('2023.04', 'GPU 접속 테스트', BL), ('2023.05', 'Ubuntu · Anaconda · PyTorch', BL),
         ('2023.06', 'CUDA 12.0 · wav 제작', HO), ('2023.07', '녹음 · 학습 착수 · MeCab 오류', HO),
         ('2023.08–10', '오류 해결 · TextGrid 저장', SA)]


# ── 조각 ─────────────────────────────────────────────────────────────────────────────
def _ext(runs):
    asc = desc = 0
    for t, sz, wt, _ in runs:
        e = TextPath((0, 0), t, size=sz, prop=FontProperties(family='Pretendard', weight=kit.ic.WEIGHT[wt])).get_extents()
        asc, desc = max(asc, e.y1), max(desc, -e.y0)
    return asc, desc


def base(runs, cy):
    """글 잉크의 위아래 가운데가 cy에 오도록 하는 아랫줄(baseline) y"""
    asc, desc = _ext(runs)
    return cy + (asc - desc) / 2


def say(ax, x, cy, runs, ha='left', z=6):
    return kit.say(ax, x, base(runs, cy), runs, ha=ha, z=z)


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


def pill(ax, x, cy, s, size=13.5, fc=INK, color=WHITE, ha='left', pad=10):
    """알약 — 글 위아래 8 px 넘게. ha='left'면 x가 왼쪽 끝, 'right'면 오른쪽 끝. 폭을 돌려준다"""
    tw = kit.width(s, size, 600)
    asc, desc = _ext([(s, size, 600, None)])
    h = asc + desc + 17
    w = tw + 2 * pad
    x0 = x - w if ha == 'right' else x - w / 2 if ha == 'center' else x
    kit.rbox(ax, x0, cy - h / 2, w, h, r=h / 2, fc=fc, ec='none', lw=0, z=7)
    say(ax, x0 + pad, cy, [(s, size, 600, color)], z=8)
    return w


def box(ax, x, y, w, h, main, sub=None, tint=BL, solid=True, ms=15, ss=13.5, gap=6, mw=600):
    """둥근 상자 + 가운데 글(이름 · 아래 작은 설명) — 잉크 기준으로 가운데"""
    edge, bg, fill = TINT[tint]
    kit.rbox(ax, x, y, w, h, r=8, fc=fill if solid else WHITE, ec=edge, lw=1.3, z=3)
    cx = x + w / 2
    if not sub:
        say(ax, cx, y + h / 2, [(main, ms, mw, INK)], ha='center')
        return
    a1, d1 = _ext([(main, ms, mw, None)])
    a2, d2 = _ext([(sub, ss, 500, None)])
    tot = a1 + d1 + gap + a2 + d2
    top = y + (h - tot) / 2
    kit.text(ax, cx, top + a1, main, ms, mw, INK, ha='center')
    kit.text(ax, cx, top + a1 + d1 + gap + a2, sub, ss, 500, INK2, ha='center')


def frame(ax, x, y, w, h, title, tint, size=17, sub=None, sub_size=13.5):
    kit.module(ax, x, y, w, h, title, tint, size=size)
    if sub:
        kit.text(ax, x + 18 + kit.width(title, size, 700) + 10, y + 14 + size, sub, sub_size, 500, MUTE)


def warn(ax, x, y, w, h, runs, size):
    """주의 표시 — 흰 바탕 꿀색 테두리 상자, 왼쪽에 ! 원"""
    edge = TINT[HO][0]
    kit.rbox(ax, x, y, w, h, r=h / 2, fc=WHITE, ec=edge, lw=1.3, z=3)
    r = h / 2 - 6
    ax.add_patch(Circle((x + h / 2, y + h / 2), r, fc=edge, ec='none', zorder=5))
    say(ax, x + h / 2, y + h / 2, [('!', size, 800, WHITE)], ha='center', z=6)
    say(ax, x + h, y + h / 2, runs)


def textgrid(ax, x, y, cell, row_h, lab_w, ms, ss, rest_w):
    """TextGrid 두 티어 — words(단어 구간) 위, phones(자모 음소 구간) 아래. 처음 두 단어만 음소를 풀고 나머지는 '…'"""
    edge = TINT[PL][0]
    gx = x + lab_w
    say(ax, gx - 10, y + row_h / 2, [('words', ss, 600, MUTE)], ha='right')
    say(ax, gx - 10, y + row_h * 1.5, [('phones', ss, 600, MUTE)], ha='right')
    wx = gx
    for k, (w, jamo) in enumerate(zip(WORDS[:2], JAMO)):
        ww = cell * len(jamo)
        kit.rbox(ax, wx, y, ww, row_h, r=0, fc=TINT[PL][2], ec=edge, lw=1.0, z=3)
        say(ax, wx + ww / 2, y + row_h / 2, [(w, ms, 700, INK)], ha='center')
        for j, s in enumerate(jamo):
            kit.rbox(ax, wx + j * cell, y + row_h, cell, row_h, r=0, fc=WHITE, ec=edge, lw=1.0, z=3)
            say(ax, wx + j * cell + cell / 2, y + row_h * 1.5, [(s, ms, 600, INK)], ha='center')
        wx += ww
    kit.rbox(ax, wx, y, rest_w, row_h, r=0, fc=TINT[PL][1], ec=edge, lw=1.0, z=3)
    kit.rbox(ax, wx, y + row_h, rest_w, row_h, r=0, fc=TINT[PL][1], ec=edge, lw=1.0, z=3)
    say(ax, wx + rest_w / 2, y + row_h / 2, [('…', ms, 700, INK2)], ha='center')
    say(ax, wx + rest_w / 2, y + row_h * 1.5, [('…', ms, 700, INK2)], ha='center')
    return wx + rest_w


# ── 넓은 그림 ──────────────────────────────────────────────────────────────────────────
def wide():
    W, H = 1100, 560
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    r1t, r1b = 16, 224               # 1줄 모듈 위 · 아래
    r2t, r2b = 256, 438              # 2줄 모듈 위 · 아래
    Ax, Aw = 16, 516
    Bx, Bw = 568, 516

    # A 학습 환경
    frame(ax, Ax, r1t, Aw, r1b - r1t, '학습 환경', BL)
    gx, gw = Ax + 18, 150
    box(ax, gx, 69, gw, 138, '카카오 공공 GPU', '접속 테스트', BL, solid=False)
    sx, sw = gx + gw + 34, Ax + Aw - 18 - (gx + gw + 34)
    kit.arrow(ax, [(gx + gw, 138), (sx, 138)], head=8)
    edge, bg, fill = TINT[BL]
    for i, (k, v) in enumerate(STACK):
        y = 69 + i * 48
        kit.rbox(ax, sx, y, sw, 42, r=8, fc=fill, ec=edge, lw=1.3, z=3)
        say(ax, sx + 14, y + 21, [(k, ss, 600, edge)])
        say(ax, sx + 110, y + 21, [(v, ms, 600, INK)])

    # B 음성 데이터
    frame(ax, Bx, r1t, Bw, r1b - r1t, '음성 데이터', HO)
    bx1, bw1 = Bx + 18, 262
    bx2 = bx1 + bw1 + 40
    bw2 = Bx + Bw - 18 - bx2
    box(ax, bx1, 62, bw1, 56, 'tts-mb_melgan-kss-ko', 'Hugging Face 모델 기반 응용 학습', HO, solid=False)
    box(ax, bx2, 68, bw2, 44, 'wav 파일 제작', None, HO)
    kit.arrow(ax, [(bx1 + bw1, 90), (bx2, 90)], head=8)
    box(ax, bx1, 140, bw1, 56, '클로바노트', '목소리 녹음 · 음성인식', HO, solid=False)
    box(ax, bx2, 146, bw2, 44, '목소리 학습 착수', None, HO)
    kit.arrow(ax, [(bx1 + bw1, 168), (bx2, 168)], head=8)
    # A → B : 프레임워크 층 → tts 모델
    kit.arrow(ax, [(sx + sw, 90), (bx1, 90)])

    # C 정렬 (오른쪽 아래) — 목소리 학습 중 MFARunner 실행
    frame(ax, Bx, r2t, Bw, r2b - r2t, '정렬', SA, sub='단어 · 음소 구간')
    mcx = bx2 + bw2 / 2
    mw_ = 184
    mfx = mcx - mw_ / 2
    box(ax, mfx, 300, mw_, 54, 'MFARunner', 'Anaconda 가상환경 mfa', SA)
    kit.arrow(ax, [(mcx, 190), (mcx, 300)])
    say(ax, mcx - 12, (r1b + r2t) / 2, [('목소리 학습 중', ss, 600, INK2)], ha='right')
    kx, kw = Bx + 18, 168
    box(ax, kx, 300, kw, 54, 'KoNLPy · MeCab', '형태소 분석', SA, solid=False)
    kit.arrow(ax, [(mfx, 327), (kx + kw, 327)], head=8)
    say(ax, (mfx + kx + kw) / 2, 313, [('Mecab() 호출', ss, 600, INK2)], ha='center')
    runs = [('‘Install MeCab’ 오류', ss, 700, INK), (' → 자료 조사로 해결', ss, 500, INK2)]
    ww = 32 + kit.width(runs[0][0], ss, 700) + kit.width(runs[1][0], ss, 500) + 14
    warn(ax, kx, 370, ww, 32, runs, ss)

    # D TextGrid (왼쪽 아래)
    frame(ax, Ax, r2t, Aw, r2b - r2t, 'TextGrid', PL, sub='약 7.15초 문장 · ooTextFile')
    say(ax, Ax + 18, 312, [('‘' + ' '.join(WORDS) + '’', ms, 600, INK)])
    ty = 330
    end = textgrid(ax, Ax + 18, ty, 29, 32, 56, ms, ss, 52)
    cx_ = end + 14
    kit.say(ax, cx_, base([('단어 6개', ms, 700, INK)], ty + 16), [('단어 ', ss, 500, INK2), ('6개', ms, 700, INK)])
    kit.say(ax, cx_, base([('자모 38개', ms, 700, INK)], ty + 48), [('자모 ', ss, 500, INK2), ('38개', ms, 700, INK)])
    say(ax, Ax + 18, 414, [('words 9구간 · phones 41구간 — 빈 구간과 쉼(sil) 포함', ss, 500, MUTE)])
    # C → D : MFARunner 정렬 결과 → TextGrid 저장
    ly = 422
    lab = 'TextGrid 저장'
    lw_ = kit.width(lab, ss, 600)
    lcx = (mcx + Bx) / 2
    seg(ax, [(mcx, 354), (mcx, ly), (lcx + lw_ / 2 + 10, ly)])
    kit.arrow(ax, [(lcx - lw_ / 2 - 10, ly), (Ax + Aw, ly)])
    say(ax, lcx, ly, [(lab, ss, 600, INK2)], ha='center')

    # 아래: 월별 진행
    t0, t1 = 458, 544
    edge, bg, fill = TINT[ST]
    kit.rbox(ax, 16, t0, W - 32, t1 - t0, r=12, fc=bg, ec=edge, lw=1.2, z=1)
    say(ax, 36, (t0 + t1) / 2, [('진행', ms, 700, INK)])
    lx0, lx1 = 108, W - 40
    ly_ = t0 + 24
    seg(ax, [(lx0, ly_), (lx1, ly_)], color=edge, lw=1.4, z=2)
    head(ax, (lx0, ly_), (lx1 + 8, ly_), color=edge, size=8)
    step = (lx1 - lx0 - 20) / len(STEPS)
    for i, (m, p, tn) in enumerate(STEPS):
        x = lx0 + 10 + i * step
        ax.add_patch(Circle((x + 6, ly_), 6, fc=TINT[tn][0], ec=WHITE, lw=1.5 * kit.PT, zorder=5))
        kit.text(ax, x, t0 + 54, m, ms, 700, INK)
        kit.text(ax, x, t0 + 73, p, ss, 500, INK2)
    return fig


# ── 휴대폰 세로 그림 ────────────────────────────────────────────────────────────────────
def phone():
    W = 360
    ms, ss, ts = 14, 12.5, 16
    L, R = 14, 346
    IX, IW = L + 16, R - L - 32
    g1, g2, g3 = 18, 24, 24
    a0 = 4
    a1 = a0 + 186
    b0 = a1 + g1
    b1 = b0 + 142
    c0 = b1 + g2
    c1 = c0 + 124
    d0 = c1 + g3
    d1 = d0 + 154
    H = d1 + 4
    assert 520 <= H <= 680, H
    fig, ax = kit.canvas(W, H)

    def mod(y0, y1, title, tint, period, sub=None):
        frame(ax, L, y0, R - L, y1 - y0, title, tint, size=ts)
        x = L + 18 + kit.width(title, ts, 700) + 10
        x += pill(ax, x, y0 + 24, period, ss, fc=INK, pad=9) + 10
        if sub:
            say(ax, x, y0 + 24, [(sub, ss, 500, MUTE)])

    # A 학습 환경
    mod(a0, a1, '학습 환경', BL, '2023.04–06')
    edge, bg, fill = TINT[BL]
    kit.rbox(ax, IX, a0 + 42, IW, 30, r=8, fc=WHITE, ec=edge, lw=1.3, z=3)
    say(ax, IX + IW / 2, a0 + 57, [('카카오 공공 GPU', ms, 600, INK), (' · 접속 테스트', ss, 500, INK2)], ha='center')
    for i, (k, v) in enumerate(STACK):
        y = a0 + 78 + i * 34
        kit.rbox(ax, IX, y, IW, 30, r=7, fc=fill, ec=edge, lw=1.2, z=3)
        say(ax, IX + 12, y + 15, [(k, ss, 600, edge)])
        say(ax, IX + 94, y + 15, [(v, ms, 600, INK)])

    # B 음성 데이터
    mod(b0, b1, '음성 데이터', HO, '2023.06–07')
    w1 = kit.width('tts-mb_melgan-kss-ko', ms, 600) + 22
    box(ax, IX, b0 + 44, w1, 32, 'tts-mb_melgan-kss-ko', None, HO, solid=False, ms=ms)
    box(ax, IX + w1 + 26, b0 + 44, IW - w1 - 26, 32, 'wav 파일 제작', None, HO, ms=ms)
    kit.arrow(ax, [(IX + w1, b0 + 60), (IX + w1 + 26, b0 + 60)], head=7)
    w2 = 150
    box(ax, IX, b0 + 84, w2, 46, '클로바노트', '녹음 · 음성인식', HO, solid=False, ms=ms, ss=ss, gap=5)
    vx = IX + w2 + 26
    box(ax, vx, b0 + 91, IW - w2 - 26, 32, '목소리 학습 착수', None, HO, ms=ms)
    kit.arrow(ax, [(IX + w2, b0 + 107), (vx, b0 + 107)], head=7)
    # A → B (모듈 경계 사이)
    kit.arrow(ax, [(300, a1), (300, b0)], head=7)

    # C 정렬
    mod(c0, c1, '정렬', SA, '2023.07–10')
    mcx = vx + (IW - w2 - 26) / 2
    mw_ = kit.width('MFARunner', ms, 700) + 28
    kit.arrow(ax, [(mcx, b0 + 123), (mcx, c0 + 44)], head=7)
    say(ax, mcx - 10, (b1 + c0) / 2, [('목소리 학습 중', ss, 600, INK2)], ha='right')
    box(ax, mcx - mw_ / 2, c0 + 44, mw_, 34, 'MFARunner', None, SA, ms=ms, mw=700)
    kw = kit.width('KoNLPy · MeCab', ms, 600) + 22
    box(ax, IX, c0 + 44, kw, 34, 'KoNLPy · MeCab', None, SA, solid=False, ms=ms)
    kit.arrow(ax, [(mcx - mw_ / 2, c0 + 61), (IX + kw, c0 + 61)], head=7)
    say(ax, (mcx - mw_ / 2 + IX + kw) / 2, c0 + 50, [('Mecab()', ss, 600, INK2)], ha='center')
    runs = [('‘Install MeCab’ 오류', ss, 700, INK), (' → 자료 조사로 해결', ss, 500, INK2)]
    ww = 28 + kit.width(runs[0][0], ss, 700) + kit.width(runs[1][0], ss, 500) + 12
    warn(ax, IX, c0 + 86, ww, 28, runs, ss)

    # D TextGrid
    mod(d0, d1, 'TextGrid', PL, '2023.08–10', sub='약 7.15초 문장')
    kit.arrow(ax, [(mcx, c1), (mcx, d0)], head=7)
    say(ax, mcx - 10, (c1 + d0) / 2, [('TextGrid 저장', ss, 600, INK2)], ha='right')
    say(ax, IX, d0 + 52, [('‘' + ' '.join(WORDS) + '’', ms, 600, INK)])
    edge = TINT[PL][0]
    ty, rh, lab_w, cell = d0 + 65, 29, 50, 28
    gx = IX + lab_w
    say(ax, gx - 9, ty + rh / 2, [('words', ss, 600, MUTE)], ha='right')
    say(ax, gx - 9, ty + rh * 1.5, [('phones', ss, 600, MUTE)], ha='right')
    jamo = JAMO[0]
    kit.rbox(ax, gx, ty, cell * len(jamo), rh, r=0, fc=TINT[PL][2], ec=edge, lw=1.0, z=3)
    say(ax, gx + cell * len(jamo) / 2, ty + rh / 2, [(WORDS[0], ms, 700, INK)], ha='center')
    for j, s_ in enumerate(jamo):
        kit.rbox(ax, gx + j * cell, ty + rh, cell, rh, r=0, fc=WHITE, ec=edge, lw=1.0, z=3)
        say(ax, gx + j * cell + cell / 2, ty + rh * 1.5, [(s_, ms, 600, INK)], ha='center')
    x2 = gx + cell * len(jamo)
    w_e = 64
    kit.rbox(ax, x2, ty, w_e, rh, r=0, fc=TINT[PL][2], ec=edge, lw=1.0, z=3)
    say(ax, x2 + w_e / 2, ty + rh / 2, [(WORDS[1], ms, 700, INK)], ha='center')
    rest = IX + IW - (x2 + w_e)
    kit.rbox(ax, x2 + w_e, ty, rest, rh, r=0, fc=TINT[PL][1], ec=edge, lw=1.0, z=3)
    say(ax, x2 + w_e + rest / 2, ty + rh / 2, [('…', ms, 700, INK2)], ha='center')
    kit.rbox(ax, x2, ty + rh, w_e + rest, rh, r=0, fc=TINT[PL][1], ec=edge, lw=1.0, z=3)
    say(ax, x2 + (w_e + rest) / 2, ty + rh * 1.5, [('…', ms, 700, INK2)], ha='center')
    kit.say(ax, IX, base([('38개', ms, 700, INK)], d0 + 139),
            [('단어 ', ss, 500, INK2), ('6개', ms, 700, INK), ('  ·  자모 음소 ', ss, 500, INK2), ('38개', ms, 700, INK)])
    return fig


def build():
    kit.save(wide(), 'gan-tts-arch.svg')
    kit.save(phone(), 'gan-tts-arch-sm.svg')


if __name__ == '__main__':
    kit.start()
    build()
