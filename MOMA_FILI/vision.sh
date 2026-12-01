#!/usr/bin/env bash
# MoMa - secuencia de la pieza por pasos, mientras corre ./start.sh (en OTRA terminal):
#   b = pose busqueda   Enter = buscar la pieza   p = pre-agarre   a = agarre
#   c = cerrar gripper  o = abrir   l = levantar     s = stop         q = salir
# Detalles y protecciones: tools/vision.py
WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source /opt/ros/jazzy/setup.bash
source "$WS/red.sh"
[ -f "$WS/install/setup.bash" ] && source "$WS/install/setup.bash"
exec python3 "$WS/tools/vision.py" "$@"
