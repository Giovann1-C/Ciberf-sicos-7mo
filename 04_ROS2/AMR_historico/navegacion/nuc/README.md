# Scripts de la NUC (fase 0)

[Inicio de FiLi](../../../../README.md) · [Área de documentación](../README.md) · [Referencia relacionada](../../../../MOMA_FILI/README.md)

> **Contexto de la revisión del 5/12/2026:** Configuración previa de la NUC. El arranque de la entrega se documenta en el workspace integrado; no ejecutar scripts antiguos sobre una instalación funcional sin revisar sus efectos.


Se corren **en la NUC** (Ubuntu 24.04), en este orden. Cada uno es idempotente.
No se probaron aún en la NUC real; solo se revisó la sintaxis con `bash -n`.

| Script | Qué hace | Cuándo |
|---|---|---|
| `00-diagnostico.sh` | Lee modelo, SO, red, USB, grupos. No cambia nada | Primero, y cuando algo falle |
| `01-base.sh` | SSH, chrony, herramientas, grupos `dialout/video/plugdev` | Una vez; luego cierra sesión |
| `02-ros-jazzy.sh` | ROS 2 Jazzy base + Nav2 + slam_toolbox (`--rviz` opcional) | Una vez |
| `03-udev-mcu.sh` | Crea `/dev/amr_mcu` para el adaptador USB-UART del S32K312 | Cuando conectes el adaptador |
| `04-servicio-systemd.sh` | Instala (sin activar) el arranque automático | Fase 8 |

## ⚠️ Configuración del equipo que NO se toca (NUC `ciberfisicos3`, 2026-11-04)
El equipo dejó la NUC así y depende de ello para entrar sin monitor:
- **VNC:** `tigervncserver@:3`, puerto **5903**, una sola pantalla virtual del usuario `nucvnc`.
  La interfaz gráfica no admite varias sesiones a la vez (por eso salía la pantalla negra).
- **Red:** al encender se conecta sola al hotspot **`GalaxyGio`**, que le da una IP fija; esa IP es la del VNC.
  También tiene guardadas `Tec` y `robot_1_5`.
- **No modificar** las conexiones de NetworkManager, el servicio VNC ni la sesión de `nucvnc`.
  Si se rompe, hay que volver a conectar monitor y teclado para reconfigurar.
- Instalar SSH y ROS 2 (scripts 01 y 02) **no** cambia red ni VNC: son servicios aparte.

## Cómo llevarlos a la NUC
Con SSH funcionando, desde la laptop:

```powershell
scp -r "C:\Users\rodri\Claude enviromental\proyecto-reto\08-software\navegacion\nuc" usuario@IP_NUC:~/
```

o clona el repo del equipo en la NUC (`git clone`) y entra a esta carpeta.

## Probar el workspace sin hardware (en cualquier Linux con Jazzy, incluido WSL)
```bash
cp -r amr_ws ~/amr_ws && cd ~/amr_ws
source /opt/ros/jazzy/setup.bash
colcon build
source install/setup.bash
ros2 launch amr_bringup fake.launch.py
ros2 run teleop_twist_keyboard teleop_twist_keyboard
ros2 topic echo /odom --field pose.pose.position
```
Para correr solo las pruebas unitarias: `cd amr_ws/src/amr_bridge && python3 -m pytest test`.
