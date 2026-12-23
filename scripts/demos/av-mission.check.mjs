export default (d, data, near) =>
  Object.entries(data.cases).flatMap(([id, c]) => {
    const r = d.simulate(c);
    const e = c.expect;
    const off = Math.max(...e.pose.map(([k, x, y]) => Math.hypot(r.F[k].pose[0] - x, r.F[k].pose[1] - y)));
    return [
      [`${id} 상태 전이 순서`, r.events.map((x) => x[2]).join() === e.events.map((x) => x[2]).join(), r.events.map((x) => x[2]).join()],
      [`${id} 전이 시각 · 위치`, r.events.every(([t, x], i) => near(t, e.events[i][0], 0.051) && near(x, e.events[i][1], 4)), JSON.stringify(r.events)],
      [`${id} 궤적(최대 차이 mm)`, off < 3, off],
      [`${id} 차선 변경`, r.changes === e.changes, r.changes],
      [`${id} 정지선 앞 거리`, near(r.stopGap, e.stop_gap, 3), r.stopGap],
      [`${id} 초록불 · 출발`, near(r.tGreen, e.t_green, 0.051) && near(r.tGo, e.t_go, 0.051), [r.tGreen, r.tGo]],
    ];
  });
