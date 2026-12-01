#!/usr/bin/env bash
# Instala ROS 2 Jazzy (base, sin escritorio) + Nav2 + SLAM en Ubuntu 24.04.
# Uso: bash 02-ros-jazzy.sh            (nucleo, para el robot sin pantalla)
#      bash 02-ros-jazzy.sh --rviz     (agrega rviz2 y el slider de juntas)
set -euo pipefail

. /etc/os-release
if [ "${UBUNTU_CODENAME:-}" != "noble" ]; then
  echo "Jazzy requiere Ubuntu 24.04 (noble). Detectado: ${UBUNTU_CODENAME:-?}"; exit 1
fi

sudo apt update
sudo apt install -y software-properties-common curl locales
sudo add-apt-repository -y universe
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8

# Repositorio oficial de ROS 2 (paquete ros2-apt-source)
VER=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest \
      | grep -F '"tag_name"' | awk -F'"' '{print $4}')
curl -L -o /tmp/ros2-apt-source.deb \
  "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${VER}/ros2-apt-source_${VER}.${UBUNTU_CODENAME}_all.deb"
sudo dpkg -i /tmp/ros2-apt-source.deb
sudo apt update

PKGS=(ros-jazzy-ros-base ros-dev-tools
      ros-jazzy-navigation2 ros-jazzy-nav2-bringup ros-jazzy-nav2-simple-commander
      ros-jazzy-slam-toolbox ros-jazzy-robot-localization
      ros-jazzy-xacro ros-jazzy-robot-state-publisher ros-jazzy-tf2-tools
      ros-jazzy-teleop-twist-keyboard ros-jazzy-diagnostic-updater
      python3-colcon-common-extensions python3-rosdep python3-serial python3-pytest)
if [ "${1:-}" = "--rviz" ]; then
  PKGS+=(ros-jazzy-rviz2 ros-jazzy-joint-state-publisher-gui)
fi
sudo apt install -y "${PKGS[@]}"

# rosdep (puede decir que ya esta inicializado: es normal)
sudo rosdep init 2>/dev/null || true
rosdep update

grep -q "/opt/ros/jazzy/setup.bash" ~/.bashrc || echo "source /opt/ros/jazzy/setup.bash" >> ~/.bashrc

echo
echo "Jazzy instalado. Comprueba (dos terminales):"
echo "  ros2 run demo_nodes_cpp talker"
echo "  ros2 run demo_nodes_cpp listener"
