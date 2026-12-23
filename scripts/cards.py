#!/usr/bin/env python3
"""목록 카드용 세로 그림(public/media/projects/<id>/card.svg · card.webp) — 가로 설명 그림을 작은 세로 칸에 줄여 넣으면 글자가 읽히지 않아서,
글자를 뺀 핵심 그림만 세로로 다시 앉힌다. 좌표는 각 프로젝트의 설명 그림(01.webp)과 같은 값 — 원본 코드 · 설정에서 나온 것(scripts/cards/*.json).

  python3 scripts/cards.py        (Pillow)
projects.json의 card 항목이 이 그림을 가리킨다: {"file", "w", "h"} — 목록 · 필름 덱의 카드에만 쓰고, 상세 첫 화면은 그대로 가로 그림."""
import json, os
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'public/media/projects')
W, H = 960, 1200
BG, PANEL, LINE, INK, MUTE, GREEN, RED, BLUE, AMBER = '#0b0f16', '#121925', '#2a3443', '#e8edf4', '#9aa7b8', '#7ee0a8', '#ff7a6b', '#7cc4ff', '#ffb35c'


def data(n):
    return json.load(open(os.path.join(ROOT, 'scripts/cards', n), encoding='utf8'))


def write(pid, body, bg=BG):
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="{bg}"/>{body}</svg>\n'
    open(os.path.join(OUT, pid, 'card.svg'), 'w', encoding='utf8').write(s)
    print(pid, len(s), 'B')


def path(pts):
    return 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)


def car():
    d = data('airsim-car-lab.json')  # 가로 그림의 좌표(픽셀, 80 px = 1 m)
    k, cx, base = 0.67, W / 2, 985  # 위 13%(분야 이름)와 아래(제목)를 비운다
    # 가로 그림에서 앞(+x)이 카드에서는 위
    f = lambda x, y: (cx + (y - 454) * k, base - (x - 272) * k)
    b = [f'<rect x="{cx - 208 * k:.1f}" width="{416 * k:.1f}" height="{H}" fill="#151d2a"/>']
    b += [f'<path d="M{cx + s * 208 * k:.1f} 0V{H}" stroke="#39475b" stroke-width="3"/>' for s in (-1, 1)]
    b += [f'<path d="M{cx} 0V{H}" stroke="#516075" stroke-width="3" stroke-dasharray="26 22"/>']

    def box(x, y, deg, c, fill, dash='', op=1):
        px, py = f(x, y)
        w, h = 195.2 * k, 380 * k
        b.append(f'<rect x="{px - w / 2:.1f}" y="{py - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="12" fill="{fill}" stroke="{c}" stroke-width="4" stroke-dasharray="{dash}" opacity="{op}" transform="rotate({deg} {px:.1f} {py:.1f})"/>')

    box(*d['right'][-1], 1.0, BLUE, 'none', '12 11', 0.55)
    box(*d['left'][-1], -1.0, GREEN, 'rgba(126,224,168,.14)')
    box(*d['centre'][-1], 0, RED, 'rgba(255,122,107,.16)')
    for name, c, w, dash in (('right', BLUE, 6, '4 18'), ('centre', RED, 8, ''), ('left', GREEN, 12, '')):
        b.append(f'<path d="{path([f(*p) for p in d[name]])}" fill="none" stroke="{c}" stroke-width="{w}" stroke-dasharray="{dash}" stroke-linecap="round" stroke-linejoin="round"/>')
    b += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="10" fill="{GREEN}"/>' for x, y in (f(*p) for p in d['left'][1:])]
    ox, oy = f(*d['obstacle'])
    b.append(f'<rect x="{ox - 27:.1f}" y="{oy - 27:.1f}" width="54" height="54" rx="8" fill="{AMBER}"/>')
    x, y = f(272, 454)
    w, h = 195.2 * k, 380 * k
    b.append(f'<rect x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="18" fill="#22303f" stroke="{INK}" stroke-width="6"/>')
    b.append(f'<path d="M{x - 26} {y - 92} L{x} {y - 136} L{x + 26} {y - 92}Z" fill="{INK}"/>')
    write('airsim-car-lab', ''.join(b))


