# MOMA_FILI · Workspace integrado de FiLi

Base integrada del 30/11/2026, actualizada con el respaldo recibido el 5/12/2026 y las estaciones, poses y configuración final del 6/12/2026. Une el trabajo del equipo del brazo (filiV5: puente V5, gripper, MoveIt,
`moma_horizontal`, demo) con el de la plataforma (chasis, puente de ruedas, Nav2, LiDAR, IMU, cámara),
la navegación sobre el mapa del laboratorio (AMCL) y la detección de la pieza con la cámara (YOLO).
Un solo comando arranca todo el robot. En la NUC vive en `~/MOMA_FILI`.


[Inicio del repositorio](../README.md) · [Paquetes ROS 2](src/README.md) · [Nodos](nodes/README.md) · [Herramientas](tools/README.md) · [Mapa](maps/README.md) · [Firmware](../firmware/README.md)

<p align="center"><img src="../04_ROS2/Mapas/mapa_laboratorio.png" width="620" alt="Mapa del laboratorio"></p>

## Lectura rápida

| Recurso | Función |
|---|---|
| [start.sh](start.sh) y [run.sh](run.sh) | Compilación y arranque; run.sh usa puertos locales por variables de entorno. |
| [ruta.sh](ruta.sh) | Rutina autónoma de recogida, depósito y retorno. |
| [optix.sh](optix.sh) | Puente MQTT hacia Optix; requiere credenciales externas. |
| [visión](src/moma_vision/README.md) | YOLO11n ONNX y localización de la pieza. |
| [Xbox](src/moma_xbox/README.md) | Teleoperación; no usar simultáneamente con Nav2. |
| [web.sh](web.sh) / [teclado.sh](teclado.sh) | Supervisión y control manual. |

## Cómo funciona

```
RViz ─┬─ MoveIt ── puente del brazo (nodes/arm_bridge.py) ── UART ── NXP brazo (Tlaloc V3.1) ── CAN ── motores
      │                                                                                     ├─ PWM ── servo del gripper
      │                                                                                     └─ ADC ── sensor de fuerza
      └─ Nav2 ──── /cmd_vel ── puente de ruedas (moma_wheels) ── UART ── Tlaloc ruedas (Motores_AMR_IMU) ── 4 ruedas mecanum
                                       └─ /odom, /joint_states (ruedas), /imu  →  EKF: TF odom -> base_footprint
LiDAR RPLIDAR A1 ── /scan ── filtro (sin el propio robot) ── /scan_filtered ── obstáculos de Nav2 y mapeo (slam_toolbox)
Cámara C270 ─────── /camara/image_raw, /camara/camera_info (calibrada, frame camera_optical_frame)
```

| Placa | Firmware | Velocidad del puerto |
|---|---|---|
| Tlaloc superior del brazo (NXP) | Tlaloc V3.1 (proyecto S32DS Tlaloc_Cobot) | 115200, strings |
| Tlaloc inferior de ruedas | Motores_AMR_IMU | 230400, tramas binarias |

## Antes de cada sesión

1. Brazo en GUARDADO, apoyado en sus topes. Gripper sin nada entre los dedos.
2. Reiniciar la NXP del brazo (botón reset o desconectar/conectar el USB).
   La NXP no tiene posición absoluta: al arrancar toma la posición del brazo como GUARDADO.
   Si se reinicia con el brazo en otro lado, todas las posiciones quedan mal.
   Al arrancar también abre el gripper y pone el sensor en cero (tara).
3. Encender la placa de ruedas con el robot QUIETO: la IMU se calibra los primeros 5 s.
4. Conectar el LiDAR y la cámara.

## Uso

Primera vez (o después de cambiar algo en `src/`):
```bash
./start.sh build
```

Terminal 1 — todo el robot:
```bash
./start.sh arm_port:=/dev/serial/by-id/... wheel_port:=/dev/serial/by-id/... camera_device:=/dev/videoN
```
- Si falta un puerto o no existe, `start.sh` enlista los puertos y cámaras conectados.
- Usar las rutas `/dev/serial/by-id/...` de las dos Tlaloc: los números `/dev/ttyACMx` cambian.
- Pide escribir `SI` antes de arrancar. Ctrl+C cierra todo.

