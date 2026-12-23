export default (d, data, near) =>
  data.sessions.flatMap(({ id }, i) => {
    const r = d.run(id);
    const e = data.expect[i];
    return [
      [`${id} 피크 주파수`, near(r.fPeak, e.f_peak, 1e-9), r.fPeak],
      [`${id} 반응 지연`, near(r.lat, e.latency, 1e-9), r.lat],
      [`${id} |X(f)| 0–40칸`, e.mag.every((v, f) => near(r.X[f].mag, v, 0.01)), r.X[r.k].mag],
      [`${id} |X(0)| = T·μ`, near(r.X[0].mag, r.T * e.mu, 0.03), r.X[0].mag],
      [`${id} 피크는 25 Hz까지 최대`, r.X.length === 126 && r.X.every((q, f) => !f || q.mag <= r.X[r.k].mag)],
      [`${id} τ를 높이면 무응답`, r.none === e.none, r.none],
    ];
  });
