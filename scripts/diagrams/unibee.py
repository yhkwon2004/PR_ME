"""유니비(unibee) — 공고가 들어와 화면 · 알림 · 대화방으로 나가는 길.

  unibee-arch.svg / -arch-sm.svg
      공공 출처 2곳 · AI 에이전트 묶음 → 검사 → 저장소 ┐
      저장소 파일(JSON) ───────────────────────────→ 합치기 → 합친 목록 → 공고 화면 · 마감 캘린더 / 알림 / 대화방 글

사실의 근거(yhkwon2004/unibee 3fc10d4): lib/sources.ts(출처 2곳), lib/refresh.ts(실패한 출처는 기존 공고 유지), lib/pickle.ts(planPickleImport ·
visibleContests, 묶음 30건), lib/store.ts(Vercel Blob), app/data.ts(캐시 태그), lib/push.ts, lib/bot-commands.ts, vercel.json(매일 한 번).
"""
import kit
from kit import INK, INK2, TINT

MS, SS = 15, 13.5


def box(ax, x, y, w, h, main, subs=(), tint='sage', solid=True, ms=MS, ss=SS):
    kit.block(ax, x, y, w, h, [(main, ms, 700, INK)] + [(s, ss, 500, INK2) for s in subs], tint, solid=solid)
    return (x, y, w, h)


def mid(b):
    return b[1] + b[3] / 2


def arch_wide():
    W, H = 1096, 552
    fig, ax = kit.canvas(W, H)
    kit.module(ax, 10, 10, 226, 330, '공고가 들어오는 곳', 'honey')
    l1 = box(ax, 26, 56, 194, 76, '공공 출처 2곳', ['매일 한 번 읽기'], 'honey', False)
    l2 = box(ax, 26, 152, 194, 76, 'AI 에이전트 묶음', ['한 번에 30건까지'], 'honey', False)
    l3 = box(ax, 26, 248, 194, 76, '저장소 파일', ['직접 정리한 JSON'], 'honey', False)
    kit.module(ax, 10, 408, 226, 134, '단체 채팅방', 'plum')
    l4 = box(ax, 26, 458, 194, 70, '봇 스크립트', ['받은 글만 전달'], 'plum', False)

    kit.module(ax, 296, 10, 480, 532, '유니비 서버', 'sage', sub='Next.js')
    a1 = box(ax, 314, 56, 206, 76, '목록 읽기', ['실패한 출처는 옛 공고 유지'], 'sage')
    a2 = box(ax, 314, 152, 206, 76, '겹침 판정', ['갱신 · 건너뜀 · 새 공고'], 'sage')
    b1 = box(ax, 566, 104, 192, 76, '공고 저장소', ['Vercel Blob'], 'sage')
    b2 = box(ax, 566, 248, 192, 76, '합치기', ['원문 주소 기준'], 'sage')
    b3 = box(ax, 566, 352, 192, 76, '합친 공고 목록', ['화면에는 캐시로 보냄'], 'sage')
    a4 = box(ax, 314, 455, 206, 76, '대화방 글 만들기', ['명령 해석 · 답 · 공지'], 'sage', False)
    b4 = box(ax, 566, 455, 192, 76, '알림 고르기', ['처음 본 공고 · 곧 마감'], 'sage', False)

    kit.module(ax, 852, 10, 234, 532, '사용자', 'blue')
    r1 = box(ax, 868, 56, 202, 268, '공고 화면', ['목록 · 필터 · 정렬', '상세 · 원문 · 신청', '캘린더 추가 · 공유', '고른 조건은 주소에 남음', '끊기면 마지막 화면'], 'blue', False)
    r2 = box(ax, 868, 352, 202, 76, '마감 캘린더', ['하트를 누른 공고만'], 'blue', False)
    r3 = box(ax, 868, 455, 202, 76, '앱 알림', ['새 공고 · 전날 · 당일'], 'blue', False)

    for l, a in ((l1, a1), (l2, a2)):
        kit.arrow(ax, [(l[0] + l[2], mid(l)), (a[0], mid(l))])
    for a, y in ((a1, mid(b1) - 14), (a2, mid(b1) + 14)):
        kit.arrow(ax, [(a[0] + a[2], mid(a)), (543, mid(a)), (543, y), (b1[0], y)])
    kit.arrow(ax, [(l3[0] + l3[2], mid(l3)), (b2[0], mid(l3))])
    cb = b1[0] + b1[2] / 2
    for p, q in ((b1, b2), (b2, b3), (b3, b4)):
        kit.arrow(ax, [(cb, p[1] + p[3]), (cb, q[1])])
    ca = a4[0] + a4[2] / 2
    kit.arrow(ax, [(b3[0], mid(b3)), (ca, mid(b3)), (ca, a4[1])])
    plum, blue = TINT['plum'][0], TINT['blue'][0]
    kit.arrow(ax, [(a4[0], mid(a4)), (l4[0] + l4[2], mid(a4))], color=plum, both=True)
    kit.arrow(ax, [(b3[0] + b3[2], mid(b3)), (r2[0], mid(b3))], color=blue)
    kit.arrow(ax, [(b3[0] + b3[2], mid(b3)), (814, mid(b3)), (814, mid(r1)), (r1[0], mid(r1))], color=blue)
    kit.arrow(ax, [(b4[0] + b4[2], mid(b4)), (r3[0], mid(b4))], color=blue)
    kit.save(fig, 'unibee-arch.svg')


