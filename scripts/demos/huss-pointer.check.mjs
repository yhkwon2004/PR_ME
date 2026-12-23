export default (d, data) => {
  const { shape, P, V, t, cells, G, L, acts, lines, used, outside } = d.run();
  const e = data.expect;
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  return [
    ['배열 크기', same(shape, e.shape), shape],
    ['인물 축', same(P, e.P), P],
    ['시간 칸', same(t, e.t), t],
    ['칸 내용', same(cells.map(([i, c]) => [i, c.map((v) => [v.e, v.k, v.a, v.b, v.w])]), e.cells)],
    ['관계도', same(G, e.G), JSON.stringify(G)],
    ['행위 글', same(acts, e.acts), acts],
    ['타임라인', same(L, e.L), JSON.stringify(L)],
    ['타임라인 글', same(lines, e.lines) && same(lines, data.sents.map(([s]) => s)), lines],
    ['출력 ⊆ 입력', used === e.used && outside === e.outside && V.length === used, `${used}/${outside}`],
  ];
};
