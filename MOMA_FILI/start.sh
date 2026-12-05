#!/usr/bin/env bash
# MoMa - arranca TODO el robot en una terminal: brazo + gripper + ruedas + Nav2 + LiDAR + IMU + camara
# + MoveIt + RViz.
#
#   ./start.sh arm_port:=/dev/serial/by-id/... wheel_port:=/dev/serial/by-id/... camera_device:=/dev/videoN
#   ./start.sh ... latch          STOP al terminar cada trayectoria del brazo (./cobot.sh recover)
#   ./start.sh ... full           ver la salida COMPLETA de ROS (sin filtro)
#   ./start.sh ... map            ademas MAPEO con slam_toolbox (guardar: ./save_map.sh nombre)
#   ./start.sh ... map_name:=nombre   usar un mapa guardado de maps/ (AMCL ubica al robot; Nav2 sobre el mapa)
#   ./start.sh build              solo recompilar (despues de cambiar algo en src/)
#   Extras:  lidar_port:=/dev/...  vel:=12  err_max:=1.0  collision:=false  xbox:=false (sin control de Xbox)
#   LiDAR por defecto: su ruta fija /dev/serial/by-id/usb-Silicon_Labs_CP2102_..._0001-if00-port0 (no cambia si el
#   USB se reconecta; /dev/ttyUSB0 si puede cambiar a ttyUSB1)
#
# Una falla, cancelacion o paro del brazo deja la NXP bloqueada: ./cobot.sh recover.
# Si se cierra el puente del brazo o el de ruedas, se apaga todo.
# La salida completa siempre queda en logs/ (se guardan las ultimas 15).
# Firmware requerido: brazo Tlaloc V3.1 (proyecto S32DS Tlaloc_Cobot); ruedas Motores_AMR_IMU.

WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LATCH="false"; SOLO_BUILD=0; COMPLETO=0; SLAM="false"; EXTRA=()
for a in "$@"; do
    case "$a" in
        latch) LATCH="true" ;;
        build) SOLO_BUILD=1 ;;
        full)  COMPLETO=1 ;;
        map)   SLAM="true" ;;
        *:=*)  EXTRA+=("$a") ;;
        *) echo "Argumento desconocido: $a  (mira la cabecera de start.sh)"; exit 1 ;;
    esac
done

if [ -t 1 ]; then V=$'\e[32m'; R=$'\e[31m'; A=$'\e[33m'; G=$'\e[90m'; N=$'\e[1m'; X=$'\e[0m'
else V=; R=; A=; G=; N=; X=; fi
ok()    { echo "  ${V}✔${X} $*"; }
falla() { echo "  ${R}✖ $*${X}"; exit 1; }
valor() { printf '%s\n' "${EXTRA[@]}" | sed -n "s/^$1:=//p" | tail -1; }

echo
echo "${N}  MoMa · brazo + gripper + ruedas + Nav2 + LiDAR + IMU + camara${X}"
echo "  ${G}──────────────────────────────────────────────${X}"

source /opt/ros/jazzy/setup.bash 2>/dev/null || falla "No encuentro ROS 2 Jazzy (/opt/ros/jazzy)"
source "$WS/red.sh"
python3 -c "import serial" 2>/dev/null || falla "Falta pyserial: sudo apt install python3-serial"
[ -x "$WS/vision_env/bin/python" ] && "$WS/vision_env/bin/python" -c "import onnxruntime" 2>/dev/null \
    || falla "Falta el entorno vision_env/ con onnxruntime (detector de la pieza): ver README, seccion Vision"
mkdir -p "$WS/logs"

# 1) Compilar si hace falta (salida a logs/build.log).
if [ "$SOLO_BUILD" = 1 ] || [ ! -f "$WS/install/setup.bash" ]; then
    printf "  … Compilando (colcon build)"
    INICIO=$SECONDS
    if (cd "$WS" && colcon build --symlink-install > "$WS/logs/build.log" 2>&1); then
        printf "\r"; ok "Compilado en $((SECONDS-INICIO)) s            "
    else
        printf "\r"; tail -20 "$WS/logs/build.log"; falla "colcon build fallo (log: logs/build.log)"
    fi
    [ "$SOLO_BUILD" = 1 ] && { echo; echo "  Listo. Ahora: ./start.sh arm_port:=... wheel_port:=... camera_device:=..."; exit 0; }
fi
source "$WS/install/setup.bash"

