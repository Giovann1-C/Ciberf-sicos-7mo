# Paquete para probar los motores del AMR (FRDM-A-S32K344 + 2 RoboClaw)

Con esto cualquiera del equipo puede **mover las 4 ruedas desde la PC** con un HMI en Python, sin la NUC ni ROS.
Versión: **2026-11-17**. Probado el 2026-11-16 con el robot en el aire: las 4 ruedas avanzan hacia adelante y el PI las regula
(1.5 rad/s, 25 s seguidos sin cortes).

## ⚠️ Seguridad: lee esto primero
- **Pon el robot en el aire** (ruedas sin tocar el piso) para toda prueba. El HMI mueve motores de verdad.
- El firmware limita el duty a ~12 % y apaga los motores solo si pasan **600 ms** sin recibir órdenes (si cierras el HMI o se cae el cable, frenan).
- Los RoboClaw siguen con el **último comando** si dejan de oír la placa. Configura el **Serial Timeout** en Motion Studio (~0.2 s).
- **Fuente de 24 V**: ajústala a 24.0 V y deja la perilla quieta. Fuera de 22.5–26.5 V los RoboClaw entran en alarma (LED rojo) y no mueven nada.
  Límite de corriente al máximo; con cuatro motores arrancando un límite bajo tumba el voltaje.
- Ten a la mano el interruptor de la fuente para cortar todo.

## Qué trae
```
LEEME.md                         este archivo
iniciar-hmi.bat / .sh            abre el HMI (detecta la placa sola)
diagnostico.bat / .sh            revisa el montaje SIN mover motores
firmware/tools/                  hmi_ruedas.py, perfiles_direccion.py, fwconsole.py, diagnostico_solo_lectura.py
firmware/core, port/             el firmware en C (para leerlo o recompilarlo)
firmware/docs, README.md         pines, etapas de prueba, detalles de la placa
proyecto-s32ds/Motores_AMR.zip   proyecto de S32 Design Studio listo para compilar y flashear (sin binarios)
```

## Qué necesitas
- **Hardware:** FRDM-A-S32K344, 2 RoboClaw 2x45A, 4 motores con encoder, fuente de 24 V, cable USB-C a J11 de la placa.
- **Software:** Python 3.9 o más (con tkinter; viene con el instalador de python.org) y `pip install pyserial`.
  Para recompilar el firmware: **S32 Design Studio** con el RTD del proyecto (solo si vas a cambiar el firmware).

```bash
pip install pyserial
```

## Cableado
RoboClaw en **Packet Serial, 115200 baud**, direcciones **0x80** (FL y FR) y **0x81** (RL y RR). Se configuran con Motion Studio por su USB.

| Señal | FRDM-A-S32K344 | RoboClaw |
|---|---|---|
| UART del 0x80, TX | **J2-7** (PTB16) | **S1** |
| UART del 0x80, RX | **J2-5** (PTB17) | **S2** |
| UART del 0x81, TX | **J2-3** (PTC10) | **S1** |
| UART del 0x81, RX | **J2-1** (PTC11) | **S2** |
| GND común | **J2-13** | GND de señal de **los dos** RoboClaw |
| Paro de emergencia | **J2-11** (PTB14) | contacto NC hacia GND (J2-13) |

- **Sin paro cableado** une J2-11 con J2-13 con un cable; si no, la consola dice `ERR paro activo` y no deja mover nada.
- Mapa de ruedas (el firmware ya lo trae): **FL** → 0x80 M1, **FR** → 0x80 M2, **RL** → 0x81 **M2**, **RR** → 0x81 **M1**.
  Cada encoder va al `EN` del **mismo canal** que su motor. Si recableas distinto, ajusta `AMR_WHEEL_MAP` en `firmware/core/amr_config.h`
  (o en caliente con `sign` en la consola, y para probar el mapa rápido: gira cada rueda a mano y mira `enc`).
- Pon S1, S2 y GND **trenzados, cortos y lejos de los cables de motor y batería**. Es la causa número uno de fallos (ver abajo).

## 1. Flashear el firmware (una sola vez)
Si ya hay una placa con el firmware en modo bring-up, salta al paso 2.
1. Descomprime `proyecto-s32ds/Motores_AMR.zip` en una ruta **SIN espacios** (por ejemplo `C:\s32\Motores_AMR`). Con espacios, S32DS rompe los includes.
2. S32DS → **File → Import → Existing Projects into Workspace** → esa carpeta.
3. Verifica que `src/amr_config.h` diga `#define AMR_FIRMWARE_MODE AMR_MODE_BRINGUP` (es el valor por omisión) y que en
   *Project → Properties → C/C++ Build → Settings → Preprocessor* **no** esté `AMR_FIRMWARE_MODE=1`.
4. **Project → Clean Project**, luego **Build**, y flashea con el depurador (J11 / OpenSDA).
5. Pulsa reset. LED verde parpadeando = el firmware corre.

> Enlace con la PC: por el **USB de la placa (J11)** usa LPUART6 (`amr_board.h`). Es lo que se usa hoy. Si otro equipo necesita la LPUART6,
> cambia a LPUART13 con un adaptador USB-UART de 3.3 V (J2-18 TX, J2-20 RX, J2-13 GND): tres líneas en `amr_board.h` y generar esa instancia en Config Tools.

