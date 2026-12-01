#!/usr/bin/env bash
# MoMa - rutina de demo (con ./start.sh corriendo en OTRA terminal):
#   ./demo.sh                    rutina "demo" una vez
#   ./demo.sh NOMBRE [VUELTAS]   otra rutina de demo_poses.yaml, VUELTAS veces
#   ./demo.sh ir POSICION        ir a una sola posicion
#   ./demo.sh grabar POSICION    guardar la posicion actual del brazo
#   ./demo.sh lista              ver posiciones y rutinas
#   ./demo.sh pinza              abrir, cerrar y abrir el gripper
# Ctrl+C detiene el brazo (la NXP queda bloqueada: ./cobot.sh recover).
WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source /opt/ros/jazzy/setup.bash
source "$WS/red.sh"
[ -f "$WS/install/setup.bash" ] && source "$WS/install/setup.bash"
exec python3 "$WS/tools/demo.py" "$@"
