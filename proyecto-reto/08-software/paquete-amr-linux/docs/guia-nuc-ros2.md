# Guía de la NUC como cómputo supervisor del AMR

Creada el 2026-10-27. Alcance: qué hace la NUC, cómo se enlaza con el resto del
robot y en qué orden programarla. Es una **propuesta de arquitectura**: nada de
lo marcado como "no probado" se ha corrido en el robot real.

## 1. Qué es (y qué no es) la NUC en el AMR

La NUC es el **cómputo supervisor**: la computadora Linux que corre ROS 2. Ocupa el
lugar que el plan reservaba a la SBC clase Jetson (`INT-COM-SBC-ROS2`, $12,000 MXN).

| Capa | Hardware | Hace | No hace |
|---|---|---|---|
| Supervisor | **NUC** (i3-7100U, 8 GB, Ubuntu 24.04) | LiDAR, SLAM, Nav2, odometría, docking AprilTag, máquina de estados de misión, MQTT | Lazos de motor, paro de emergencia |
| Control | **S32K312** | PI/PD/PID por rueda, cinemática inversa mecanum, perfil de velocidad, watchdog | ROS 2, mapas, planeación |
| Potencia | RoboClaw ST 2x45A (×2) | Puente H, lee encoders | Decisiones |
| Seguridad | Cadena de paro por hardware | Cortar potencia | Depender de la NUC |

**Corrección sobre "red neuronal que decide":** la navegación (SLAM, AMCL, planeador,
controlador local) son algoritmos clásicos, no una red neuronal. Las decisiones de
misión son una máquina de estados. Una red neuronal entra solo en **percepción**
(detectar personas u obstáculos con cámara), y eso es opcional.

### Sobre el repo `intel-ncs-legacy-lab`
Está en `08-software/intel-ncs-legacy-lab-main/`. Es una práctica de clase: instala
OpenVINO 2020.3.2 en un contenedor Docker (Ubuntu 18.04, Python 3.6) y corre
MobileNet-SSD de personas en CPU y en el **NCS1** (Movidius). No contiene código de
robot. Sirve para dos cosas: comprobar que tu NUC, cámara y NCS1 funcionan, y como
base si decides meter detección de personas.

Datos del propio repo que condicionan el diseño:
- CPU (2 hilos): **36.4 ms / 14.8 inf/s**. NCS1: **83.0 ms / 11.2 inf/s**. El stick
  es ~2.3× más lento que la CPU; su valor es **liberar CPU**, no acelerar.
- Límite recomendado de **20 min continuos** por calentamiento del NCS1.
- NCS2 con fallo de firmware sin resolver. Usa solo NCS1.
- Corre en Python 3.6 dentro de un contenedor: **no puede importar `rclpy`**.
  Se comunica con ROS 2 por un socket (ver fase 7).

## 2. Versión de ROS 2

Ubuntu 24.04 en la NUC exige **ROS 2 Jazzy**. El plan y `navegacion/README.md` dicen
Humble (Ubuntu 22.04). Usa **Jazzy**: es lo que ya tienes en WSL y con el Burger, y
evita reinstalar el sistema de la NUC (el repo NCS está probado en 24.04). Las referencias a Humble
ya se corrigieron el 2026-10-27 (CC-004).

## 3. Mapa de enlaces

```
 LiDAR 2D ──USB/Ethernet──┐
 Cámara (C910/D435i) ─USB─┤
 NCS1 (opcional) ─USB 3.0─┤        ┌────────────── Wi-Fi/Ethernet ── tu laptop (SSH, rviz2)
                          ▼        │
                        NUC  ──────┘
                          │ USB (115200 baud)
                          ▼
                       S32K312 ──UART Packet Serial──► RoboClaw ×2 ──► 4 motores
                          ▲                                │
                          └──────── encoders ──────────────┘
 Paro de emergencia (hardware) ──► corta potencia de motores, independiente de todo lo anterior
```

Puntos concretos:
- **NUC ↔ S32K312:** adaptador USB-UART de 3.3 V (FTDI/CP2102), cruzando TX/RX y
  compartiendo GND. Aparece como `/dev/ttyUSB0`; fija un nombre estable con una regla
  udev por número de serie (`/dev/amr_mcu`). Agrega tu usuario a `dialout`.