Opciones:

| Opción | Qué hace |
|---|---|
| `lidar_port:=/dev/...` | puerto del LiDAR; por defecto su ruta fija `/dev/serial/by-id/usb-Silicon_Labs_CP2102_USB_to_UART_Bridge_Controller_0001-if00-port0` (no cambia si el USB se reconecta) |
| `latch` | STOP al terminar cada trayectoria del brazo (`./cobot.sh recover` después de cada una) |
| `vel:=12` | velocidad máxima del brazo en grados/s (defecto 18, tope 20) |
| `err_max:=1.0` | error de seguimiento máximo predicho del brazo (defecto 1.2) |
| `collision:=false` | no revisar la curva real del brazo contra la escena |
| `full` | ver la salida completa de ROS (sin filtro) |
| `map` | además mapeo con slam_toolbox (ver "Mapeo"; guardar con `./save_map.sh nombre`) |
| `map_name:=mapa_laboratorio` | navegar sobre un mapa guardado de `maps/` (AMCL; ver "Navegar con el mapa"). No se combina con `map` |

La salida completa de cada sesión queda en `logs/` (últimas 15).

Terminal 2 — órdenes rápidas del brazo y gripper:
```
./cobot.sh estado      posición, velocidad y corriente de los 4 motores
./cobot.sh recover     desbloquear la NXP después de un STOP, falla o paro
./cobot.sh stop        paro por software (frena y bloquea)
./cobot.sh abrir       abrir el gripper
./cobot.sh cerrar      cerrar el gripper hasta sentir la pieza
./cobot.sh pinza       estado del gripper (ángulo, fuerza, umbral)
```

Terminal 2 — demo con posiciones guardadas (`demo_poses.yaml`, se edita a mano):
```
./demo.sh                     rutina "demo" una vez
./demo.sh demo 3              la rutina "demo" 3 veces
./demo.sh pinza               abrir, cerrar y abrir el gripper
./demo.sh ir vertical         ir a una sola posición
./demo.sh grabar mesa_1       guardar la posición ACTUAL del brazo como "mesa_1"
./demo.sh lista               ver posiciones y rutinas
```
En una rutina, `abrir` y `cerrar` son pasos del gripper. Ctrl+C detiene el brazo.

Gripper horizontal a un punto (x, y, z en metros desde el centro del chasis; X al frente, Y a la izquierda, Z arriba):
```bash
python3 tools/moma_ir.py X Y Z          # calcula y EJECUTA
python3 tools/moma_ir.py X Y Z --ver    # solo vista previa
```
O por tópico: `/moma/objetivo` (`geometry_msgs/Point`) ejecuta, `/moma/ver` solo muestra.

## RViz (una sola ventana)

Marco fijo: `odom`.

- **Brazo:** panel MotionPlanning. Velocity y Accel. Scaling en 1.00. Goal State `guardado` o `home_vertical`.
  Obstáculos en la pestaña Scene Objects, con 3–5 cm de margen.
- **Gripper horizontal:** arrastrar la esfera "Objetivo gripper horizontal". VERDE = alcanzable
  (fantasma en "Vista previa gripper horizontal"), ROJA = no alcanzable. Clic derecho sobre la esfera → Ejecutar.
- **Navegación:** botón **2D Goal Pose** y clic + arrastrar en el piso (posición y orientación de la meta).
  Se ven los mapas de costos, la ruta y los puntos del LiDAR.
- **Cámara:** display "Camara".

## Navegación (Nav2)

