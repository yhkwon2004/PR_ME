import { readFileSync } from 'node:fs';

const nav = JSON.parse(readFileSync(new URL('../../src/demos/data/nav2-astar.json', import.meta.url), 'utf8'));
export default (d, data, near) => {
  const { P, sweep } = d.run();
  return [
    ['경로 = A* 결과', data.path === nav.expect.path && P.length === data.path.length + 1],
    ...d.L_DS.flatMap((l) => {
      const r = sweep[l];
      const e = data.expect[l];
      return [
        [`l_d ${l} 걸음 수`, r.steps === e.steps && r.reached === e.reached, r.steps],
        [`l_d ${l} 최대 오차`, near(r.maxE, e.max_e, 1e-6), r.maxE],
        [`l_d ${l} 평균 오차`, near(r.meanE, e.mean_e, 1e-6), r.meanE],
        [`l_d ${l} 최대 곡률`, near(r.maxK, e.max_k, 1e-6), r.maxK],
        [`l_d ${l} 궤적`, e.traj.every((q, k) => q.every((v, j) => near(v, r.traj[k * 60][j], 2e-6)))],
      ];
    }),
  ];
};
