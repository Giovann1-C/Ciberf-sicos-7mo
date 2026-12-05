# Firmware de la FRDM-A-S32K344 (control de bajo nivel del AMR)

[Inicio de MoMA](../../../../README.md) · [Área de documentación](../README.md) · [Referencia relacionada](../../../../firmware/Motores_AMR_IMU/README.md)

> **Contexto de la revisión del 5/12/2026:** Versión histórica de banco, conservada para reproducir la identificación y sintonización. La NXP inferior de entrega utiliza tramas binarias a 230400 baud.


**Si vas a conectar los motores por primera vez, empieza por [docs/etapas-control-motores.md](docs/etapas-control-motores.md).**
Los datos de la placa, leídos de su manual, están en [docs/hechos-frdm-a-s32k344.md](docs/hechos-frdm-a-s32k344.md).

Hace cinco cosas:
1. **Consola de bring-up** (texto, por el USB de la placa) para probar cableado, encoders, motores, identificar y sintonizar el PI.
2. Habla con la NUC por USB-serie con el protocolo de `amr_bridge` (CMD, STATE, CAN_TX, CAN_RX).
3. Watchdog: si no llega un CMD válido en 250 ms, frena.
4. Cinemática mecanum, PI por rueda y RoboClaw por Packet Serial (encoders 16/17, duty 34, batería 24, versión 21).
5. Puerta CAN para el brazo: lo que la NUC publica en `/arm/can_tx` sale al bus; lo del bus llega a `/arm/can_rx`.

Se elige el modo en `core/amr_config.h`: `AMR_FIRMWARE_MODE = AMR_MODE_BRINGUP` (por defecto, motores detenidos hasta que tú lo ordenes) o `AMR_MODE_RUN`.

```
core/            lógica portable (no toca hardware)
  bringup.c        consola de texto: ver, bat, enc, duty, step, pid, gains, sign...
  wheels.c         4 ruedas: mapa RoboClaw, encoders, velocidad filtrada, PI
  amr_app.c        modo marcha: watchdog, cinemática, puerta CAN
  amr_proto.c      tramas y CRC (igual a protocol.py de la NUC)
  roboclaw.c       Packet Serial
  amr_config.h     parámetros (geometría, PI, mapa de ruedas, direcciones, límites)
  amr_hal.h        interfaz de hardware
port/s32k3_rtd/  la FRDM con drivers RTD
  amr_board.h      ← LO ÚNICO QUE CAMBIAS: qué LPUART, FlexCAN y pines
  hal_s32k3.c      implementación con RTD
  main.c           arranque
port/posix/      el mismo firmware en PC, con RoboClaw y motores simulados
tests/           pruebas del núcleo
tools/           fwconsole.py (cliente), ident_pid.py (identifica y sintoniza), test_bringup_sim.py
docs/            etapas-control-motores.md, hechos-frdm-a-s32k344.md
```

## Estado (2026-11-05)
| Parte | Estado |
|---|---|
| Núcleo + pruebas | ✅ compila con `-Wall -Wextra -Werror -Wconversion` en PC y con el GCC 10.2 de S32DS para Cortex-M7 (~8 KB de código); pruebas pasan |
| Camino completo de bring-up en simulador | ✅ `ver`, `bat`, `enc`, límites, `duty`, `step`, identificación, sintonía automática, `pid`, paro: 26 comprobaciones |
| Firmware en PC contra la NUC | ✅ sigue `vy`=0.201 m/s y `wz`=0.502 rad/s; paro y watchdog frenan; CAN de ida y vuelta |
| Datos de la placa | ✅ UART del USB (LPUART6, PTA15/16), CAN0 (PTA6/7, J15), LED RGB, pines J2: leídos del manual |
| HAL RTD de la FRDM | ✅ 2026-11-06: compilado en S32DS (proyecto `Motores_AMR`) y probado en la placa: consola, RoboClaw, duty, step y PI |
| LPUART4 en PTB16/PTB17 | ✅ funciona con el RoboClaw 0x80 a 115200 (Swap Encoders activado en el RoboClaw) |
| PI en banco (un RoboClaw, 2 motores sin rueda) | ✅ identificado y sintonizado: [datos/2026-11-06-banco-un-roboclaw](datos/2026-11-06-banco-un-roboclaw/README.md) |
| Ticks por vuelta, carga real, segundo RoboClaw | ⏳ pendiente |