- Sin mapa: todo en el marco `odom` (odometría de las ruedas). Las metas son relativas a donde arrancó el robot.
- Controlador MPPI en modo omnidireccional (el robot se mueve de lado). Planeador NavFn.
- Velocidades: 0.15 m/s en x y en y, 0.5 rad/s de giro (la mitad de lo diseñado, para las primeras pruebas).
- Contorno del robot: 0.684 × 0.465 m (chasis con ruedas, sin el brazo estirado).
- Tolerancia de la meta: 5 cm y ~3°.
- Obstáculos: LiDAR filtrado (`/scan_filtered`, sin los puntos del propio robot), con 0.55 m de inflado.
- El puente de ruedas manda velocidad 20 veces por segundo; si Nav2 deja de mandar, manda cero.
  La placa frena sola si pasan 250 ms sin órdenes.
- Configuración: `src/moma_bringup/config/nav2_params.yaml`.

## Mapeo (slam_toolbox)

```
./start.sh arm_port:=... wheel_port:=... camera_device:=... map     # arranca todo + slam_toolbox
./save_map.sh nombre                                                # en otra terminal, ANTES de cerrar
```

- El mapa se arma mientras mueves el robot (teclado o Nav2) y se ve en RViz ("Mapa (slam_toolbox)").
- Moverlo despacio y pasar por todo el lugar; regresar a lugares ya vistos ayuda a cerrar el mapa.
- `save_map.sh` lo guarda en `maps/nombre.yaml` + `maps/nombre.pgm` (pregunta antes de reemplazar uno que ya exista).
- Marcos: `map → odom` (slam_toolbox) `→ base_footprint` (EKF). Mientras se mapea, Nav2 sigue en `odom`.
- Usa `/scan_filtered`. Filtro: `src/moma_bringup/config/laser_filter.yaml` (caja = contorno del robot, quita los
  perfiles del chasis, el cable del centro y la rueda trasera izquierda). Configuración: `config/slam_toolbox.yaml`.

## Navegar con el mapa (AMCL)

```
./start.sh arm_port:=... wheel_port:=... camera_device:=... map_name:=mapa_laboratorio
```

- Carga `maps/mapa_laboratorio.yaml` (map_server) y ubica al robot en él con AMCL (modelo omnidireccional,
  `/scan_filtered`). AMCL publica `map → odom`.
- Nav2 pasa al marco `map`: la ruta y el mapa de costos global usan el mapa guardado + lo que ve el LiDAR.
  El control cercano (local_costmap) sigue en `odom`.
- AMCL arranca suponiendo que el robot está **donde empezó el mapeo** (0, 0, 0). Si no, en RViz
  "2D Pose Estimate": clic donde está el robot y arrastrar hacia donde mira. Está bien ubicado cuando los puntos
  del LiDAR quedan encima de las paredes del mapa.
- En la terminal aparece "Mapa cargado y AMCL listo" y después "Nav2 listo".
- Para el 2D Pose Estimate el Fixed Frame de RViz debe ser `map` (si está en `odom`, AMCL ignora la pose).
- AMCL corrige la posición cada 5 cm o 0.05 rad que se mueve el robot (`update_min_d`, `update_min_a`).
  Con 0.25 m / 0.2 rad el escaneo se iba girando con el robot quieto (deriva de la IMU) y no se corregía.
  Si aun así se ve chueco estando parado: `ros2 service call /request_nomotion_update std_srvs/srv/Empty`.
- Configuración: `config/amcl.yaml` y `config/nav2_map.yaml` (solo lo que cambia respecto a `nav2_params.yaml`).
- `mapa_laboratorio`: 11.8 × 7.4 m, 5 cm por pixel (2026-11-30).

## Visión (detectar la pieza)

Nodo `part_detector` (paquete `moma_vision`). Solo trabaja cuando se le pide, para no cargar la NUC:

- Servicio `/part/locate` (`std_srvs/Trigger`), con el brazo **quieto**: junta varias detecciones, calcula el punto
  del cilindro y responde `x=... y=... z=...` en metros, marco `amr_base_link` (centro del chasis).
