export default (d, data) => {
  const E = d.load(data.events);
  const e = data.expect;
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const { pairs, conflicts } = d.checkConsistency(E, data.window);
  return [
    ['빈 칸', same(d.missingInfo(E, data.sixw), e.gaps), d.missingInfo(E, data.sixw).length],
    ['타임라인 순서', same(d.timeline(E).map((x) => x.id), e.order), d.timeline(E).map((x) => x.id)],
    ['모순 목록', same(conflicts, e.conflicts), JSON.stringify(conflicts)],
    ['정렬 불변식', pairs.every((x) => x.gap >= 0)],
  ];
};