def drone():
    d = data('airsim-drone-lab.json')
    k, cx, base = 1.1, W / 2 + 10, 890
    f = lambda x, y: (cx + (y - 494) * k, base - (x - 140) * k)
    ox, oy = f(140, 494)
    b = [f'<circle cx="{ox:.0f}" cy="{oy:.0f}" r="{r * k:.0f}" fill="none" stroke="#2f3b4d" stroke-width="3"/>' for r in (146, 292, 438, 584, 730)]
    b.append(f'<path d="M{ox:.0f} {oy:.0f}V0" stroke="#2f3b4d" stroke-width="3" stroke-dasharray="10 16"/>')
    for key, c in (('train', BLUE), ('val', AMBER)):
        b += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="13" fill="{c}"/>' for x, y in (f(*p) for p in d[key])]
    for p in d['eval']:
        x, y = f(*p)
        b.append(f'<path d="M{x:.1f} {y - 19:.1f}l19 19l-19 19l-19 -19Z" fill="{BG}" stroke="{INK}" stroke-width="5"/>')
    pts = [(ox, oy)] + [f(*p) for p in d['zones']]
    b.append(f'<path d="{path(pts)}" fill="none" stroke="{GREEN}" stroke-width="9" stroke-linejoin="round"/>')
    for n, (x, y) in enumerate(pts[1:], 1):
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{62 * k:.0f}" fill="rgba(126,224,168,.12)" stroke="{GREEN}" stroke-width="4" stroke-dasharray="10 9"/><circle cx="{x:.1f}" cy="{y:.1f}" r="34" fill="{GREEN}"/>')
        b.append(f'<text x="{x:.1f}" y="{y + 14:.1f}" font-family="Arial, Helvetica, sans-serif" font-size="40" font-weight="700" fill="{BG}" text-anchor="middle">{n}</text>')
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.append(f'<path d="M{ox} {oy}l{sx * 34} {sy * 34}" stroke="{INK}" stroke-width="8"/><circle cx="{ox + sx * 34}" cy="{oy + sy * 34}" r="20" fill="{BG}" stroke="{INK}" stroke-width="6"/>')
    b.append(f'<rect x="{ox - 15}" y="{oy - 15}" width="30" height="30" rx="7" fill="{INK}"/>')
    write('airsim-drone-lab', ''.join(b))


def excel():
    # 저장소 예제 시트의 실제 값: D3 87.4% → 87.5%로 바꾸면 그 셀을 인용한 답이 STALE
    T = 'font-family="Arial, Helvetica, sans-serif"'
    b = []
    x0, y0, cw, ch = 60, 182, 210, 72
    b += [f'<rect x="{x0 + c * cw}" y="{y0 + r * ch}" width="{cw}" height="{ch}" fill="{PANEL if r and c else "#1a2331"}" stroke="#2f3b4d" stroke-width="3"/>' for r in range(5) for c in range(4)]
    b += [f'<text x="{x0 + (c + .5) * cw}" y="{y0 + 49}" {T} font-size="38" fill="{MUTE}" text-anchor="middle">{t}</text>' for c, t in enumerate(['', 'C', 'D', 'E'])]
    b += [f'<text x="{x0 + cw / 2}" y="{y0 + (r + .5) * ch + 14}" {T} font-size="38" fill="{MUTE}" text-anchor="middle">{r + 1}</text>' for r in range(1, 5)]
    # 다른 칸은 읽을 글이 아니라 자리만
    b += [f'<rect x="{x0 + c * cw + 50}" y="{y0 + (r + .5) * ch - 9}" width="110" height="18" rx="9" fill="#33415a"/>' for r in range(1, 5) for c in (1, 2, 3) if (r, c) != (2, 2)]
    dx, dy = x0 + 2 * cw, y0 + 2 * ch
    b.append(f'<rect x="{dx}" y="{dy}" width="{cw}" height="{ch}" fill="#4a3517" stroke="{AMBER}" stroke-width="8"/><text x="{dx + cw / 2}" y="{dy + 54}" {T} font-size="50" font-weight="700" fill="{AMBER}" text-anchor="middle">87.5%</text>')
    ax, ay = dx + cw / 2, y0 + 5 * ch
    b.append(f'<path d="M{ax} {dy + ch + 6}V{ay + 26}" stroke="{AMBER}" stroke-width="7" stroke-dasharray="14 12"/><path d="M{ax - 20} {ay + 20}h40l-20 32Z" fill="{AMBER}"/>')
    b.append(f'<rect x="150" y="{ay + 62}" width="660" height="122" rx="22" fill="#3a1a1c" stroke="{RED}" stroke-width="6"/><text x="480" y="{ay + 150}" {T} font-size="74" font-weight="700" letter-spacing="6" fill="{RED}" text-anchor="middle">STALE</text>')
    write('excel-rnd-agent', ''.join(b))


