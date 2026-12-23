export default (d, data, near) =>
  data.poses.flatMap(({ id }, i) => {
    const r = d.run(id);
    const e = data.expect[i];
    return [
      [`${id} 정수 px 키포인트`, r.KEYS.every((k, j) => r.whole[k][0] === e.kp[j * 2] && r.whole[k][1] === e.kp[j * 2 + 1])],
      [`${id} 한 프레임 각도`, r.one.every((v, j) => near(v, e.one[j], 1e-3)), r.one],
      [`${id} 30프레임 평균 각도`, r.avg.every((v, j) => near(v, e.avg[j], 0.02)), r.avg],
      [`${id} 부위 점수`, r.parts.join() === e.parts.join(), r.parts],
      [`${id} A · B · C`, r.A === e.A && r.B === e.B && r.C === e.C, [r.A, r.B, r.C]],
      [`${id} 등급`, r.grade === e.grade, r.grade],
    ];
  }).concat([
    ['캡처 기록', data.poses.map((p) => d.run(p.id).C).filter((c) => c >= 5).join() === data.captures.join()],
    ['192조합 범위', (() => {
      const all = [];
      for (let u = 1; u < 5; u++) for (let l = 1; l < 3; l++) for (let n = 1; n < 4; n++) for (let t = 1; t < 5; t++) for (let g = 1; g < 3; g++) all.push(d.tables([u, l, n, t, g])[2]);
      return all.length === 192 && Math.min(...all) === data.range[0] && Math.max(...all) === data.range[1];
    })()],
  ]);
