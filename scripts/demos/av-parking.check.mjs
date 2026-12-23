export default (d, data, near) =>
  Object.entries(data.cases).flatMap(([id, c]) => {
    const r = d.simulate(c);
    const e = c.expect;
    const off = Math.max(...e.pose.map(([k, x, y]) => Math.hypot(r.F[k].pose[0] - x, r.F[k].pose[1] - y)));
    return [
      [`칸 ${id} 주기 수`, r.F.length - 1 === c.n, r.F.length - 1],
      [`칸 ${id} 단계 시각`, r.log.every(([t, s], i) => s === e.log[i][1] && near(t, e.log[i][0], 0.051)), JSON.stringify(r.log)],
      [`칸 ${id} 궤적(최대 차이 mm)`, off < 3, off],
      [`칸 ${id} 빈칸 폭`, near(r.width, e.width, 0.2), r.width],
      [`칸 ${id} 횡오차 정렬 전 → 후`, near(r.lat0, e.lat0, 2) && near(r.lat, e.lat, 2), [r.lat0, r.lat]],
      [`칸 ${id} 방향 · 정차 · OUT`, near(r.head, e.head, 0.05) && near(r.hold, e.hold, 0.051) && r.out === e.out, [r.head, r.hold, r.out]],
    ];
  });
