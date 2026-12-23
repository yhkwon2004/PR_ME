import { readFileSync } from 'node:fs';

// 원본 지도(P5)를 바로 읽어 식 (1)대로 나눈 칸: 254 → 0, 205 → -1, 0 → 100
function pgm() {
  const b = readFileSync(new URL('../../public/code/ros2-nav2/map.pgm', import.meta.url));
  const f = [];
  let i = 0;
  while (f.length < 4) {
    if (b[i] === 35) i = b.indexOf(10, i) + 1;
    else if (b[i] <= 32) i++;
    else {
      const s = i;
      while (b[i] > 32) i++;
      f.push(b.toString('latin1', s, i));
    }
  }
  return Array.from(b.subarray(i + 1, i + 1 + f[1] * f[2]), (v) => ({ 254: 0, 205: -1, 0: 100 })[v]);
}

export default (d, data, near) => {
  const t = performance.now();
  const { grid, c, d: dist, astar, dijkstra } = d.run();
  const ms = performance.now() - t;
  const e = data.expect;
  const ok = [...c].filter(Number.isFinite);
  const moves = astar.path.slice(1).map((v, k) => {
    const u = astar.path[k];
    const di = Math.floor(v / data.w) - Math.floor(u / data.w);
    const dj = (v % data.w) - (u % data.w);
    return d.MOVES.findIndex(([a, b]) => a === di && b === dj);
  });
  return [
    ['지도 칸 수', grid.length === data.w * data.h && grid.filter((x) => x === 0).length === e.free],
    ['지도가 map.pgm과 칸마다 같음', pgm().every((v, u) => v === grid[u])],
    ['통행 불가', c.filter((x, u) => grid[u] === 0 && x === Infinity).length === e.inscribed],
    ['비용 띠', ok.filter((x) => x > 1).length === e.band],
    ['비용 합', near(ok.reduce((a, x) => a + x, 0), e.cost_sum, 1e-6)],
    ['A* 확장', astar.n === e.n_astar, astar.n],
    ['Dijkstra 확장', dijkstra.n === e.n_dij, dijkstra.n],
    ['경로 비용', near(astar.g, e.g, 1e-9) && near(dijkstra.g, e.g, 1e-9), astar.g],
    ['경로', moves.join('') === e.path],
    ['경로 길이', near(astar.len, e.len, 1e-9), astar.len],
    ['최소 d', near(Math.min(...astar.path.map((u) => dist[u])), e.d_min, 1e-9)],
    ['계산 시간', ms < 1500, ms],
  ];
};