- Publica `/part/point`, `/part/marker` (esfera en RViz) y `/part/image` (imagen con el recuadro).
- Modelo YOLO11n en ONNX (`src/moma_vision/models/part_v1.onnx`), corre con onnxruntime en CPU.
  La distancia se estima por el ancho aparente de un cilindro de 0.029 m. El error de 2–5 cm fue reportado previamente, sin series originales recuperadas.

onnxruntime va en un entorno aparte, `vision_env/` (no se sube a git; el OpenCV de ROS no puede correr YOLO11).
`start.sh` no arranca si falta. Para crearlo en la NUC:

```bash
cd ~/MOMA_FILI
python3 -m venv --system-site-packages vision_env
vision_env/bin/pip install onnxruntime
vision_env/bin/python -c "import onnxruntime; print('vision OK')"
```

Secuencia de agarre por pasos (otra terminal, con `start.sh` corriendo): `./vision.sh`

| Tecla | Qué hace |
|---|---|
| `b` | brazo a la pose `busqueda` (cámara mirando a la derecha del robot) |
| Enter | buscar la pieza (vista previa en RViz, no mueve) |
| `p` | pre-agarre: abre el gripper y lo pone horizontal 5 cm antes de la pieza |
| `a` | agarre: avanza en línea recta hasta la pieza, en tramos de 3 cm (no barre de lado ni la tira) |
| `c` / `o` | cerrar / abrir el gripper |
| `l` | levantar 5 cm |
| `s` | STOP del brazo (después `./cobot.sh recover`) |
| `q` | salir |

Protecciones: cada paso solo después del anterior, y ninguno mueve el brazo si el chasis se movió más de 2 cm o 2°
desde la búsqueda. Los puntos van a `moma_horizontal` (`/moma/objetivo`), igual que `tools/moma_ir.py`.

Configuración actual: `Z_FIJA = 0.565` m, `AJUSTE_X = 0.03` m. Ajustes al inicio de `tools/vision.py`: `PRE_AGARRE = 0.05` (distancia del pre-agarre), `PASO = 0.03` (tramos al
acercarse) y `FONDO = 0.005` (cuánto entra la punta más allá del centro de la pieza: + más adentro, − se queda antes).

## Mover el robot a mano: control de Xbox y teclado

Los dos funcionan al mismo tiempo, con `./start.sh` corriendo. Ninguno estorba al otro: el control solo manda
velocidad mientras se mantiene **LB**, y el teclado solo cuando se aprieta una tecla. Al soltar, el robot frena solo.
No usarlos mientras Nav2 va a una meta (todos mandan `/cmd_vel`).

**Control de Xbox** (paquete `src/moma_xbox`, lo arranca `start.sh`; `xbox:=false` para no usarlo):

| Control | Qué hace |
|---|---|
| **RB** | INICIALIZAR el brazo: de GUARDADO a x=0.40 y=0 z=0.40 m (gripper horizontal) y pasa a modo COBOT. Hacerlo antes de mover el brazo |
| **START** | GUARDAR el brazo: lo lleva a GUARDADO (MoveIt revisa choques). Abrir el gripper antes si trae algo |
| **Y** | cambiar de modo: **AMR** (ruedas, al arrancar) ↔ **COBOT** (brazo) |
| **B** | STOP: frena brazo y ruedas (en los dos modos) |
| **X** | gripper: abre si está cerrado, cierra si está abierto (en los dos modos) |
| clic en los **dos sticks** | recover de la NXP (después de un STOP) |
| *Modo AMR* | |
| **LB** (mantener) + stick izq. | adelante/atrás y de lado, combinados |
| **LB** + stick der. ←→ | girar |
| **LB** + clic en el stick izq. | turbo (0.3 m/s) hasta soltar LB |
| *Modo COBOT* | el brazo no se mueve hasta apretar A; las ruedas quedan quietas |
| stick der. | mueve el FANTASMA del gripper en X/Y (↑ = adelante, ← = izquierda) |
| **RT** / **LT** | sube / baja el fantasma (Z) |
| **A** | ejecutar: el brazo va al fantasma (verde = alcanzable, rojo = no) |
| **BACK** | fantasma = posición actual del brazo |