## 1. Crear el proyecto en S32 Design Studio
1. *File → New → S32DS Application Project*, procesador **S32K344**, SDK **PlatformSDK_S32K3 (RTD)**.
   Crea el proyecto en una ruta **sin espacios** o arregla los includes (ver nota del final).
2. Abre el `.mex` (Config Tools) y agrega en **Peripherals**:
   - **Siul2_Port** y **Siul2_Dio** (pines y GPIO).
   - **Lpuart_Uart** × 2 instancias, modo **polling**, 8N1:
     - **LPUART6** (el USB J11, **la que se usa hoy**) y **LPUART13** (adaptador USB-UART en PTC26/PTC27, el destino cuando otros equipos necesiten la 6): la consola/NUC. Crea las dos; `amr_board.h` elige cuál se inicializa. **115200** en Config Tools. En modo marcha queda igual: **115200** (verificado en la placa el 2026-11-12). Subirla por código (`AMR_NUC_BAUD`) no funcionó aún, y 921600 con el reloj de esta LPUART da 3.6 % de error.
     - **LPUART4**: el RoboClaw. El baud que tenga el RoboClaw (recomendado **115200**).
   - **FlexCAN** (Can_43_FLEXCAN, capa IP): 1 controlador, **500 kbit/s** clásico (sin FD), modo **polling**. Se puede dejar para después con `AMR_CAN_ENABLED 0` en `amr_board.h`.
   - **OsIf**: deja **OsIfUseSystemTimer en false**, como en tu laboratorio LAB1_CAN. (Si lo activas, Config Tools exige
     configurar exactamente un contador y marca el error "The number of OsIf Counters must be exactly one".)
3. En **Pins** asigna los pines (LPUART6 en PTA15/PTA16, LPUART13 en PTC26/PTC27, LPUART4 en PTB16/PTB17, FlexCAN0 en PTA6/PTA7) y como GPIO
   (sin Identifier: `amr_board.h` usa los medios puertos `PTx_L_HALF`/`PTx_H_HALF`, como tu laboratorio):
   PTC20 y PTC21 salidas (transceptor CAN), PTA29/PTA30/PTA31 salidas (LED), PTB14 entrada con pull-up (paro).
4. *Update Code* para generar `generate/`.
5. Copia `core/*` y `port/s32k3_rtd/*` a `src/` del proyecto (reemplaza el `main.c`).
6. Ajusta `amr_board.h` con las instancias y nombres generados (abre `generate/include/*_Cfg.h`
   para ver cómo se llamaron `Lpuart_Uart_Ip_xHwConfigPB_N` y la config de FlexCAN).
7. Compila. Si un nombre no existe, el error dice cuál: corrígelo en `amr_board.h`.

## 2. Qué conectar
| Señal | Instancia en `amr_board.h` | FRDM-A-S32K344 (del manual) | Va a |
|---|---|---|---|
| UART consola/NUC | `AMR_NUC_LPUART_INST` = **6** (hoy) o 13 | **LPUART6**: USB J11 (PTA15/PTA16), sin cableado. **LPUART13**: **PTC26 TX = J2-18**, **PTC27 RX = J2-20**, GND = J2-13 | USB al PC/NUC (LPUART6), o adaptador USB-UART 3.3 V con TX↔RXD y RX↔TXD (LPUART13) |
| UART RoboClaw | `AMR_RC0_LPUART_INST` = 4 | **PTB16 TX = J2-7**, **PTB17 RX = J2-5**, **GND = J2-13** (función LPUART4 a confirmar en Pins) | S1 (entrada) y S2 (salida) del RoboClaw, GND común |
| CAN | `AMR_CAN_INST` = 0 | **FlexCAN0** → TJA1043 → **J15**: 1 CAN_H, 2 CAN_L, 3 GND. STB = PTC20 y EN = PTC21 en alto | CAN_H / CAN_L del brazo; 120 Ω en cada extremo |
| Paro | `AMR_ESTOP_*` | Sugerido **PTB14 = J2-11**, con el GND de **J2-13** al lado | contacto NC del paro; abierto = paro |
| LED | `AMR_LED*_` | LED RGB de la placa: PTA29 R, PTA30 G, PTA31 B (activos en alto) | — |