## 2. Revisar el montaje sin mover nada
```
diagnostico.bat          (Windows)        bash diagnostico.sh          (Linux)
```
Mira que la placa conteste, que los **dos RoboClaw respondan** y estén en 22.5–26.5 V, que la comunicación esté limpia en reposo y que los encoders no se muevan solos.
Termina con una lista de lo que hay que arreglar. **Hazlo siempre antes del HMI.**

Prueba de oro de los encoders (motores parados, sin fuerza): gira cada rueda a mano **una vuelta hacia adelante**; en la consola `enc` esa
columna debe cambiar unos **4096 ticks**. Si cambia ±1, o se mueve la columna de otra rueda, hay un cable A/B cortado o cruzado.

## 3. Abrir el HMI y mover las ruedas
```
iniciar-hmi.bat          (Windows)        bash iniciar-hmi.sh          (Linux)
```
(o `python firmware/tools/hmi_ruedas.py [PUERTO]`). Cierra antes cualquier consola o Motion Studio que tenga el puerto.
1. Pulsa **Conectar**. 2. Marca **HABILITAR movimiento**. 3. En **Perfiles de dirección** elige **Adelante** con **Magnitud** baja (0.5–1 rad/s). 4. Las 4 ruedas deben girar **hacia adelante**.
**PARO (barra espacio)** y **Todas a 0** detienen todo.
Hay perfiles de atrás, laterales, giros y diagonales, sliders por rueda y un panel de cinemática (vx, vy, wz) que calcula la velocidad de cada rueda del mecanum.
Si cierras la ventana o se cae el cable, los motores frenan solos.

## Consola de texto (para diagnosticar)
`python firmware/tools/fwconsole.py [PUERTO]` — escribe `help`. Los útiles:

| Comando | Qué hace |
|---|---|
| `ver` / `bat` | versión y voltaje de cada RoboClaw (si dice `SIN RESPUESTA`, no hay comunicación con esa unidad) |
| `enc` | ticks de las 4 ruedas (FL FR RL RR) |
| `map` / `sign W SM SE` | ver / cambiar en caliente el signo del motor (SM) y del encoder (SE) de la rueda W (0..3) |
| `jog p r0 r1 r2 r3` | las 4 ruedas a rad/s con PI (renovar a 10 Hz; se apaga a 600 ms) **— mueve motores** |
| `diag` / `diag r` | contadores de errores de comunicación por RoboClaw (ok, timeout, parcial, crc, nack) |
| `scan` / `loop U` | busca RoboClaw en 0x80–0x87 / prueba la UART con un puente TX–RX |
| `stop` | para todo |

## Si algo falla
| Síntoma | Qué significa / qué hacer |
|---|---|
| El HMI no abre el puerto | otro programa lo tiene (consola, Motion Studio, otro HMI). Ciérralo. |
| La placa no contesta nada | el firmware está en modo RUN o no es el correcto. Compila en BRING-UP (paso 1) y flashea otra vez. |
| `ver` dice `SIN RESPUESTA` en una unidad | alimentación del RoboClaw, GND común, S1/S2 cruzados (TX→S1, RX←S2) o el RoboClaw no está en Packet Serial / 0x80 / 115200. |
| `ERR paro activo` | falta el puente J2-11 ↔ J2-13 (o el paro NC está abierto). |
| LED **rojo** en los RoboClaw | voltaje fuera de rango (22.5–26.5 V). Ajusta la fuente; si sigue, apaga y prende. |
| Se corta con `STOP (RoboClaw no contesta)` | mira `diag`. `timeout` = no llegó nada; `crc`/`parcial` = **ruido** en S1/S2. Soluciones: GND directo, cables trenzados y lejos de la potencia, capacitor cerámico de 0.1 µF en las terminales de cada motor. Un puñado de errores aislados es normal: el firmware reintenta y tolera hasta 10 ciclos seguidos. |
| Una rueda gira al revés | corrige el signo en `AMR_WHEEL_MAP` (motor y encoder **juntos**) o en caliente con `sign W -1 -1`. |
| El contador de una rueda cuenta ±1 o cuenta el de otra | cable de encoder A/B cortado, mal prensado, o unido al de otra rueda. |
| Una rueda gira "más rápido" que las demás | casi siempre su encoder no cuenta (el PI la manda al tope). Revisa la prueba de oro. |
| Funciona un rato y luego deja de funcionar | falso contacto en un quick connector o ruido. Corre `diag` justo cuando falle y mira qué unidad acumula errores. |

## Para probar sin placa (opcional, Linux/WSL con `make`)
```bash
cd firmware/port/posix && make && make test     # compila el simulador y corre las pruebas del núcleo
cd ../../tools && python3 test_bringup_sim.py
```

## Lo que NO hace este paquete
No incluye la NUC, ROS 2 ni Nav2 (eso está en `navegacion/` del repo). No calibra `r` ni `lx+ly`: `firmware/core/amr_config.h` trae valores **provisionales**.
