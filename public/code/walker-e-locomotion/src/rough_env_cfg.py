"""Walker E velocity tracking on rough terrain.

Built on Isaac Lab's shared locomotion environment (the same one used for Unitree H1/G1),
with body names, rewards and command ranges adapted to Walker E.
"""

from isaaclab.managers import RewardTermCfg as RewTerm
from isaaclab.managers import TerminationTermCfg as DoneTerm
from isaaclab.managers import SceneEntityCfg
from isaaclab.utils import configclass, replace

import isaaclab_tasks.core.velocity.mdp as mdp
from isaaclab_tasks.core.velocity.velocity_env_cfg import LocomotionVelocityRoughEnvCfg, RewardsCfg

from walker_e_lab.assets import WALKER_E_CFG

from . import mdp as walker_mdp

FEET = "ankle_roll_.*_link"
TORSO = "waist_yaw_link"
BASE = "pelvis"
NON_FOOT_BODIES = [BASE, TORSO, "hip_.*_link", "knee_.*_link", "shoulder_.*_link", "elbow_.*_link", "wrist_.*_link"]
# the pelvis stands ~0.9 m above the ground beneath it; below this the robot is sitting, kneeling or falling
MIN_PELVIS_HEIGHT = 0.6


@configclass
class WalkerERewards(RewardsCfg):
    """Reward terms for Walker E."""

    termination_penalty = RewTerm(func=mdp.is_terminated, weight=-200.0)
    # without a per-step bonus for staying up, the policy learned to end episodes early
    alive = RewTerm(func=mdp.is_alive, weight=0.5)
    lin_vel_z_l2 = None
    track_lin_vel_xy_exp = RewTerm(
        func=mdp.track_lin_vel_xy_yaw_frame_exp,
        weight=1.0,
        params={"command_name": "base_velocity", "std": 0.5},
    )
    track_ang_vel_z_exp = RewTerm(
        func=mdp.track_ang_vel_z_world_exp, weight=1.0, params={"command_name": "base_velocity", "std": 0.5}
    )
    feet_air_time = RewTerm(
        func=mdp.feet_air_time_positive_biped,
        weight=0.25,
        params={
            "command_name": "base_velocity",
            "sensor_cfg": SceneEntityCfg("contact_forces", body_names=FEET),
            "threshold": 0.4,
        },
    )
    feet_slide = RewTerm(
        func=mdp.feet_slide,
        weight=-0.25,
        params={
            "sensor_cfg": SceneEntityCfg("contact_forces", body_names=FEET),
            "asset_cfg": SceneEntityCfg("robot", body_names=FEET),
        },
    )
    # keep the ankles away from their limits
    dof_pos_limits = RewTerm(
        func=mdp.joint_pos_limits, weight=-1.0, params={"asset_cfg": SceneEntityCfg("robot", joint_names="ankle_.*")}
    )
    # joints that are not essential for walking should stay near their default pose
    joint_deviation_hip = RewTerm(
        func=mdp.joint_deviation_l1,
        weight=-0.2,
        params={"asset_cfg": SceneEntityCfg("robot", joint_names=["hip_yaw_.*", "hip_roll_.*"])},
    )
    joint_deviation_arms = RewTerm(
        func=mdp.joint_deviation_l1,
        weight=-0.2,
        params={"asset_cfg": SceneEntityCfg("robot", joint_names=["shoulder_.*", "elbow_.*", "wrist_.*"])},
    )
    joint_deviation_torso_head = RewTerm(
        func=mdp.joint_deviation_l1,
        weight=-0.1,
        params={"asset_cfg": SceneEntityCfg("robot", joint_names=["body_yaw_joint", "head_.*"])},
    )


@configclass
class WalkerERoughEnvCfg(LocomotionVelocityRoughEnvCfg):
    """Walker E velocity tracking on procedurally generated rough terrain."""

    rewards: WalkerERewards = WalkerERewards()

    def __post_init__(self):
        super().__post_init__()

        # Isaac Sim PhysX is the default here (the project is about Isaac Sim);
        # Newton can still be selected on the command line with ``physics=newton_mjwarp``.
        self.sim.physics.default = self.sim.physics.isaacsim_physx

        # 8 GB laptop GPU: keep the default env count modest (override with --num_envs)
        self.scene.num_envs = 1024

        # scene
        self.scene.robot = replace(WALKER_E_CFG, prim_path="{ENV_REGEX_NS}/Robot")
        # 0.5 rad per unit action made early random actions buckle the robot within ~0.5 s
        self.actions.joint_pos.scale = 0.25
        # the URDF importer puts every link under a "Geometry" scope (Robot/Geometry/pelvis)
        self.scene.height_scanner.prim_path = "{ENV_REGEX_NS}/Robot/Geometry/" + BASE
        # commands
        self.commands.base_velocity.vel_yaw_success_threshold = 0.8
        self.commands.base_velocity.marker_pos_offset = (0.0, 0.0, 1.0)
        self.commands.base_velocity.ranges.lin_vel_x = (0.0, 1.0)
        self.commands.base_velocity.ranges.lin_vel_y = (0.0, 0.0)
        self.commands.base_velocity.ranges.ang_vel_z = (-1.0, 1.0)
        # rewards
        self.rewards.undesired_contacts = None
        self.rewards.flat_orientation_l2.weight = -1.0
        self.rewards.dof_torques_l2.weight = 0.0
        self.rewards.action_rate_l2.weight = -0.005
        self.rewards.dof_acc_l2.weight = -1.25e-7
        # terminations: anything but the feet touching the ground counts as a fall.
        # (With only pelvis/torso contact the first policy learned to sit on the floor and "survive".)
        self.terminations.base_contact.params["sensor_cfg"].body_names = NON_FOOT_BODIES
        # backup checks that do not depend on contact detection: pelvis too low or body tipped over
        self.terminations.base_height = DoneTerm(
            func=walker_mdp.root_height_above_terrain_below, params={"minimum_height": MIN_PELVIS_HEIGHT}
        )
        self.terminations.bad_orientation = DoneTerm(func=mdp.bad_orientation, params={"limit_angle": 1.0})
        # events
        self.events.add_base_mass.params["asset_cfg"].body_names = TORSO
        self.events.reset_robot_joints.params["position_range"] = (1.0, 1.0)
        self.events.base_com = None
        self.events.base_external_force_torque.params["asset_cfg"].body_names = TORSO