- RoboClaw: dos unidades con direcciones **0x80** (FL y FR) y **0x81** (RL y RR), configuradas en Motion Studio. Primero conecta **una sola**; para la segunda lee la etapa 4 de la guía (mismo UART con 1 kΩ en serie en cada S2, o un UART por unidad con `AMR_RC1_*`).
- La lógica de la FRDM es de **3.3 V**. Mide el S2 del RoboClaw en reposo antes de conectarlo.
- **El paro de emergencia real corta la potencia de los motores por hardware.** La entrada `ESTOP_IN` es solo informativa para el firmware.

## 3. Mapa de ruedas y signos
Con la consola, sin recompilar: `map` muestra los signos y `sign W SM SE` los cambia en caliente.
Cuando estén bien, cópialos a `AMR_WHEEL_MAP` en `core/amr_config.h`.
1. Robot en el aire. `encw 20` y girar cada rueda a mano hacia adelante: los ticks deben subir (si no, `sign W 1 -1`).
2. `duty W 800 1500`: con duty positivo la rueda gira hacia adelante (si no, `sign W -1 1`).
3. Con `vy` > 0, FL y RR van hacia atrás y FR y RL hacia adelante.
4. Mide `AMR_TICKS_PER_REV` girando una rueda una vuelta a mano y leyendo `enc`.

## 4. En la NUC
```bash
sudo apt install -y ros-jazzy-can-msgs           # para la puerta CAN
~/nuc/03-udev-mcu.sh --listar                     # con la FRDM conectada por USB
~/nuc/03-udev-mcu.sh VID:PID SERIAL               # crea /dev/amr_mcu
ros2 launch amr_bringup robot.launch.py           # puerto /dev/amr_mcu, 115200
ros2 topic echo /diagnostics --field status       # debe decir 'ok'
ros2 topic pub --once /arm/can_tx can_msgs/msg/Frame "{id: 291, dlc: 2, data: [1, 2, 0, 0, 0, 0, 0, 0]}"
ros2 topic echo /arm/can_rx
```
(En modo marcha. `baud` del yaml = baud de la LPUART6 (115200). Con `AMR_NUC_BAUD` distinto de 0 la HAL intenta reprogramarla; en el depurador `g_nuc_baud` muestra el resultado (0 = no se reprogramó).)

## 5. Probar sin la placa (PC o NUC)
```bash
cd port/posix && make && ./test_core
./amr_fw_sim --link /tmp/amr_mcu --bringup &      # consola de texto con RoboClaw simulado
python3 ../../tools/fwconsole.py /tmp/amr_mcu
python3 ../../tools/test_bringup_sim.py ../port/posix/amr_fw_sim    # prueba completa del camino
./amr_fw_sim --link /tmp/amr_mcu &                # modo marcha, para la NUC
touch /tmp/amr_estop                               # simula el paro; rm para soltarlo
```
Parámetros del motor simulado: `SIM_K`, `SIM_TAU`, `SIM_DEADBAND` (variables de entorno). Responde los comandos 16/17/21/24/34 como un RoboClaw y hace eco de CAN (devuelve cada trama con id+1).

## Notas
- Ruta con espacios: si el proyecto queda dentro de `Claude enviromental`, en `.cproject` pon entre `&quot;` los includes `${ProjDirPath}/generate/include` y `${ProjDirPath}/RTD/include`.
- Un ciclo del RoboClaw son 54 bytes (4 lecturas de encoder + 2 escrituras de duty): **~4.7 ms a 115200**, pero **~14 ms a 38400**, que no cabe en 10 ms. Sube el baud del RoboClaw a 115200 o más en Motion Studio, o sube `AMR_CTRL_PERIOD_MS` a 20.
- En la consola, el tope de duty es `AMR_BRINGUP_MAX_DUTY` (4000 de 32767) y se puede subir con `limit` hasta 16000. Cualquier tecla detiene una prueba y ninguna dura más de 8 s.
