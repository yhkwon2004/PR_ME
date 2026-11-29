// 용어집(/glossary) 데이터 — 본문(glossary.json — 원리 · 수식 · 예시 · 참고 문헌까지 약 180KB)은 용어집에 들어설 때만 받는다
// (site.js apply가 기다린다 — algos.js와 같은 방식, 필름 첫 화면의 짐을 늘리지 않게). 처음부터 아는 것은 작은 색인
// (glossary-index.json — 용어 수 · 칩에 쓰는 짧은 이름 · 프로젝트마다 쓰인 용어)뿐: 보기 전환 탭의 수와 기술 노트 끝의 '이 프로젝트의 용어' 칩.
// 두 파일 모두 node scripts/glossary.mjs가 검사 · 정렬해 쓴다(README '용어집')
import INDEX from './glossary-index.json';

// 분야 — 순서는 scripts/glossary.mjs의 CATS와 같다. short: 칩 · 목차의 짧은 이름, ko: 구획 제목
export const GL_CATS = [
  {
    id: 'ai',
    short: 'AI',
    ko: 'AI · 머신러닝',
    en: 'AI · MACHINE LEARNING',
    lead: '신경망의 구조와 학습(합성곱 · 활성화 · 손실 · 역전파), 보는 AI(검출 · 분할 · 포즈), 만들고 말하는 AI(GAN · TTS · LLM), 기기 안의 추론',
  },
  {
    id: 'robotics',
    short: '로봇',
    ko: '로봇 · 자율주행',
    en: 'ROBOTICS · AUTONOMY',
    lead: '로봇 소프트웨어(ROS 2 · Nav2), 위치 추정과 지도(SLAM · AMCL), 경로 계획과 추종 제어(A* · Pure Pursuit · PID), 센서 · 드론 · 보행 · 자세 평가',
  },
  {
    id: 'systems',
    short: '시스템',
    ko: '시스템 · 하드웨어 · 소프트웨어',
    en: 'SYSTEMS · HARDWARE · SOFTWARE',
    lead: '신호를 재고 거르는 회로와 통계(로드셀 · ADC · 칼만 필터 · FFT), 기기를 잇는 통신(MQTT · IoT), 웹 · 앱 · 데이터, 열 · 에너지 장치와 만들기(CAD · 3D 프린팅)',
  },
];

export const GLOSSARY_COUNT = INDEX.count;
export const termLabel = (id) => INDEX.labels[id] || id;
// 프로젝트 하나에 쓰인 용어(용어집 순서 — 분야 → 용어) — [{ id, label }]
export const termsOf = (pid) => (INDEX.projects[pid] || []).map((id) => ({ id, label: termLabel(id) }));

let data = null;
export const glossaryReady = () => !!data;
export const glossaryData = () => data;
export const loadGlossary = () => (data ? Promise.resolve(data) : import('./glossary.json').then((m) => (data = m.default)));
