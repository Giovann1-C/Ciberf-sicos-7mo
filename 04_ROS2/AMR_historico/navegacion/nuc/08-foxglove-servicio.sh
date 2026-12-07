#!/usr/bin/env bash
# Servicio foxglove_bridge para ver/controlar el AMR a distancia (por Tailscale).
# Se corre EN la NUC:  bash 08-foxglove-servicio.sh      (pide sudo)
# - Escucha SOLO en la IP de Tailscale (no queda expuesto en el hotspot de Gio).
# - Solo publica los topicos utiles y ligeros: el enlace celular no aguanta nubes de puntos ni imagen cruda.
# - Mismo ROS_DOMAIN_ID que el robot: se toma del entorno de quien instala (MoMa/start.sh no lo cambia, asi que 0).
#   Verifica antes con:  echo "${ROS_DOMAIN_ID:-0}"   en la misma terminal donde corres ./start.sh
# No toca red, VNC ni amr-bringup.
set -euo pipefail

command -v tailscale >/dev/null || { echo "Falta Tailscale: corre primero 07-acceso-remoto-tailscale.sh"; exit 1; }
DOMINIO="${ROS_DOMAIN_ID:-0}"
echo "ROS_DOMAIN_ID para el servicio: $DOMINIO (debe ser el mismo con el que corre start.sh)"

sudo apt-get install -y ros-jazzy-foxglove-bridge

sudo tee /usr/local/bin/amr-foxglove.sh > /dev/null <<'EOF'
#!/usr/bin/env bash
# Espera la IP de Tailscale (hasta 60 s) y lanza foxglove_bridge ligado a ella.
for _ in $(seq 1 60); do
  IP="$(tailscale ip -4 2>/dev/null | head -1 || true)"
  [ -n "$IP" ] && break
  sleep 1
done
[ -n "${IP:-}" ] || { echo "Sin IP de Tailscale"; exit 1; }
source /opt/ros/jazzy/setup.bash
exec ros2 run foxglove_bridge foxglove_bridge --ros-args \
  -p port:=8765 -p address:="$IP" \
  -p send_buffer_limit:=2000000 \
  -p topic_whitelist:="['/tf','/tf_static','/odom','/imu','/scan_filtered','/map','/amcl_pose','/plan','/goal_pose','/cmd_vel','/joint_states','/robot_description','/diagnostics']"
EOF
sudo chmod +x /usr/local/bin/amr-foxglove.sh

sudo tee /etc/systemd/system/amr-foxglove.service > /dev/null <<EOF
[Unit]
Description=AMR foxglove_bridge (solo por Tailscale)
After=network-online.target tailscaled.service
Wants=network-online.target tailscaled.service

[Service]
User=$USER
Environment=ROS_DOMAIN_ID=$DOMINIO
ExecStart=/usr/local/bin/amr-foxglove.sh
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now amr-foxglove
sleep 3
systemctl --no-pager --lines=5 status amr-foxglove || true
echo
echo "En Foxglove (laptop): Open connection -> Foxglove WebSocket -> ws://amr-nuc:8765"
echo "Logs: journalctl -u amr-foxglove -f"
