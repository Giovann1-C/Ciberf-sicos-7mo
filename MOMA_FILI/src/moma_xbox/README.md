# moma_xbox · Teleoperación del AMR y brazo

[Workspace](../../README.md) · [Paquetes](../README.md) · [Contrato de comunicaciones](../../../06_Communications/contrato-interfaces-moma.md)

Paquete de ROS 2 (Jazzy). Con un control de Xbox:
- modo **AMR**: mueve las ruedas **omnidireccionales** (`/cmd_vel`): adelante/atrás, de lado, en diagonal y girando;
- modo **COBOT**: mueve un **fantasma** del gripper en X, Y, Z y lo ejecuta con **A** (`moma_horizontal` + MoveIt);
- en los dos: abre/cierra el gripper con un solo botón, STOP y recover.

## 1. Instalar en la NUC (una vez)

```bash
sudo apt install ros-jazzy-joy
cd ~/MOMA_FILI && ./start.sh build         # o: colcon build --symlink-install
```

El paquete ya está integrado en el launch y dependencias de MOMA_FILI. No es necesario copiarlo ni aplicar parches históricos. Revisar que la NUC tenga la misma revisión del workspace.

## 2. Conectar el control a la NUC

El control se conecta a la computadora donde corre el nodo `joy`. Lo más simple y seguro es **la NUC**
(si se cae el Wi-Fi, no importa).

**Por USB:** conectarlo y listo.

**Por Bluetooth:**
1. Control prendido, mantener el botón de emparejar (arriba, junto al USB-C) hasta que el logo parpadee rápido.
   Un control Xbox recuerda un solo equipo Bluetooth: al emparejarlo con la NUC deja de conectarse a la laptop.
2. En la NUC: Configuración → Bluetooth → "Xbox Wireless Controller", o `bluetoothctl` → `scan on`,
   `pair <MAC>`, `trust <MAC>`, `connect <MAC>`.
3. Por Bluetooth Linux lo registra como teclado y `joy` no lo ve. Instalar la regla de udev (una vez):
   ```bash
   sudo cp ~/MOMA_FILI/src/moma_xbox/udev/70-xbox-bluetooth.rules /etc/udev/rules.d/
   sudo udevadm control --reload-rules && sudo udevadm trigger
   ```

**Revisar:** `ros2 run joy joy_enumerate_devices` debe mostrar el control con `Mapped: true`.

## 3. Prueba SOLO de ruedas (recomendada primero)

No necesita el brazo, MoveIt, Nav2, LiDAR ni cámara. Placa de ruedas encendida con el robot QUIETO
(la IMU se calibra los primeros 5 s), robot en el piso con espacio libre, paro físico a la mano.

```bash
source ~/MOMA_FILI/install/setup.bash
ros2 launch moma_xbox xbox.launch.py wheel_port:=/dev/serial/by-id/...      # puerto de la Tlaloc de ruedas
```

Revisar, en este orden, empezando con el stick apenas movido:

| Prueba | Debe pasar |
|---|---|
| Soltar todo | el robot no se mueve |
| **LB** + stick izq. ↑ / ↓ | avanza / retrocede |
| **LB** + stick izq. ← / → | se mueve de lado a la izquierda / derecha (sin girar) |
| **LB** + stick izq. en diagonal | se mueve en diagonal |
| **LB** + stick der. ← / → | gira a la izquierda / derecha en su lugar |
| **LB** + stick izq. + stick der. | avanza y gira al mismo tiempo |
| **LB** + clic en el stick izq. | lo mismo, más rápido (turbo) |
| Soltar **LB** con el stick movido | frena |
| **B** | frena |
| Apagar el control moviéndose | comprobar parada por timeout configurado (no es tiempo de frenado medido) |

Si alguna dirección sale al revés, no es el control: revisar con `ros2 topic echo /cmd_vel`
(adelante = `linear.x` +, izquierda = `linear.y` +, giro a la izquierda = `angular.z` +, convención de ROS).
Si `/cmd_vel` está bien y el robot se mueve mal, el problema está en el puente o el firmware de ruedas.

## 4. Con todo el robot

```bash
./start.sh arm_port:=... wheel_port:=... camera_device:=...      # arranca también el control (xbox:=true)
```
En la consola: `✔ Control: Opened game controller: ...`.

## 5. Desde otra computadora (opcional)

El control conectado a una laptop en la misma red que la NUC:
1. Las dos con ROS 2 Jazzy, el mismo `export ROS_DOMAIN_ID=<n>` y que se vean con `ping`.
2. NUC: `./start.sh ... xbox:=false` (o solo el puente de ruedas).
3. Laptop (con este paquete compilado): `ros2 launch moma_xbox xbox.launch.py`.
4. Laptop: `ros2 topic list` debe mostrar `/odom`, `/joint_states`, ...

Si se cae la red las ruedas frenan solas (el puente manda cero a los 0.5 s sin `/cmd_vel`).

## Botones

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

- El fantasma se ve en RViz (display "Vista previa gripper horizontal"); lo calcula `nodes/moma_horizontal.py`.
- No usar LB mientras Nav2 va a una meta: los dos mandan `/cmd_vel`.

## Parámetros (`config/xbox.yaml`)

| Parámetro | Defecto | |
|---|---|---|
| `vel_x`, `vel_y` | 0.15 m/s | velocidad normal (igual que Nav2) |
| `vel_giro` | 0.5 rad/s | |
| `vel_x_turbo`, `vel_y_turbo` | 0.3 m/s | con clic en el stick izq.; el puente de ruedas recorta a `max_vx`/`max_vy` (0.3) |
| `vel_giro_turbo` | 1.0 rad/s | el puente recorta a `max_wz` (1.0) |
| `zona_muerta` | 0.15 | el Elite 2 marca ~0.04 de drift en reposo |
| `cartesiano_m_s` | 0.08 | m/s del fantasma en modo horizontal |
| `nodes_dir` | `<ws>/nodes` | dónde está `moma_horizontal.py` |

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| `joy_enumerate_devices` vacío por Bluetooth | instalar la regla de udev (paso 2.3) y apagar/prender el control |
| `joy_enumerate_devices` vacío por USB | otro cable (algunos solo cargan) |
| El robot no se mueve, `/cmd_vel` sí cambia | revisar que corra `wheel_bridge` y la terminal (banderas WATCHDOG, PARO) |
| `/cmd_vel` no cambia | ¿se mantiene **LB**? revisar `ros2 topic echo /joy` (LB = botón 9) |
| Se mueve solo | subir `zona_muerta` |
| Botones distintos | `ros2 topic echo /joy` y ajustar los índices `BTN_*` / `EJE_*` en `xbox_teleop.py` |