Inalámbrico (Bluetooth), una sola vez en la NUC:
1. `sudo apt install ros-jazzy-joy`
2. Regla para que Linux lo vea como control y no como teclado:
   ```bash
   sudo cp ~/MOMA_FILI/src/moma_xbox/udev/70-xbox-bluetooth.rules /etc/udev/rules.d/
   sudo udevadm control --reload-rules && sudo udevadm trigger
   ```
3. Control prendido, mantener el botón de emparejar (junto al USB-C) hasta que el logo parpadee rápido. En la NUC:
   Configuración → Bluetooth → "Xbox Wireless Controller". Un control Xbox recuerda un solo equipo por Bluetooth.
4. Revisar: `ros2 run joy joy_enumerate_devices` debe mostrar el control con `Mapped: true`.

Por cable USB funciona sin los pasos 2 y 3. Prueba solo de ruedas (sin brazo ni Nav2):
`ros2 launch moma_xbox xbox.launch.py wheel_port:=/dev/serial/by-id/...`. Guía completa: `src/moma_xbox/README.md`.

**Teclado:** `./teclado.sh` en otra terminal de la NUC (por VNC desde la laptop también funciona) y dejar esa terminal
seleccionada. `i` adelante, `,` atrás, `j`/`l` girar, `k` parar, **Shift** + `J`/`L` de lado, `q`/`z` más/menos
rápido. Otra velocidad: `./teclado.sh 0.10 0.3`.

## Rutina completa (`./ruta.sh`)

Une todo: el chasis va a la mesa con Nav2 sobre el mapa, el brazo busca la pieza con la cámara, la agarra,
el chasis la lleva a donde se deja y regresa. Se corre en otra terminal con
`./start.sh ... map_name:=mapa_laboratorio` corriendo y el robot ya ubicado en el mapa.

| Comando | Qué hace |
|---|---|
| `./ruta.sh grabar NOMBRE` | guarda en `estaciones.yaml` dónde está el chasis en el mapa (x, y, orientación) |
| `./ruta.sh lista` | estaciones y poses grabadas, y qué falta |
| `./ruta.sh ir NOMBRE` | lleva el chasis a una estación |
| `./ruta.sh recoger` | solo brazo, ahí mismo: busqueda → encontrar la pieza → pre-agarre → acercarse → cerrar → levantar → transporte |
| `./ruta.sh dejar` | solo brazo, ahí mismo: pose `dejar` → abrir → transporte → guardado |
| `./ruta.sh` | rutina completa: guardado → ir a `recoger` → recoger → ir a `dejar` → dejar → ir a `inicio` |

Antes de mover algo pide escribir `SI`. `Ctrl+C` cancela la navegación y para el brazo (después
`./cobot.sh recover`). Si un paso falla (no encuentra la pieza, el gripper cierra vacío, Nav2 no llega)
la rutina se detiene y el robot se queda donde está.

Cómo grabar las estaciones:

1. Arrancar con `map_name:=mapa_laboratorio` y ubicar el robot en RViz (2D Pose Estimate, Fixed Frame `map`).
2. Llevar el chasis a cada lugar y grabarlo: `./ruta.sh grabar inicio`, `./ruta.sh grabar recoger`,
   `./ruta.sh grabar dejar`. Para `recoger`: el **lado derecho** del robot hacia la mesa (la cámara de la pose
   `busqueda` mira a la derecha), a unos 40–55 cm de la pieza.
3. Poses del brazo que usa la rutina (en `demo_poses.yaml`): `guardado`, `busqueda`, `transporte` (igual a
   guardado) y `dejar`. Se graban con `./demo.sh grabar NOMBRE`.
4. `./ruta.sh lista` para revisar que no falte nada.

`estaciones.yaml` también se puede corregir a mano (x, y en metros; yaw en grados). En la sección `rutina:`
se elige qué estación usa cada parte.

## Gripper: desfases de `moma_horizontal`

En `nodes/moma_horizontal.py` (se leen al arrancar; cambiar el archivo y reiniciar `start.sh`, no hay que compilar):