def arch_small():
    W, H = 360, 960
    fig, ax = kit.canvas(W, H)
    X, HW = 22, 151
    R = X + HW + 14
    cl, cr = X + HW / 2, R + HW / 2
    kit.module(ax, 6, 6, 348, 182, '공고가 들어오는 곳', 'honey')
    box(ax, X, 46, HW, 60, '공공 출처 2곳', ['매일 한 번'], 'honey', False)
    box(ax, R, 46, HW, 60, 'AI 에이전트 묶음', ['30건까지'], 'honey', False)
    box(ax, R, 116, HW, 58, '저장소 파일', ['직접 정리한 JSON'], 'honey', False)

    kit.module(ax, 6, 222, 348, 474, '유니비 서버', 'sage', sub='Next.js')
    box(ax, X, 264, HW, 64, '목록 읽기', ['실패하면 옛 공고'], 'sage')
    box(ax, R, 264, HW, 64, '겹침 판정', ['갱신 · 건너뜀 · 새'], 'sage')
    box(ax, X, 366, 316, 58, '공고 저장소', ['Vercel Blob'], 'sage')
    box(ax, X, 456, 316, 58, '합치기', ['원문 주소 기준'], 'sage')
    box(ax, X, 546, 316, 50, '합친 공고 목록', [], 'sage')
    box(ax, X, 628, HW, 56, '대화방 글', ['답 · 공지'], 'sage', False)
    box(ax, R, 628, HW, 56, '알림 고르기', ['새 공고 · 마감'], 'sage', False)
    # 들어오는 곳 → 서버: 왼쪽 열은 곧장, 오른쪽 열은 아래 상자를 비켜 바깥으로
    kit.arrow(ax, [(164, 106), (164, 264)])
    kit.arrow(ax, [(R, 76), (R - 7, 76), (R - 7, 244), (cr, 244), (cr, 264)])
    # 저장소 파일은 서버의 저장소를 거치지 않고 바로 합치기로
    kit.arrow(ax, [(R + HW, 145), (347, 145), (347, 485), (338, 485)])
    for x in (cl, cr):
        kit.arrow(ax, [(x, 328), (x, 366)])
    kit.arrow(ax, [(180, 424), (180, 456)])
    kit.arrow(ax, [(180, 514), (180, 546)])
    for x in (cl, cr):
        kit.arrow(ax, [(x, 596), (x, 628)])
    plum, blue = TINT['plum'][0], TINT['blue'][0]
    kit.arrow(ax, [(cl, 696), (cl, 730)], color=plum, both=True)
    kit.arrow(ax, [(cr, 696), (cr, 730)], color=blue)
    kit.module(ax, 6, 730, 170, 110, '단체 채팅방', 'plum')
    box(ax, 20, 770, 142, 56, '봇 스크립트', ['받은 글만 전달'], 'plum', False)
    kit.module(ax, 184, 730, 170, 224, '사용자', 'blue')
    box(ax, 198, 770, 142, 50, '앱 알림', [], 'blue', False)
    box(ax, 198, 830, 142, 50, '공고 화면', [], 'blue', False)
    box(ax, 198, 890, 142, 50, '마감 캘린더', [], 'blue', False)
    kit.save(fig, 'unibee-arch-sm.svg')


def build():
    arch_wide()
    arch_small()
