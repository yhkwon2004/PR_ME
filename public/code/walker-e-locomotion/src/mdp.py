"""Walker E specific MDP terms."""

from __future__ import annotations

from typing import TYPE_CHECKING

import torch

from isaaclab.managers import SceneEntityCfg

if TYPE_CHECKING:
    from isaaclab.envs import ManagerBasedRLEnv


def root_height_above_terrain_below(
    env: ManagerBasedRLEnv,
    minimum_height: float,
    asset_cfg: SceneEntityCfg = SceneEntityCfg("robot"),
    sensor_name: str = "height_scanner",
) -> torch.Tensor:
    """Terminate when the root is closer than ``minimum_height`` to the ground below it.

    Isaac Lab's ``root_height_below_minimum`` uses the world z, which is wrong on rough terrain
    (a pit or stair cell starts far below z=0 and every episode ended after a few steps).
    Here the ground level is the mean of the height scanner's ray hits; without a scanner
    (flat plane) it falls back to the environment origin.
    """
    asset = env.scene[asset_cfg.name]
    root_z = asset.data.root_pos_w.torch[:, 2]
    ground_z = env.scene.env_origins[:, 2]
    if sensor_name in env.scene.keys():
        hits_z = env.scene[sensor_name].data.ray_hits_w.torch[..., 2]
        finite = torch.isfinite(hits_z)
        count = finite.sum(dim=1)
        mean_hit = torch.where(finite, hits_z, torch.zeros_like(hits_z)).sum(dim=1) / count.clamp(min=1)
        ground_z = torch.where(count > 0, mean_hit, ground_z)
    return (root_z - ground_z) < minimum_height