- **Alimentación:** la NUC7 no acepta 24 V. Necesita un convertidor DC-DC de 24 V a
  ~19 V con margen (≥ 65 W). **Verifica el rango de entrada en la etiqueta de tu NUC**
  antes de comprarlo. Protege con fusible y pon la NUC en un ramal aparte del de motores
  para que los picos de corriente no la reinicien.
- **Sin pantalla en el robot:** instálala headless y trabaja por SSH. El visor del repo
  NCS necesita escritorio; para el robot usa solo el modo sin GUI.
- **Red:** fija IP o reserva DHCP para la NUC. Para ver `rviz2` desde tu laptop con
  Windows, en WSL2 activa `networkingMode=mirrored` en `.wslconfig` (permite multicast
  DDS). Si no funciona, usa CycloneDDS con `peers` unicast. Usa el mismo
  `ROS_DOMAIN_ID` en ambos y uno distinto al de otros equipos del salón.
- **Reloj:** instala `chrony`. TF y SLAM se rompen con relojes desfasados.

## 4. Convención ROS (la misma lógica que el Burger)

El Burger usa `turtlebot3_node` (Raspberry) + OpenCR. Aquí es igual:
`amr_bridge` (NUC) + S32K312.

| Elemento | Valor |
|---|---|
| Frames | `map → odom → base_footprint → base_link → laser` (REP-105) |
| `/cmd_vel` | `geometry_msgs/Twist` en marco del robot: `linear.x`, `linear.y`, `angular.z` (en Jazzy es `Twist`, no `TwistStamped`) |
| `/odom` | `nav_msgs/Odometry` + TF `odom → base_footprint`, publicado por `amr_bridge` |
| `/scan` | `sensor_msgs/LaserScan` del driver del LiDAR |
| Unidades | m, m/s, rad, rad/s |

Cinemática mecanum (X, orden FL, FR, RL, RR; $k = l_x + l_y$ con $l_x, l_y$ semi-distancias entre ejes):

$$\omega_{FL}=\tfrac1r(v_x-v_y-k\,\omega_z),\quad \omega_{FR}=\tfrac1r(v_x+v_y+k\,\omega_z)$$
$$\omega_{RL}=\tfrac1r(v_x+v_y-k\,\omega_z),\quad \omega_{RR}=\tfrac1r(v_x-v_y+k\,\omega_z)$$

Inversa, para la odometría:

$$v_x=\tfrac r4(\omega_1+\omega_2+\omega_3+\omega_4),\quad v_y=\tfrac r4(-\omega_1+\omega_2+\omega_3-\omega_4),\quad \omega_z=\tfrac{r}{4k}(-\omega_1+\omega_2-\omega_3+\omega_4)$$

Los signos dependen de la orientación de los rodillos de **tus** ruedas V6. Valídalos
levantando el robot con el comando `vy>0` y mirando hacia dónde gira cada rueda.

**Reparto recomendado:** el S32K312 recibe velocidad del cuerpo $(v_x, v_y, \omega_z)$ y
hace la cinemática inversa y los PID. Devuelve velocidades de rueda; la NUC hace la
directa e integra. Así calibras $r$ y $k$ en la NUC sin reflashear.

## 5. Protocolo serie NUC ↔ S32K312 (propuesta)

Trama binaria little-endian: `0xAA 0x55 | len(u8) | tipo(u8) | payload | CRC16-CCITT`.

| Tipo | Sentido | Payload | Frecuencia |
|---|---|---|---|
| `0x01 CMD` | NUC → MCU | `seq u16, vx f32, vy f32, wz f32` | 50 Hz |
| `0x02 STATE` | MCU → NUC | `t_ms u32, w[4] f32 (rad/s), ticks[4] i32, flags u16, vbat_mV u16` | 50 Hz |

Reglas:
1. **Watchdog en el MCU:** si pasan 250 ms sin un `CMD` válido, rampa a cero. Si la NUC
   se cuelga, el robot se detiene solo.
2. Toda trama se valida por longitud y CRC antes de usarse (regla de `comunicacion/`).
3. Límite de velocidad y de aceleración **también** en el MCU, no solo en Nav2.
4. A 115200 baud (11.5 kB/s) alcanza: se necesitan ≈ 3.3 kB/s (STATE 46 B y CMD 20 B a 50 Hz). Cada STATE bloquea ≈ 4 ms.

