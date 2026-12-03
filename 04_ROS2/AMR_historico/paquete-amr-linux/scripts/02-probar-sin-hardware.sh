#!/usr/bin/env bash
# Prueba TODO el camino sin hardware:  /cmd_vel -> puente ROS 2 -> firmware simulado (el mismo C de la FRDM)
#   -> RoboClaw simulados -> ruedas -> /odom.
# Uso:  bash scripts/02-probar-sin-hardware.sh
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
FAIL=0
ok()   { echo "  [OK]   $*"; }
bad()  { echo "  [FALLA] $*"; FAIL=1; }

echo "== 1) Firmware en C para PC: compila y corre sus pruebas =="
( cd firmware/port/posix && make -s clean && make -s ) && ok "compila (-Werror)" || { bad "no compila"; exit 1; }
( cd firmware/port/posix && ./test_core | tail -2 ) && ok "test_core"
python3 firmware/tools/test_bringup_sim.py firmware/port/posix/amr_fw_sim 2>&1 | tail -3

echo "== 2) Workspace ROS 2: compila y pruebas unitarias =="
set +u; source /opt/ros/jazzy/setup.bash
( cd amr_ws && colcon build --symlink-install 2>&1 | tail -3 ) && ok "colcon build"
set +u; source amr_ws/install/setup.bash
( cd amr_ws/src/amr_bridge && python3 -m pytest -q test 2>&1 | tail -2 )
( cd amr_ws/src/amr_mission && python3 -m pytest -q test 2>&1 | tail -2 )

echo "== 3) Integracion: puente real contra el firmware simulado =="
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-77}
LOG=$(mktemp -d)
./firmware/port/posix/amr_fw_sim --link /tmp/amr_mcu > "$LOG/fw.log" 2>&1 &
FW=$!
sleep 1
ros2 launch amr_bringup robot.launch.py port:=/tmp/amr_mcu > "$LOG/ros.log" 2>&1 &
LA=$!
sleep 4
# avanza 0.2 m/s durante 3 s, sin tocar nada mas
timeout 3 ros2 topic pub -r 20 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2}}" > /dev/null 2>&1
X=$(timeout 5 ros2 topic echo --once --field pose.pose.position.x /odom 2>/dev/null | head -1)
echo "  odom x tras 3 s a 0.2 m/s = ${X:-sin dato}  (esperado ~0.5 a 0.6)"
python3 - "${X:-nan}" <<'EOF' && ok "la odometria avanza" || bad "la odometria no avanza"
import sys
x = float(sys.argv[1]); sys.exit(0 if 0.3 < x < 0.8 else 1)
EOF
STAT=$(timeout 5 ros2 topic echo --once /diagnostics 2>/dev/null | grep -m1 "message:" || true)
echo "  /diagnostics: ${STAT:-sin dato}"
kill $LA $FW 2>/dev/null; wait 2>/dev/null
echo "  logs en $LOG"
echo
[ $FAIL = 0 ] && echo "TODO BIEN: el stack ROS 2 + firmware funciona sin hardware." || echo "HAY FALLAS: revisa arriba y $LOG"
exit $FAIL
