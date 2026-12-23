export default (d, data, near) =>
  Object.entries(data.expect).flatMap(([k, e]) => {
    const r = d.decide(data.x[k]);
    return [
      [`${k} 가중합`, near(r.sums.at(-1), e.s, 1e-6), r.sums.at(-1)],
      [`${k} logit`, near(r.z, e.z, 1e-6), r.z],
      [`${k} P(AI)`, near(r.p, e.p, 1e-6), r.p],
      [`${k} 판정`, r.band === e.band, r.band],
    ];
  });