No verifiqué si micro-ROS soporta el S32K312; el protocolo propio es más fácil de
depurar con un osciloscopio o un `hexdump`.

## 6. Plan de programación por fases

Cada fase termina con una prueba que puedes mostrar. No saltes fases.

### Fase 0: dejar la NUC lista (≈ medio día)
1. Conecta monitor, teclado y cámara. Entra con `ciberfisicos<N>` y cambia la
   contraseña con `passwd`. La inicial está en `docs/entrega-y-uso.md`.
2. `sudo apt install openssh-server chrony` y `sudo systemctl enable --now ssh`.
3. Prueba el repo NCS: `./scripts/setup-host.sh`, reinicia sesión,
   `./scripts/build-runtime.sh ncs1`, `./scripts/prepare-mobilenet.sh`,
   `./ncs1/live.sh both`. **Criterio:** dos paneles con video y personas detectadas.
4. Instala ROS 2 Jazzy siguiendo la guía oficial y luego:
   ```bash
   sudo apt install ros-jazzy-ros-base ros-jazzy-navigation2 ros-jazzy-nav2-bringup \
     ros-jazzy-slam-toolbox ros-jazzy-robot-localization ros-jazzy-teleop-twist-keyboard \
     python3-colcon-common-extensions python3-serial
   ```
   Si algún paquete no aparece, revisa con `apt-cache search jazzy <nombre>`.
5. **Criterio:** `ros2 run demo_nodes_cpp talker` en la NUC y `listener` en tu laptop
   se ven entre sí.

### Fase 1: workspace y modelo del robot
```
amr_ws/src/
├── amr_description/   URDF/xacro (chasis, 4 ruedas, laser, camara)
├── amr_bridge/        nodo serie con el MCU
├── amr_bringup/       launch y parámetros (nav2.yaml, slam.yaml, ekf.yaml)
└── amr_mission/       máquina de estados, docking
```
Empieza por el URDF con medidas del CAD (`base_footprint`, `base_link`, `laser`).
**Criterio:** `rviz2` muestra el robot con TF correcto.

### Fase 2: puente serie (`amr_bridge`)
Desarrolla **primero contra un MCU falso**: un script Python que abre el otro extremo
de un par de puertos virtuales y responde `STATE` a cada `CMD`. Cuando el S32K312 hable
el protocolo, solo cambia el puerto.

Esqueleto ilustrativo. **La versión real, probada contra un MCU falso, está en `amr_ws/src/amr_bridge/`**:
```python
import struct, rclpy, serial
from rclpy.node import Node
from geometry_msgs.msg import Twist

def crc16(data, crc=0xFFFF):
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc

class Bridge(Node):
    def __init__(self):
        super().__init__('amr_bridge')
        self.declare_parameter('port', '/dev/amr_mcu')
        self.declare_parameter('baud', 115200)
        self.ser = serial.Serial(self.get_parameter('port').value,
                                 self.get_parameter('baud').value, timeout=0)
        self.cmd = (0.0, 0.0, 0.0)
        self.seq = 0
        self.create_subscription(Twist, 'cmd_vel', self.on_cmd, 10)
        self.create_timer(0.02, self.tick)          # 50 Hz

    def on_cmd(self, m):
        self.cmd = (m.linear.x, m.linear.y, m.angular.z)

    def tick(self):
        payload = struct.pack('<Hfff', self.seq, *self.cmd)
        frame = bytes([0x01]) + payload
        body = bytes([len(frame)]) + frame
        self.ser.write(b'\xAA\x55' + body + struct.pack('<H', crc16(body)))
        self.seq = (self.seq + 1) & 0xFFFF
        # TODO: leer STATE, validar CRC, publicar /odom y TF

def main():
    rclpy.init(); rclpy.spin(Bridge())
```
Pendiente: parser de `STATE`, integración de odometría, publicar `/odom` y TF,
publicar `/diagnostics` si pasan >200 ms sin `STATE`.
**Criterio:** con el MCU falso, `ros2 topic echo /odom` cambia al publicar en `/cmd_vel`.

### Fase 3: robot real sin sensores
Con las ruedas en el aire, luego en piso con teleop:
```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```
Calibra:
1. Avanza 2 m medidos con cinta. Ajusta $r$ hasta que `/odom` marque 2.00 m.
2. Gira 360° en sitio. Ajusta $k$.
3. Repite lateral (`vy`).

