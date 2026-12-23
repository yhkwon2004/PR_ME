export default (d, data, near) => {
  const same = (r, e) => [
    ['완료 · 시각', r.done === e.done && near(r.t_end, e.t_end, 1e-6), r.t_end],
    ['비행 거리', near(r.flown, e.flown, 1e-4), r.flown],
    ['최대 |r|', near(r.maxR, e.max_r, 1e-6), r.maxR],
    ['전환', r.switches.length === e.switches.length && r.switches.every((s, k) => s[0] === e.switches[k][0] && near(s[1], e.switches[k][1], 1e-6) && near(s[2], e.switches[k][2], 1e-4))],
    ['끝 위치', r.p_end.every((x, k) => near(x, e.p_end[k], 1e-9))],
    ['궤적', e.trace.every((row, k) => row.every((x, j) => near(x, r.tr[k * e.every][j], j === 1 || j === 2 ? 2e-9 : 1e-4)))],
  ];
  const a = d.follow(true);
  const b = d.follow(false);
  return [
    ...same(a, data.expect.wrap).map(([n, ...x]) => [`wrap 있음 ${n}`, ...x]),
    ...same(b, data.expect.raw).map(([n, ...x]) => [`wrap 없음 ${n}`, ...x]),
    ['첫 오차', near(a.tr[0][4], data.expect.e0[0], 1e-9) && near(b.tr[0][4], data.expect.e0[1], 1e-9)],
    ['wrap 없음 남은 거리', near(d.navTo(b.p_end, data.mission[0])[0], data.expect.d_raw, 1e-3)],
    ['경계 각', d.wrap180(-180) === 180 && d.wrap180(180) === 180 && d.wrap180(540) === 180 && d.wrap180(190) === -170],
  ];
};