def save(pid, im, name='card'):
    im.save(os.path.join(OUT, pid, f'{name}.webp'), quality=82, method=6)
    t = im.copy()
    t.thumbnail((720, 720), Image.LANCZOS)
    t.save(os.path.join(OUT, pid, f'{name}.thumb.webp'), quality=74, method=6)
    print(pid, im.size)


def crop(pid, box, part=1, top=0):
    """설명 그림에서 핵심 부분만 잘라 세로 카드로 — part: 카드 폭에서 차지할 몫 · top: 위에 비울 높이(분야 이름 자리). 남는 자리는 그림의 바탕색"""
    im = Image.open(os.path.join(OUT, pid, '01.webp')).convert('RGB').crop(box)
    w = round(W * part)
    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    if part == 1:
        return save(pid, im)
    c = Image.new('RGB', (W, H), im.getpixel((4, 4)))
    c.paste(im, ((W - w) // 2, top))
    save(pid, c)


def phone(pid, file, x0, x1):
    """화면 여러 장을 나란히 놓은 그림에서 x0 – x1 사이의 휴대폰 한 대만(바깥 바탕색을 뺀 테두리로)"""
    im = Image.open(os.path.join(OUT, pid, file)).convert('RGB').crop((x0, 0, x1, 10 ** 4))
    im = im.crop((0, 0, x1 - x0, Image.open(os.path.join(OUT, pid, file)).height))
    d = ImageChops.difference(im, Image.new('RGB', im.size, im.getpixel((2, 2)))).convert('L').point(lambda v: 255 if v > 40 else 0)
    return im.crop(d.getbbox())


def screens(pid, items, top, bottom, name='card', W=W, H=H):
    """실제 앱 화면을 앞뒤로 겹쳐 놓은 카드 — items: (그림, 폭, x, y, 모서리 반지름) 뒤에서부터. 두 칸짜리 대표작 타일은 가로(card-wide)"""
    c = Image.new('RGB', (1, H))
    mix = lambda t: tuple(round(p + (q - p) * t) for p, q in zip(top, bottom))
    for y in range(H):
        c.putpixel((0, y), mix(y / H))
    c = c.resize((W, H))
    for im, w, x, y, r in items:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        m = Image.new('L', (im.width * 2, im.height * 2), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, m.width - 1, m.height - 1), r * 2, fill=255)
        m = m.resize(im.size, Image.LANCZOS)
        sh = Image.new('L', (W, H), 0)
        sh.paste(m, (x, y + 22))
        c.paste((0, 0, 0), mask=sh.filter(ImageFilter.GaussianBlur(34)).point(lambda v: round(v * 0.6)))
        c.paste(im, (x, y), m)
    save(pid, c, name)


if __name__ == '__main__':
    car(); drone(); excel()
    crop('walker-e-locomotion', (62, 0, 782, 900), 0.74, 170)
    crop('yaw-optical-flow', (330, 36, 786, 606))
    shot = lambda pid, f: Image.open(os.path.join(OUT, pid, f)).convert('RGB')
    screens('sharemate', [(shot('sharemate', '01.webp'), 1080, 44, 130, 26), (phone('sharemate', '07.webp', 30, 540), 420, 480, 330, 52)], (30, 58, 104), (10, 16, 30))
    screens('sharemate', [(shot('sharemate', '02.webp'), 1120, 70, 130, 26), (phone('sharemate', '07.webp', 30, 540), 300, 1230, 170, 40)], (30, 58, 104), (10, 16, 30), 'card-wide', 1600, 930)
    screens('unibee', [(shot('unibee', '01.webp'), 1040, 44, 130, 26), (phone('unibee', '02.webp', 30, 550), 420, 480, 330, 48)], (92, 70, 18), (18, 15, 8))
    screens('tamratamrak', [(phone('tamratamrak', '03.webp', 1060, 1580), 440, 60, 130, 48), (phone('tamratamrak', '01.webp', 20, 540), 440, 452, 290, 48)], (150, 66, 22), (22, 12, 10))
    crop('golmok-tycoon', (470, 0, 1190, 900))