| Parámetro | Valor | Qué hace |
|---|---|---|
| `ajuste_z` | `0.0` | Sin corrección vertical adicional |
| `avance_gripper` | `0.095` | Desplazamiento del centro de los dedos respecto a Tool_0 |

## IMU

En la Tlaloc de ruedas (MPU-6500), en el centro del chasis, 2.5 cm arriba del eje de las ruedas (`imu_link`).
Publica `/imu` (`sensor_msgs/Imu`): velocidad angular (sin desfase) y aceleración (con gravedad); sin orientación.
No publica mientras se calibra (primeros 5 s) ni si marca error. Si arranca sin calibración, publica y avisa.

## Cámara

Logitech C270 en el gripper. 640×480, 30 fps, brillo 128. Calibración en `src/moma_camera/config/c270.yaml`
(error de reproyección ~0.35 px). Si se cambia la resolución hay que recalibrar.
Tópicos: `/camara/image_raw`, `/camara/camera_info`. Frame: `camera_optical_frame` (en el URDF, sobre `Link_4`).

## Calibrar el gripper (con `./start.sh` APAGADO)

```bash
python3 tools/terminal_nxp.py /dev/serial/by-id/...   # puerto del brazo
```
```
GRIP_FUERZA        lectura del sensor (RAW cruda, F sobre la tara, U umbral)
GRIP_TARA          sensor en cero (gripper abierto, sin tocar nada)
GRIP_UMBRAL=1500   fuerza para considerar "agarrado" (defecto: mitad del rango)
GRIP_HIST=375      histéresis H (< U); si F baja de U-H re-aprieta (defecto U/4)
GRIP_ANG=40        mover a un ángulo (0..81) para revisar la mecánica
GRIP_CERRAR / GRIP_ABRIR / GRIP_ESTADO / STATUS / VERSION / PING
```
La tara y el umbral se pierden al reiniciar la NXP.

Cómo decide (histéresis):
```
F >= U      3 lecturas seguidas -> AGARRADO (deja de cerrar)
U-H..U      no hace nada
F < U-H     3 lecturas seguidas -> re-aprieta despacio hasta U (máx. 100 us más que el contacto)
F < U/3     3 lecturas seguidas -> PIEZA_PERDIDA (se queda quieto)
```
Abierto = 556 us y cerrado = 1400 us, fijos en el firmware (src/gripper.c).

## Seguridad

- **Si se cierra el puente del brazo o el de ruedas, se apaga todo.**
- Paro enclavado del brazo: cualquier falla, cancelación, `./cobot.sh stop`, Ctrl+C de la demo o el paro físico
  frena los 4 motores y deja la NXP BLOQUEADA hasta `./cobot.sh recover`.
  - Paro FÍSICO: el gripper se queda donde está (no suelta la pieza) y no acepta órdenes hasta soltar el botón y hacer recover.
  - STOP por software o falla del brazo: el gripper SÍ sigue funcionando.
- Ruedas: si se pierde la conexión con la placa, ésta frena sola (watchdog de 250 ms).

## Límites

| | |
|---|---|
| Brazo, posición (grados) | J0 −200..200, J1 −107.41..105.65, J2 −157.24..152.10, J3 −126.565..125 |
| Brazo, MoveIt | 18 °/s y 8 °/s² |
| Brazo, puente | 18 °/s (tope 20); alarga el tiempo si el error previsto pasa de 1.2° |
| Brazo, NXP | 24 °/s y 18 °/s²; para si un motor se separa más de 2.5° de la curva |
| Gripper | 0..81°; de abierto a cerrado ~3.4 s |
| Ruedas, Nav2 | 0.15 m/s (x, y), 0.5 rad/s |

## Colisiones del brazo

- MoveIt solo esquiva lo que está en la escena: agregar los objetos en RViz.
- Antes de mover, el puente revisa la curva que de verdad seguirá la NXP contra la escena (cada ≤ 1°). Si algo choca, no se mueve y dice con qué.
- Objetos que se muevan durante la trayectoria NO se detectan: paro físico.
- El modelo del robot NO tiene la pieza que lleva el gripper: dejar más margen.

