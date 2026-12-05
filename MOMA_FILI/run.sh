#!/usr/bin/env bash
# MoMa - arranca TODO con un solo comando (puertos, camara y mapa ya puestos):
#   ./run.sh            = ./start.sh arm_port:=... wheel_port:=... camera_device:=(la C270) map_name:=mapa_laboratorio
#   ./run.sh map        mapear en vez de usar el mapa (guardar: ./save_map.sh nombre)
#   ./run.sh ...        cualquier otro argumento de start.sh se pasa igual (latch, full, map_name:=otro, vel:=12 ...)
# Con el alias del README (alias run=...) basta escribir:  run
# Exportar MOMA_ARM_PORT y MOMA_WHEEL_PORT con rutas /dev/serial/by-id/ locales.
# Antes: brazo en GUARDADO + reset de la NXP + placa de ruedas quieta + robot en el punto 'inicio'.

WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ARM="${MOMA_ARM_PORT:-}"
WHEEL="${MOMA_WHEEL_PORT:-}"
MAPA=mapa_laboratorio

R=$'\e[31m'; X=$'\e[0m'
falla() { echo "  ${R}✖ $*${X}"; exit 1; }

[ -e "$ARM" ]   || falla "No esta conectada la NXP del BRAZO ($ARM)"
[ -e "$WHEEL" ] || falla "No esta conectada la NXP de las RUEDAS ($WHEEL)"

# Camara: la C270 por su nombre fijo (index0) -> /dev/videoN real (usb_cam no acepta la ruta by-id).
CAM=""
for c in /dev/v4l/by-id/*C270*index0 /dev/v4l/by-id/*index0; do
    [ -e "$c" ] && { CAM="$(readlink -f "$c")"; break; }
done
[ -n "$CAM" ] || falla "No veo la camara (no hay /dev/video*). Revisa el cable USB; diagnostico: sudo dmesg | grep -i usb | tail"
[ -r "$CAM" ] && [ -w "$CAM" ] || falla "Sin permiso para $CAM: sudo setfacl -m u:$USER:rw /dev/video0 /dev/video1  (o reiniciar la NUC)"

# Mapa: por defecto mapa_laboratorio, salvo que se pida mapear (map) o se de otro map_name:=
ARGS=("$@")
USAR_MAPA=1
for a in "$@"; do
    case "$a" in map|map_name:=*) USAR_MAPA=0 ;; esac
done
[ "$USAR_MAPA" = 1 ] && ARGS+=("map_name:=$MAPA")

echo "  Camara: $CAM"
exec "$WS/start.sh" arm_port:="$ARM" wheel_port:="$WHEEL" camera_device:="$CAM" "${ARGS[@]}"
