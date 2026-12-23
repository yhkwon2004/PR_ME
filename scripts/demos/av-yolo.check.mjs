export default (d, data, near) => {
  const r = d.run();
  const e = data.expect;
  const str = (a) => a.map((c) => c || '-').join('');
  return [
    ['상자 수', r.all.length === 845, r.all.length],
    ['τ를 넘은 후보', r.first.cands.length === e.n_cand && r.first.cands.every((c, i) => near(c.score, e.cands[i][4], 1e-3) && c.cls === e.cands[i][5] && c.box.every((v, j) => near(v, e.cands[i][j], 0.05)))],
    ['NMS 뒤', r.first.keep.length === e.n_keep, r.first.keep.length],
    ['점수', near(r.first.keep[0].score, e.score, 1e-3), r.first.keep[0].score],
    ['거리 Ẑ', near(d.distance(r.first.keep[0].box), e.z, 1), d.distance(r.first.keep[0].box)],
    ['참값과 IoU', near(d.iou(r.first.keep[0].box, e.truth), e.iou_truth, 1e-3)],
    ['20프레임 라벨', str(r.raw) === e.raw, str(r.raw)],
    ['20프레임 투표', str(r.voted) === e.voted, str(r.voted)],
  ];
};