## Si algo falla

| Mensaje | Qué hacer |
|---|---|
| `Falta arm_port` / `No existe ...` | revisar el puerto con la lista que muestra `start.sh` |
| `Otro programa tiene abierto ...` | cerrar ese programa (`fuser -v <puerto>`) |
| `Se cerro el puente de ruedas` | revisar USB y alimentación de la placa de ruedas |
| `La NXP tiene Tlaloc V2.3 ...` | grabar el proyecto Tlaloc_Cobot (V3.1) |
| `NXP en paro: M2 no siguio la referencia` | casi siempre la NXP no se reinició con el brazo en GUARDADO; si se repite: `vel:=12` |
| `La NXP esta bloqueada` | `./cobot.sh recover` |
| `Gripper: cerro hasta el tope sin sentir` | no había pieza o el umbral es alto: revisar con GRIP_FUERZA |
| `Gripper: NO INICIO (REVISAR SERVO/SENSOR)` | revisar cables PTB13/PTD1 y reiniciar la NXP |
| `tardaria XX s y el maximo es 60 s` | sliders de RViz en 1.0 o dividir el movimiento |
| `La NXP no contesta STATUS` | revisar USB y reiniciar la NXP (en GUARDADO) |
| `moma_bringup viene de ...` | `~/.bashrc` carga otro workspace; quitarlo o abrir una terminal nueva |
| `Start state ... in collision` (MoveIt) | el brazo toca algo en la escena; revisar objetos |
| `start point deviates from current robot state` | volver a dar Plan |
| Nav2 no llega a la meta | revisar que no haya obstáculos en el mapa de costos; la meta debe estar fuera de ellos |

## Contenido

```
start.sh               arranque de TODO el robot (revisa puertos, compila si hace falta, pide confirmar)
save_map.sh            guardar el mapa (con ./start.sh ... map corriendo) en maps/
cobot.sh / demo.sh     órdenes rápidas del brazo y gripper / rutinas de demo
demo_poses.yaml        posiciones y rutinas de la demo
nodes/
  arm_bridge.py        puente del brazo V5: trayectorias continuas + gripper
  arm_bridge_base.py   base del puente (telemetría, STOP, RECOVER)
  moma_horizontal.py   gripper horizontal a un punto (x, y, z)
tools/
  console.py           vista limpia de la terminal (la usa start.sh)
  cobot.py / demo.py   los usan cobot.sh y demo.sh
  moma_ir.py           mandar un punto a moma_horizontal desde la terminal
  terminal_nxp.py      órdenes directas a la NXP (calibrar gripper; start.sh APAGADO)
src/
  moma_chassis_description/   modelo del chasis con LiDAR e IMU
  moma_arm_description/       modelo del brazo
  moma_description/           robot completo: chasis + brazo + cámara
  moma_moveit_config/         MoveIt (grupo "brazo", pose "guardado")
  moma_wheels/                puente de ruedas: odometría + IMU
  moma_camera/                cámara + calibración
  moma_bringup/               launch único (moma.launch.py), Nav2, EKF, filtro del LiDAR, slam_toolbox, AMCL y RViz
  moma_vision/                detector de la pieza (YOLO en ONNX) y servicio /part/locate
  moma_xbox/                  control de Xbox: ruedas, fantasma del brazo, gripper y STOP
maps/                  mapas guardados (mapa_laboratorio.yaml + .pgm)
vision.sh              secuencia de agarre por pasos (tools/vision.py)
teclado.sh             mover las ruedas con el teclado (teleop_twist_keyboard)
ruta.sh                rutina completa: navegar + buscar + agarrar + dejar (tools/ruta.py)
estaciones.yaml        estaciones del chasis en el mapa para ruta.sh
vision_env/            entorno de Python con onnxruntime (se crea en la NUC; no va en git)
```

