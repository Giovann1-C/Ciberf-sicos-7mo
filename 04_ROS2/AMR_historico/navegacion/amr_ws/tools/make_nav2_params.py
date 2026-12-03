#!/usr/bin/env python3
"""Genera amr_navigation/config/nav2.yaml a partir del nav2_params.yaml de la
instalacion de Nav2 (Jazzy) con los cambios para base mecanum omnidireccional.

    python3 make_nav2_params.py ../src/amr_navigation/config/nav2.yaml

Se genera (en vez de copiar a mano) para heredar todos los parametros validos de la
version instalada. Los comentarios del original no se conservan.
"""
import sys

import yaml

SRC = "/opt/ros/jazzy/share/nav2_bringup/params/nav2_params.yaml"

# Huella del robot: chasis 0.60 x 0.50 + ruedas a +-0.28 (provisional, ver URDF)
FOOTPRINT = "[[0.32, 0.32], [0.32, -0.32], [-0.32, -0.32], [-0.32, 0.32]]"
VMAX = (0.5, 0.5, 1.0)       # vx, vy, wz maximos [m/s, m/s, rad/s]


def main(out):
    p = yaml.safe_load(open(SRC))

    # Localizacion: modelo de movimiento omni
    p["amcl"]["ros__parameters"]["robot_model_type"] = "nav2_amcl::OmniMotionModel"

    # Pose inicial (la misma que usa fake_lidar en simulacion; en el robot real, ponla en rviz)
    am = p["amcl"]["ros__parameters"]
    am["set_initial_pose"] = True
    am["initial_pose"] = {"x": 1.0, "y": 1.0, "z": 0.0, "yaw": 0.0}

    # Controlador local MPPI con modelo omni
    c = p["controller_server"]["ros__parameters"]["FollowPath"]
    assert c["plugin"] == "nav2_mppi_controller::MPPIController", c["plugin"]
    c["motion_model"] = "Omni"
    c["vx_max"], c["vy_max"], c["wz_max"] = VMAX
    c["vx_min"] = -VMAX[0]
    c["visualize"] = False                # ahorra CPU en la NUC
    c["batch_size"] = 1000                # i3-7100U: mitad de muestras que el default
    # Con huella rectangular en el costmap, el critico de costo debe usarla tambien
    # (si no, Nav2 avisa "Inconsistent configuration" y el robot se atasca en pasos estrechos)
    c["CostCritic"]["consider_footprint"] = True

    # PreferForwardCritic penaliza ir de lado: no tiene sentido en holonomico
    c["critics"] = [x for x in c["critics"] if x != "PreferForwardCritic"]

    # Suavizador de velocidad: permitir vy
    v = p["velocity_smoother"]["ros__parameters"]
    v["max_velocity"] = [VMAX[0], VMAX[1], VMAX[2]]
    v["min_velocity"] = [-VMAX[0], -VMAX[1], -VMAX[2]]
    v["max_accel"] = [1.0, 1.0, 2.0]
    v["max_decel"] = [-1.0, -1.0, -2.0]

    # Huella en ambos costmaps (en lugar de robot_radius)
    for name in ("local_costmap", "global_costmap"):
        r = p[name][name]["ros__parameters"]
        r.pop("robot_radius", None)
        r["footprint"] = FOOTPRINT
    p["collision_monitor"]["ros__parameters"]["base_frame_id"] = "base_footprint"

    # El default (20 ms) para que el controlador acepte la meta es muy corto: el primer
    # ciclo de MPPI tarda mas, y mas aun en la NUC (i3). Sin esto la meta falla al azar.
    b = p["bt_navigator"]["ros__parameters"]
    b["default_server_timeout"] = 500
    b["wait_for_service_timeout"] = 5000

    # Tolerancias de meta algo mas holgadas para la primera calibracion
    g = p["controller_server"]["ros__parameters"]["general_goal_checker"]
    g["xy_goal_tolerance"], g["yaw_goal_tolerance"] = 0.10, 0.15

    with open(out, "w") as f:
        f.write("# GENERADO por tools/make_nav2_params.py: no editar a mano, edita el script.\n")
        yaml.safe_dump(p, f, sort_keys=False, default_flow_style=None)
    print("escrito", out)


if __name__ == "__main__":
    main(sys.argv[1])