**Criterio:** error de odometría < 5 % en recta, lateral y giro (el plan pide
"sin deriva > 5 %").

### Fase 4: LiDAR y mapa
El driver depende del modelo que entregue el profe (**aún no sé cuál es**). Cuando
llegue, confirma `/scan` en `rviz2` y fusiona odometría con IMU si la hay
(`robot_localization`). Luego:
```bash
ros2 launch slam_toolbox online_async_launch.py
```
Maneja con teleop, guarda el mapa con `nav2_map_server map_saver_cli`.
**Criterio:** mapa del laboratorio sin duplicar paredes al cerrar un lazo.

Mientras el LiDAR no llegue, desarrolla esta fase y la siguiente en simulación
(Gazebo) desde tu WSL con el mismo `amr_description`.

### Fase 5: Nav2 con base holonómica
Puntos específicos para mecanum:
- AMCL: `robot_model_type: "nav2_amcl::OmniMotionModel"`.
- Controlador: MPPI con `motion_model: "Omni"`, o DWB con muestreo en `vy`.
- Planeador: `NavfnPlanner` o `SmacPlanner2D`.
- Pon `max_vel_y` y aceleraciones **menores** que en el MCU.

**Criterio:** `Nav2 Goal` en rviz, el robot llega y esquiva una caja que no estaba en
el mapa.

### Fase 6: docking y misión
- Detecta el AprilTag con el paquete `apriltag_ros` (verifica disponibilidad en Jazzy)
  y calibra la cámara.
- Máquina de estados: `IDLE → IR_A_ESTACION → ACOPLAR → ESPERAR_PIEZA → IR_A_DESTINO → ...`
  con `nav2_simple_commander` o `BehaviorTree.CPP`.
- Estado del AMR a MQTT (paquete `paho-mqtt`), según `comunicacion/`.

**Criterio:** repetibilidad de acoplamiento medida en 20 intentos.

### Fase 7 (opcional): detección de personas con NCS1
Solo si las fases 0 a 6 ya funcionan y sobra tiempo.
- El contenedor del repo NCS es dueño de la cámara. Que publique detecciones
  (JSON por UDP a `localhost`) y un nodo ROS 2 en el host las convierta a
  `vision_msgs/Detection2DArray`. No dos procesos sobre `/dev/video0`.
- Uso permitido: **reducir velocidad** cuando hay una persona cerca. **No** como
  única protección: la seguridad real es el paro de hardware y el LiDAR.
- Considera el límite de 20 min del NCS1 y mide la carga de CPU: si la pila de
  navegación se ahoga, apaga la detección.

### Fase 8: dejarlo robusto
- Servicio `systemd` que arranca `amr_bringup` al encender; reinicio automático.
- Apagado ordenado cuando `vbat_mV` baja del umbral (la NUC no debe cortarse en seco).
- Logs rotados y `ros2 bag` de las pruebas oficiales.
- Autoprueba al arranque (`diagnostico/`): puerto MCU, LiDAR, cámara.

## 7. Riesgos y decisiones abiertas

| # | Tema | Acción |
|---|---|---|
| 1 | ¿La NUC sustituye a la Jetson? Cambia el BOM ($12,000) y es alcance | Registrado como **CC-004** (2026-10-27); avisar al equipo |
| 2 | i3-7100U (2 núcleos) con SLAM + Nav2 + cámara: ajustado | Medir con `top` en fase 5. Si pasa de ~80 %, bajar resolución del mapa, `update_rate` y apagar detección |
| 3 | Las NUC son **préstamo de la materia** (3 equipos, una por alumno) | Confirmar que se puede instalar en el robot hasta fin de semestre |
| 4 | Cableado de potencia y alimentación de la NUC | Diseñar el ramal de 19 V antes de armar |
| 5 | Modelo de LiDAR desconocido | Confirmar con el profe para elegir driver |
| 6 | Referencias a Humble en el plan | Hecho 2026-10-27 |

## 8. Orden sugerido de trabajo esta semana

1. Fase 0 (NUC lista y repo NCS funcionando).
2. Fase 1 (URDF).
3. Fase 2 contra MCU falso.
4. Pedir al responsable del S32K312 que implemente el lado MCU del protocolo (sección 5).