# 2) Los paquetes deben salir de ESTE workspace (no de otro cargado en ~/.bashrc).
PREF="$(ros2 pkg prefix moma_bringup 2>/dev/null)"
case "$PREF" in
    "$WS"/*) ok "Workspace $(basename "$WS")" ;;
    *) falla "moma_bringup viene de '$PREF'. Quita el 'source' de otros workspaces de ~/.bashrc o abre una terminal nueva." ;;
esac

# 3) Puertos.
ayuda_puertos() {
    echo "  ${G}Puertos serie conectados (/dev/serial/by-id):${X}"
    ls -1 /dev/serial/by-id/ 2>/dev/null | sed 's#^#    /dev/serial/by-id/#' || echo "    (ninguno)"
    echo "  ${G}Camaras (/dev/v4l/by-id):${X}"
    ls -l /dev/v4l/by-id/ 2>/dev/null | sed -n 's#.* \(.*index0\) -> ../../\(video[0-9]*\)#    /dev/\2   (\1)#p' || echo "    (ninguna)"
}
for nombre in arm_port wheel_port camera_device; do
    p="$(valor $nombre)"
    [ -n "$p" ] || { ayuda_puertos; falla "Falta $nombre:=/dev/..."; }
    [ -e "$p" ] || { ayuda_puertos; falla "No existe $nombre = $p"; }
done
LIDAR="$(valor lidar_port)"; LIDAR="${LIDAR:-/dev/serial/by-id/usb-Silicon_Labs_CP2102_USB_to_UART_Bridge_Controller_0001-if00-port0}"
[ -n "$(valor lidar_port)" ] || EXTRA+=("lidar_port:=$LIDAR")
[ -e "$LIDAR" ] || { ayuda_puertos; falla "No existe el LiDAR en $LIDAR (usa lidar_port:=/dev/...)"; }
[ "$(readlink -f "$(valor arm_port)")" != "$(readlink -f "$(valor wheel_port)")" ] \
    || falla "arm_port y wheel_port son el mismo puerto"
for nombre in arm_port wheel_port; do
    p="$(valor $nombre)"
    if command -v fuser >/dev/null && fuser "$p" >/dev/null 2>&1; then
        falla "Otro programa tiene abierto $p (cierralo: fuser -v $p)"
    fi
done
ok "Brazo en $(valor arm_port)"
ok "Ruedas en $(valor wheel_port)"
ok "LiDAR en $LIDAR"
ok "Camara en $(valor camera_device)"
if [ "$(valor xbox)" != "false" ]; then
    [ -d /opt/ros/jazzy/share/joy ] || falla "Falta el paquete del control: sudo apt install ros-jazzy-joy  (o xbox:=false)"
    ok "Control de Xbox: LB + sticks = ruedas (USB o Bluetooth; sin control conectado no pasa nada)"
fi
[ "$SLAM" = "true" ] && ok "Mapeo: slam_toolbox (al terminar: ./save_map.sh nombre, ANTES de cerrar)"
MAPA="$(valor map_name)"
if [ -n "$MAPA" ]; then
    [ "$SLAM" = "true" ] && falla "map y map_name:= no se combinan (o se mapea o se usa un mapa)"
    case "$MAPA" in *.yaml) F="$MAPA" ;; *) F="$WS/maps/$MAPA.yaml" ;; esac
    [ -f "$F" ] || { ls -1 "$WS"/maps/*.yaml 2>/dev/null | sed 's#.*/#    #'; falla "No existe el mapa $F"; }
    ok "Mapa: ${F#$WS/} (AMCL arranca en el punto de inicio del mapeo; si no, 2D Pose Estimate en RViz)"
fi

# 4) Confirmacion.
echo
echo "  ${A}${N}El brazo y las ruedas se van a mover.${X}"
echo "   - La NXP del brazo se reinicio con el brazo en GUARDADO (sobre los topes)"
echo "   - La placa de ruedas se encendio con el robot QUIETO (la IMU se calibra los primeros 5 s)"
echo "   - Nadie dentro del alcance del brazo ni en el camino del robot"
echo "   - Paro fisico a la mano"
echo "   - Obstaculos del brazo agregados en RViz (Scene Objects) con 3-5 cm de margen"
if [ "$LATCH" = "true" ]; then
    echo "   - Al terminar cada trayectoria del brazo: ./cobot.sh recover (en otra terminal)"
else
    echo "   - Trayectorias seguidas; si algo falla o usas el paro: ./cobot.sh recover"
fi
read -r -p "  Escribe SI para continuar: " RESP
[ "$RESP" = "SI" ] || { echo "  Cancelado."; exit 1; }

# 5) Lanzar. Log completo en logs/; en pantalla solo lo importante.
LOG="$WS/logs/$(date +%Y-%m-%d_%H%M%S).log"
ls -1t "$WS"/logs/20*.log 2>/dev/null | tail -n +16 | xargs -r rm -f
echo
echo "  ${G}Log completo: ${LOG#$WS/}${X}"
echo "  ${G}En otra terminal: ./cobot.sh estado | recover | stop | abrir | cerrar    Demo: ./demo.sh    Salir: Ctrl+C${X}"
echo "  ${G}──────────────────────────────────────────────${X}"

trap ':' INT   # Ctrl+C lo recibe ros2 launch (cierra todo en orden); el script sigue
if [ "$COMPLETO" = 1 ]; then
    ros2 launch moma_bringup moma.launch.py latch_final:="$LATCH" slam:="$SLAM" "${EXTRA[@]}" 2>&1 | tee -i "$LOG"
else
    ros2 launch moma_bringup moma.launch.py latch_final:="$LATCH" slam:="$SLAM" "${EXTRA[@]}" 2>&1 \
        | tee -i "$LOG" | python3 -u "$WS/tools/console.py"
fi
echo
echo "  ${G}MoMa cerrado. Log completo: ${LOG#$WS/}${X}"
