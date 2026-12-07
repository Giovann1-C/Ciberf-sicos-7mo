#!/usr/bin/env bash
# Chequeo de salud del acceso remoto a MoMa. Se corre EN la NUC (sin sudo). Solo lee, no cambia nada.
#   bash 09-chequeo-remoto.sh            red + Tailscale + visor + puertos USB (el robot aun NO arrancado)
#   bash 09-chequeo-remoto.sh --robot    ademas, el robot ya arrancado con ./start.sh (topicos de ROS 2)
# Sale con codigo 0 si todo OK, 1 si algo falla. Correrlo por SSH justo antes de la demo.
ROBOT=0; [ "${1:-}" = "--robot" ] && ROBOT=1
FALLAS=0
ok()   { printf '  [ OK ] %s\n' "$1"; }
mal()  { printf '  [FALLA] %s\n' "$1"; FALLAS=$((FALLAS+1)); }
aviso(){ printf '  [aviso] %s\n' "$1"; }

echo "== Red =="
if ping -c1 -W2 1.1.1.1 >/dev/null 2>&1; then ok "Internet (ping 1.1.1.1)"; else mal "Sin Internet: revisar el hotspot de Gio (datos/bateria)"; fi
CON="$(nmcli -t -f NAME,TYPE connection show --active 2>/dev/null | grep wireless | cut -d: -f1 | head -1)"
[ -n "$CON" ] && ok "Wi-Fi activo: $CON" || mal "Sin Wi-Fi activo"
SENAL="$(nmcli -t -f IN-USE,SIGNAL dev wifi 2>/dev/null | grep '^\*' | cut -d: -f2)"
[ -n "$SENAL" ] && { [ "$SENAL" -ge 40 ] && ok "Senal Wi-Fi ${SENAL}%" || aviso "Senal Wi-Fi baja (${SENAL}%): acercar al hotspot"; }

echo "== Tailscale =="
if systemctl is-active --quiet tailscaled; then ok "tailscaled activo"; else mal "tailscaled caido (sudo systemctl restart tailscaled)"; fi
TSIP="$(tailscale ip -4 2>/dev/null | head -1)"
[ -n "$TSIP" ] && ok "IP Tailscale: $TSIP" || mal "Sin IP Tailscale (sudo tailscale up --ssh --accept-dns=false)"

echo "== Visor (foxglove) =="
if systemctl is-active --quiet amr-foxglove; then ok "amr-foxglove activo"; else mal "amr-foxglove NO esta activo (journalctl -u amr-foxglove -n 30)"; fi
if [ -n "$TSIP" ]; then
  ss -ltn 2>/dev/null | grep -q "$TSIP:8765" && ok "foxglove escuchando en $TSIP:8765" || mal "Nada escucha en $TSIP:8765"
fi

echo "== Hardware USB =="
NP="$(ls /dev/serial/by-id 2>/dev/null | wc -l)"
[ "$NP" -ge 3 ] && ok "$NP puertos serie (2 Tlaloc + LiDAR)" || mal "Solo $NP puerto(s) serie; se esperan 3 (brazo, ruedas, LiDAR)"
ls /dev/video* >/dev/null 2>&1 && ok "camara detectada" || aviso "sin /dev/video*: camara desconectada"

echo "== Robot (MoMa) =="
if pgrep -f moma.launch.py >/dev/null; then
  ok "start.sh / moma.launch.py corriendo"
  # shellcheck disable=SC1091
  source /opt/ros/jazzy/setup.bash 2>/dev/null
  echo "  ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-0}"
  for t in /odom /imu /scan_filtered; do
    timeout 6 ros2 topic echo "$t" --once >/dev/null 2>&1 && ok "$t publica" || mal "$t sin datos"
  done
  timeout 6 ros2 topic echo /amcl_pose --once >/dev/null 2>&1 && ok "/amcl_pose publica (localizado en el mapa)" \
    || aviso "/amcl_pose sin datos: falta map_name:=mapa_laboratorio o poner 2D Pose Estimate"
else
  if [ "$ROBOT" = 1 ]; then mal "El robot NO esta arrancado (cd ~/MOMA_FILI && ./start.sh ... map_name:=mapa_laboratorio)"
  else aviso "robot no arrancado (normal antes de la demo; usa --robot cuando ya este corriendo)"; fi
fi

echo
[ "$FALLAS" -eq 0 ] && echo "TODO LISTO ($FALLAS fallas)" || echo "HAY $FALLAS FALLA(S): resolver antes de la demo"
[ "$FALLAS" -eq 0 ]
