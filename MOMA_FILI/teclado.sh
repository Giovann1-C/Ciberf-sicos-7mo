#!/usr/bin/env bash
# MoMa - mover las ruedas con el teclado (con ./start.sh corriendo en OTRA terminal):
#   ./teclado.sh                 velocidad normal (0.15 m/s, 0.5 rad/s, igual que Nav2)
#   ./teclado.sh 0.10 0.3        otra velocidad: lineal (m/s) y giro (rad/s)
# Esta terminal debe quedar SELECCIONADA: las teclas solo llegan aqui.
#   i = adelante   , = atras   j / l = girar   k = parar
#   Shift + J / L = de lado (omnidireccional)   Shift + U O M > = diagonales   q / z = mas / menos rapido
# Se puede usar junto con el control de Xbox (el control solo manda mientras se mantiene LB).
# Al soltar las teclas el robot frena solo (el puente de ruedas manda cero a los 0.5 s).
WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source /opt/ros/jazzy/setup.bash
source "$WS/red.sh"
[ -f "$WS/install/setup.bash" ] && source "$WS/install/setup.bash"
ros2 pkg prefix teleop_twist_keyboard >/dev/null 2>&1 \
    || { echo "Falta el paquete: sudo apt install ros-jazzy-teleop-twist-keyboard"; exit 1; }
exec ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -p speed:="${1:-0.15}" -p turn:="${2:-0.5}"
