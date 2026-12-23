export default (d, data, near) => {
  const { cal, s, probs } = d.run();
  const e = data.expect;
  return [
    ['v_n', near(cal.v, e.v_n, 1e-4), cal.v],
    ['감시 시작', cal.ready === e.t_ready, cal.ready],
    ['시도', cal.tries.every(([t, v, ok], k) => t === e.attempts[k][0] && near(v, e.attempts[k][1], 6e-4) && ok === e.attempts[k][2])],
    ['상태 열', s.map((x) => '-0+'[x + 1]).join('') === e.states],
    ['CNN 판정', probs.filter(Boolean).map((p) => 'nro'[p.indexOf(Math.max(...p))]).join('') === e.labels],
  ];
};
