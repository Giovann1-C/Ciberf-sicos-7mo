#!/usr/bin/env bash
# Instala (sin activar) el servicio que arranca el AMR al encender la NUC.
# Uso: bash 04-servicio-systemd.sh [ruta_al_workspace]     (por defecto ~/amr_ws)
# Activarlo despues, cuando el robot ya se mueva bien con teleop:
#   sudo systemctl enable --now amr-bringup
set -euo pipefail

WS="${1:-$HOME/amr_ws}"
[ -f "$WS/install/setup.bash" ] || { echo "No encuentro $WS/install/setup.bash (compila primero con colcon build)"; exit 1; }

sudo tee /etc/systemd/system/amr-bringup.service > /dev/null <<EOF
[Unit]
Description=AMR bringup (puente serie + robot_state_publisher)
After=network-online.target
Wants=network-online.target

[Service]
User=$USER
SupplementaryGroups=dialout
Environment=ROS_DOMAIN_ID=30
ExecStart=/bin/bash -lc 'source /opt/ros/jazzy/setup.bash && source $WS/install/setup.bash && exec ros2 launch amr_bringup robot.launch.py'
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
echo "Servicio instalado, NO activado."
echo "Ver logs:     journalctl -u amr-bringup -f"
echo "Activar:      sudo systemctl enable --now amr-bringup"
echo "Desactivar:   sudo systemctl disable --now amr-bringup"
