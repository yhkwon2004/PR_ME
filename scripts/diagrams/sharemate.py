"""SHAREMATE(sharemate) — 차량 앱 · 휴대폰 앱의 자료 흐름.

  sharemate-arch.svg / -arch-sm.svg
      차량 신호(기어 · 계기판 · 배터리 · 내비게이션) → 운행 상태 기계 → 운행일지 저장소 → 월간 정리 → Excel 5개 시트
      운전자: 주차 뒤 목적 확인 → 저장소
      휴대폰: 카드 승인 알림 · 명세서 → 카드 맞추기 → 저장소 / 화면 확인 · 입력 ↔ 연결 서버(TLS · 포트 9247) / QR 읽기 → 지문 확인

사실의 근거(yhkwon2004/sharemate-fleet-logbook b3fb7d6): app/build.gradle.kts, TripLogService.kt, TripLog.kt(advanceTrip),
TripLogRepository.kt, CardMatch.kt(70점 · 15점 차), SyncServer.kt · SyncProtocol.kt(포트 9247), PairingLink.kt, LogbookExcel.kt(시트 5개), README.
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
    # 왼쪽: 차량 신호 · 운전자
    kit.module(ax, 10, 10, 226, 330, '차량 신호', 'honey')
    s1 = box(ax, 26, 56, 194, 84, '기어', ['P · R · N · D', 'Android Automotive'], 'honey', False)
    s2 = box(ax, 26, 154, 194, 72, '계기판 · 배터리 · 연료', ['Pleos Vehicle SDK'], 'honey', False)
    s3 = box(ax, 26, 240, 194, 84, '주소 · 목적지 · 통행료', ['Pleos 내비게이션', 'NaviHelper'], 'honey', False)
    kit.module(ax, 10, 366, 226, 172, '운전자', 'plum')
    d1 = box(ax, 26, 410, 194, 110, '주차 뒤 목적 확인', ['출·퇴근 · 일반 업무 · 개인', '비용 추가'], 'plum', False)

    # 가운데: 차량 앱
    kit.module(ax, 296, 10, 452, 528, '차량 앱', 'sage', sub='기록의 원본')
    m1 = box(ax, 314, 56, 200, 84, '운행 상태 기계', ['열기 · 갱신', '저장 · 폐기'], 'sage')
    m2 = box(ax, 538, 56, 192, 84, '카드 맞추기', ['근거 점수 70점 이상', '2위와 15점 차'], 'sage')
    m3 = box(ax, 314, 194, 416, 78, '운행일지 저장소', ['차량 안 JSON 파일 · 고칠 때마다 이력'], 'sage')
    m4 = box(ax, 314, 326, 200, 74, '월간 정리', ['업무사용비율 · 월 마감'], 'sage', False)
    m5 = box(ax, 538, 326, 192, 74, '연결 서버', ['TLS · 포트 9247'], 'sage', False)
    m6 = box(ax, 314, 448, 200, 72, 'Excel 5개 시트', ['검토용 자료'], 'sage', False)
    m7 = box(ax, 538, 448, 192, 72, 'QR 화면', ['주소 · 번호 · 인증서 지문'], 'sage', False)

    # 오른쪽: 휴대폰 앱
    kit.module(ax, 852, 10, 234, 528, '휴대폰 앱', 'blue')
    p1 = box(ax, 868, 52, 202, 92, '카드 결제', ['카드사 승인 알림', '명세서 CSV · XLSX'], 'blue', False)
    p2 = box(ax, 868, 194, 202, 206, '확인과 입력', ['차량 상태', '예약 신청', '운행 목적 · 경비', '월 기록 · Excel'], 'blue', False)
    p3 = box(ax, 868, 448, 202, 72, 'QR 읽기', ['인증서 지문 확인'], 'blue', False)

    # 신호 → 상태 기계(세로 길 하나로 모음)
    bx, my = 256, m1[1] + m1[3] / 2
    for s in (s1, s2, s3):
        y = s[1] + s[3] / 2
        kit.arrow(ax, [(s[0] + s[2], y), (m1[0], my)] if s is s1 else [(s[0] + s[2], y), (bx, y), (bx, my), (m1[0], my)])
    # 운전자 → 저장소
    ry = m3[1] + m3[3] / 2 + 14
    kit.arrow(ax, [(d1[0] + d1[2], 465), (276, 465), (276, ry), (m3[0], ry)], color=TINT['plum'][0])
    # 차량 앱 안
    for m in (m1, m2):
        cx = m[0] + m[2] / 2
        kit.arrow(ax, [(cx, m[1] + m[3]), (cx, m3[1])])
    kit.text(ax, m1[0] + m1[2] / 2 + 12, 172, '운행', SS, 600, INK2)
    kit.text(ax, m2[0] + m2[2] / 2 + 12, 172, '비용', SS, 600, INK2)
    c4, c5 = m4[0] + m4[2] / 2, m5[0] + m5[2] / 2
    kit.arrow(ax, [(c4, m3[1] + m3[3]), (c4, m4[1])])
    kit.arrow(ax, [(c5, m3[1] + m3[3]), (c5, m5[1])], both=True)
    kit.arrow(ax, [(c4, m4[1] + m4[3]), (c4, m6[1])])
    kit.arrow(ax, [(c5, m5[1] + m5[3]), (c5, m7[1])])
    # 차량 앱 ↔ 휴대폰 앱
    blue = TINT['blue'][0]
    gx = (748 + 852) / 2
    kit.arrow(ax, [(p1[0], my), (m2[0] + m2[2], my)], color=blue)
    kit.text(ax, gx, my - 10, '승인 내용', SS, 600, blue, ha='center')
    y5 = m5[1] + m5[3] / 2
    kit.arrow(ax, [(m5[0] + m5[2], y5), (p2[0], y5)], color=blue, both=True)
    kit.text(ax, gx, y5 - 10, '기록 · 상태', SS, 600, blue, ha='center')
    kit.text(ax, gx, y5 + 22, '예약 · 확인', SS, 600, blue, ha='center')
    y7 = m7[1] + m7[3] / 2
    kit.arrow(ax, [(m7[0] + m7[2], y7), (p3[0], y7)], color=blue, ls=(0, (4, 3)))
    kit.text(ax, gx, y7 - 10, '첫 연결', SS, 600, blue, ha='center')
    kit.save(fig, 'sharemate-arch.svg')


def arch_small():
    W, H = 360, 952
    fig, ax = kit.canvas(W, H)
    ms, ss = 15, 13.5
    X, IW = 22, 316
    HW = 151
    kit.module(ax, 6, 6, 348, 172, '차량 신호', 'honey')
    box(ax, X, 46, HW, 54, '기어', ['P · R · N · D'], 'honey', False)
    box(ax, X + HW + 14, 46, HW, 54, '계기판 · 배터리', ['연료'], 'honey', False)
    box(ax, X, 110, IW, 54, '주소 · 목적지 · 통행료', ['Pleos 내비게이션'], 'honey', False)
    kit.arrow(ax, [(X + HW / 2, 178), (X + HW / 2, 252)])

    kit.module(ax, 6, 210, 348, 430, '차량 앱', 'sage')
    kit.text(ax, X + IW - 2, 241, '기록의 원본', ss, 500, MUTE, ha='right')
    a = box(ax, X, 252, HW, 76, '운행 상태 기계', ['열기 · 갱신', '저장 · 폐기'], 'sage')
    b = box(ax, X + HW + 14, 252, HW, 76, '카드 맞추기', ['70점 이상', '2위와 15점 차'], 'sage')
    s = box(ax, X, 366, IW, 62, '운행일지 저장소', ['차량 안 JSON 파일 · 수정 이력'], 'sage')
    for q in (a, b):
        cx = q[0] + q[2] / 2
        kit.arrow(ax, [(cx, q[1] + q[3]), (cx, s[1])])
    kit.text(ax, a[0] + a[2] / 2 + 10, 352, '운행', ss, 600, INK2)
    kit.text(ax, b[0] + b[2] / 2 + 10, 352, '비용', ss, 600, INK2)
    m = box(ax, X, 466, HW, 62, '월간 정리', ['비율 · 월 마감'], 'sage', False)
    v = box(ax, X + HW + 14, 466, HW, 62, '연결 서버', ['TLS · 포트 9247'], 'sage', False)
    e = box(ax, X, 562, HW, 62, 'Excel 5개 시트', ['검토용 자료'], 'sage', False)
    r = box(ax, X + HW + 14, 562, HW, 62, 'QR 화면', ['주소 · 번호 · 지문'], 'sage', False)
    cl, cr = X + HW / 2, X + HW + 14 + HW / 2
    kit.arrow(ax, [(cl, 428), (cl, 466)])
    kit.arrow(ax, [(cr, 428), (cr, 466)], both=True)
    kit.arrow(ax, [(cl, 528), (cl, 562)])
    kit.arrow(ax, [(cr, 528), (cr, 562)])

    blue = TINT['blue'][0]
    kit.arrow(ax, [(cr, 640), (cr, 696)], color=blue, both=True)
    kit.text(ax, cr - 14, 673, '기록 · 예약 · 승인 내용', ss, 600, blue, ha='right')
    kit.module(ax, 6, 696, 348, 250, '휴대폰 앱', 'blue')
    box(ax, X, 738, IW, 56, 'QR 읽기', ['인증서 지문 확인 뒤 연결'], 'blue', False)
    box(ax, X, 804, IW, 56, '카드 결제', ['카드사 승인 알림 · 명세서 CSV · XLSX'], 'blue', False)
    box(ax, X, 870, IW, 60, '확인과 입력', ['상태 · 예약 · 목적 · 경비 · 월 기록'], 'blue', False)
    kit.save(fig, 'sharemate-arch-sm.svg')


def build():
    arch_wide()
    arch_small()
