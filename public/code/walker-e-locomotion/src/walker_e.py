"""Articulation configuration for the UBTECH Walker E (Walker TienKung, "tiangong2pro" URDF).

The USD is generated from UBTECH's official URDF
(https://github.com/UBTECH-Robot/Walker_TienKung_URDF) by ``scripts/convert_walker_e.ps1``
and written to ``assets/data/walker_e``. It is not committed to Git.

Joint layout (29 actuated DoF):
  legs   : hip_roll/pitch/yaw, knee_pitch, ankle_pitch/roll   x2 (left ``_l``, right ``_r``)
  waist  : body_yaw_joint
  head   : head_yaw/pitch/roll
  arms   : shoulder_pitch/roll/yaw, elbow_pitch/yaw, wrist_pitch/roll   x2

Actuator gains for the legs and arms follow UBTECH's TienKung-Lab (BSD-3-Clause), which
was validated on the real robot. Effort and velocity limits come from the URDF.
"""

from __future__ import annotations

from pathlib import Path

from isaaclab_newton.sim.schemas import NewtonArticulationCfg
from isaaclab_physx.sim.schemas import PhysxArticulationCfg, PhysxRigidBodyCfg

import isaaclab.sim as sim_utils
from isaaclab.actuators import ImplicitActuatorCfg
from isaaclab.assets.articulation import ArticulationCfg

WALKER_E_ASSETS_DIR = Path(__file__).resolve().parent / "data" / "walker_e"
"""Directory the converted USD is written to."""


def _find_usd() -> str:
    """Return the converted robot USD (the importer names the file after the URDF robot name)."""
    # importer 3.0 layout: <out>/tiangong2.0_pro_urdf/tiangong2.0_pro_urdf.usda (+ payloads/)
    candidates = [p for p in WALKER_E_ASSETS_DIR.rglob("*.usd*") if "payloads" not in p.parts]
    if not candidates:
        # Keep a deterministic path so the error message points at the right place.
        return str(WALKER_E_ASSETS_DIR / "tiangong2.0_pro_urdf" / "tiangong2.0_pro_urdf.usda")
    # prefer the shallowest match (the interface layer)
    candidates.sort(key=lambda p: (len(p.parts), str(p)))
    return str(candidates[0])


WALKER_E_USD_PATH = _find_usd()

WALKER_E_CFG = ArticulationCfg(
    spawn=sim_utils.UsdFileCfg(
        usd_path=WALKER_E_USD_PATH,
        activate_contact_sensors=True,
        rigid_props=PhysxRigidBodyCfg(
            disable_gravity=False,
            retain_accelerations=False,
            linear_damping=0.0,
            angular_damping=0.0,
            max_linear_velocity=1000.0,
            max_angular_velocity=1000.0,
            max_depenetration_velocity=1.0,
        ),
        articulation_props=[
            PhysxArticulationCfg(
                enabled_self_collisions=False, solver_position_iteration_count=8, solver_velocity_iteration_count=4
            ),
            NewtonArticulationCfg(self_collision_enabled=False),
        ],
    ),
    init_state=ArticulationCfg.InitialStateCfg(
        # feet just touch the ground in the default crouch (measured: pelvis ~0.89 m); a higher spawn drops the robot
        pos=(0.0, 0.0, 0.9),
        joint_pos={
            "hip_pitch_.*_joint": -0.5,
            "knee_pitch_.*_joint": 1.0,
            "ankle_pitch_.*_joint": -0.5,
            "shoulder_roll_l_joint": 0.1,
            "shoulder_roll_r_joint": -0.1,
            "elbow_pitch_.*_joint": -0.3,
            # every other joint starts at 0.0
        },
        joint_vel={".*": 0.0},
    ),
    soft_joint_pos_limit_factor=0.9,
    actuators={
        "legs": ImplicitActuatorCfg(
            joint_names_expr=["hip_roll_.*_joint", "hip_pitch_.*_joint", "hip_yaw_.*_joint", "knee_pitch_.*_joint"],
            effort_limit_sim={
                "hip_roll_.*_joint": 180.0,
                "hip_pitch_.*_joint": 300.0,
                "hip_yaw_.*_joint": 180.0,
                "knee_pitch_.*_joint": 300.0,
            },
            velocity_limit_sim=15.6,
            stiffness={
                "hip_roll_.*_joint": 700.0,
                "hip_pitch_.*_joint": 700.0,
                "hip_yaw_.*_joint": 500.0,
                "knee_pitch_.*_joint": 700.0,
            },
            damping={
                "hip_roll_.*_joint": 10.0,
                "hip_pitch_.*_joint": 10.0,
                "hip_yaw_.*_joint": 5.0,
                "knee_pitch_.*_joint": 10.0,
            },
        ),
        "feet": ImplicitActuatorCfg(
            joint_names_expr=["ankle_pitch_.*_joint", "ankle_roll_.*_joint"],
            effort_limit_sim={"ankle_pitch_.*_joint": 55.0, "ankle_roll_.*_joint": 30.0},
            # TienKung-Lab's real-robot values (30 / 16.8) let the ankles give way under the body's lean
            # (sim check: ankle_pitch sagged 0.6 rad before the robot tipped). Stiffer ankles make balancing easier.
            stiffness={"ankle_pitch_.*_joint": 100.0, "ankle_roll_.*_joint": 50.0},
            damping={"ankle_pitch_.*_joint": 4.0, "ankle_roll_.*_joint": 2.5},
        ),
        "waist": ImplicitActuatorCfg(
            joint_names_expr=["body_yaw_joint"],
            effort_limit_sim=91.0,
            velocity_limit_sim=9.2,
            stiffness=200.0,
            damping=5.0,
        ),
        "arms": ImplicitActuatorCfg(
            joint_names_expr=[
                "shoulder_pitch_.*_joint",
                "shoulder_roll_.*_joint",
                "shoulder_yaw_.*_joint",
                "elbow_pitch_.*_joint",
                "elbow_yaw_.*_joint",
            ],
            effort_limit_sim=35.0,
            velocity_limit_sim=5.2,
            stiffness={
                "shoulder_pitch_.*_joint": 60.0,
                "shoulder_roll_.*_joint": 20.0,
                "shoulder_yaw_.*_joint": 10.0,
                "elbow_pitch_.*_joint": 10.0,
                "elbow_yaw_.*_joint": 10.0,
            },
            damping={
                "shoulder_pitch_.*_joint": 3.0,
                "shoulder_roll_.*_joint": 1.5,
                "shoulder_yaw_.*_joint": 1.0,
                "elbow_pitch_.*_joint": 1.0,
                "elbow_yaw_.*_joint": 1.0,
            },
        ),
        "wrists_head": ImplicitActuatorCfg(
            joint_names_expr=["wrist_.*_joint", "head_.*_joint"],
            effort_limit_sim=6.3,
            velocity_limit_sim=7.5,
            stiffness=10.0,
            damping=0.5,
        ),
    },
)
"""Walker E, all 29 joints actuated with implicit PD drives."""
