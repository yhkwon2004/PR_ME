#!/usr/bin/env python3
"""기술 노트 구조도(도식)를 SVG로 그린다 — 상세 페이지 03 구조도 · 기술 풀이 그림과 발표 슬라이드의 '구조도' 장.

  pip install numpy matplotlib
  python3 scripts/tech-diagrams.py            # 전부
  python3 scripts/tech-diagrams.py huss iot   # 고른 것만 (이름 = scripts/diagrams/<이름>.py)

공용 도구는 scripts/diagrams/kit.py(서체 Pretendard · 글자는 윤곽선), 프로젝트마다 scripts/diagrams/<이름>.py의 build()가
public/media/diagrams/<프로젝트 id>-*.svg를 넓은 그림과 휴대폰 세로 화면용(-sm) 그림으로 함께 내보낸다.
그림의 사실(부품 · 단계 · 수치)은 briefs.json의 기술 노트와 같은 근거에서만 — 자료에 없는 것(펌웨어 · 플래너 종류 등)은 그리지 않는다.
"""
import importlib, os, sys

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'diagrams')
sys.path.insert(0, HERE)
import kit  # noqa: E402

# scripts/diagrams/ 안의 모듈(kit 말고) 전부 — 이름 순
NAMES = sorted(f[:-3] for f in os.listdir(HERE) if f.endswith('.py') and f != 'kit.py' and not f.startswith('_'))

if __name__ == '__main__':
    kit.start()
    for n in sys.argv[1:] or NAMES:
        importlib.import_module(n).build()