El firmware NO va en este workspace: el del brazo está en `../firmware/Tlaloc_Cobot` (proyecto S32DS); el de ruedas
se encuentra en [Motores_AMR_IMU](../firmware/Motores_AMR_IMU/README.md).

## Nombres nuevos (respecto a filiV5)

| Antes | Ahora |
|---|---|
| `./arrancar.sh` | `./start.sh` |
| `amr_description` | `moma_chassis_description` |
| `compa_fili_pc` | `moma_arm_description` |
| `moma_navigation` | `moma_wheels` + `moma_bringup` |
| `moma_camara` | `moma_camera` |
| robot `COMPA_FILI_COMPLETOURDF` | `moma` |
| `moma_moveit_bridge_V5.py` / `_base.py` | `nodes/arm_bridge.py` / `nodes/arm_bridge_base.py` |
| `amr_bridge` | `wheel_bridge` |
| `nav2_sim.yaml` | `nav2_params.yaml` |
| `herramientas/`, `nodos/` | `tools/`, `nodes/` |
| `demo_posiciones.yaml` | `demo_poses.yaml` |
| `moma_V5.launch.py` | `ros2 launch moma_bringup moma.launch.py` (lo llama start.sh) |

Sin cambio: joints (`Joint_0`..`Joint_3`), frames (`base_link`, `amr_base_link`, ...), tópicos y servicios
(`/cobot/stop`, `/gripper/abrir`, `/moma/objetivo`, ...).

## Verificación antes de ejecutar la rutina

Las estaciones inicio, recoger y dejar y el punto fijo de depósito ya están en estaciones.yaml. Verificar su correspondencia física con el mapa y la pieza antes de operar. El equipo reporta ejecución integrada; no se recuperaron registros completos de ciclos ni métricas de precisión. Los parámetros de agarre son específicos de la configuración y deben recalibrarse si cambia el montaje.


## Coordinación con FactoryTalk Optix

El puente [optix_rutina.py](tools/optix_rutina.py) recibe órdenes en amr1/comando, inicia o detiene ruta.sh y publica estado, rutina y entrega mediante MQTT QoS 1. El archivo de credenciales por defecto es ~/.config/tlaloc/optix.env, fuera del repositorio. Las variables requeridas son OPTIX_MQTT_HOST, OPTIX_MQTT_PORT, OPTIX_MQTT_USER y OPTIX_MQTT_PASS; AMR_ID es opcional. No incluir valores reales en Git. Ver [contrato de interfaces](../06_Communications/contrato-interfaces-moma.md). No ejecutar una rutina manual simultáneamente con la lanzada por el puente.

## Publicación del respaldo — 5/12/2026

Se incorporaron el paquete Xbox, los lanzadores, la rutina MQTT, cambios de web, ruta, visión, estaciones y puente de ruedas. Los fuentes seleccionados coinciden con el respaldo; excepción: `run.sh` usa variables de entorno para que los números de serie USB no queden publicados. Antes de usarlo, exportar `MOMA_ARM_PORT` y `MOMA_WHEEL_PORT` con las rutas locales correctas. Las configuraciones privadas de red, README_AI y copias temporales permanecen en el respaldo privado; las instrucciones de red específicas del laboratorio requieren esos archivos. La regla udev de permisos amplios es opcional y debe revisarse con el administrador antes de instalarla. Se comprobó sintaxis Python/Bash; no se ejecutó ROS ni hardware. [Firmware](../firmware/README.md) · [Revisión](../09_Documentation/actualizacion-respaldos-2026-12-05.md).

## Referencia de entrega

[README_AI público](../README_AI.md) · [Estaciones finales](estaciones.yaml) · [Poses finales](demo_poses.yaml) · [Video demostrativo](https://youtu.be/Q15CuhS-AMk). Los valores YAML vigentes prevalecen sobre las referencias históricas del respaldo. El estado de entrega y las dependencias pendientes de reproducción están en el [expediente de cierre](../11_PMI/08-cierre/estado-entrega-2026-12-06.md).
