# Firmware de Tláloc (FRDM-A-S32K344): control de las ruedas, enlace con la NUC e IMU

> Recopilado el 2026-11-30 por Rodrigo Herrera (con asistencia de Claude).
> **Código fuente original, sin copiar ni modificar:**
> [`proyecto-reto/08-software/control/firmware-frdm-s32k344/`](../proyecto-reto/08-software/control/firmware-frdm-s32k344/).
> Su [README](../proyecto-reto/08-software/control/firmware-frdm-s32k344/README.md) tiene el procedimiento completo
> de S32 Design Studio, Config Tools y conexiones.

## 1. Objetivo y descripción funcional
El firmware corre en Tláloc, el apodo de la tarjeta **FRDM-A-S32K344** (MCU NXP S32K344, Cortex-M7). Hace cinco cosas:
1. Recibe de la NUC la velocidad deseada del cuerpo $(v_x, v_y, \omega_z)$.
2. Calcula la cinemática inversa mecanum.
3. Cierra un **lazo PI de velocidad por rueda a 100 Hz** que comanda el *duty* de dos RoboClaw.
4. Devuelve a la NUC velocidades, ticks de encoder, banderas y voltaje de batería a 50 Hz.
5. Hace de puerta CAN hacia el brazo y (desde el 2026-11-21) lee una IMU MPU-6050.

Tiene dos modos (`AMR_FIRMWARE_MODE` en `core/amr_config.h`):
- **Bring-up:** consola de texto por USB para probar el cableado, identificar los motores y sintonizar.
- **Marcha:** protocolo binario con la NUC.

## 2. Requisitos y restricciones
- El PI debe ser propio del MCU: la rúbrica evalúa el PI/PID propio, así que no se usa el PID interno del RoboClaw (cambio CC-002).
- Las protecciones del RoboClaw (corriente, voltaje y timeout) permanecen activas.
- Si no llega un comando válido en 250 ms, el robot frena (watchdog).
- Lógica de 3.3 V.

## 3. Arquitectura del software
```mermaid
flowchart TB
  subgraph core["core/ (portable, C99)"]
    APP["amr_app.c: planificador 10/20/1000 ms, watchdog"]
    PROTO["amr_proto.c: tramas 0xAA55 + CRC16"]
    WH["wheels.c: mapa de ruedas, velocidad filtrada, PI"]
    RC["roboclaw.c: Packet Serial"]
    BR["bringup.c: consola de pruebas"]
    IMU["imu.c: MPU-6050, filtro complementario"]
  end
  HALs["port/s32k3_rtd: HAL con RTD de NXP"] --> core
  HALp["port/posix: el mismo firmware en PC con RoboClaw y motores simulados"] --> core
```
Las mismas fuentes `core/` se compilan:
- Con `-Wall -Wextra -Werror -Wconversion` en PC, con pruebas unitarias (`tests/test_core.c`).
- Con el GCC 10.2 de S32DS para la placa (~8 KB de código).

### Parámetros de tiempo (`core/amr_config.h`)
| Constante | Valor | Uso |
|---|---|---|
| `AMR_CTRL_PERIOD_MS` | 10 ms (100 Hz) | Lazo PI de ruedas |
| `AMR_STATE_PERIOD_MS` | 20 ms (50 Hz) | Trama STATE hacia la NUC |
| `AMR_IMU_PERIOD_MS` | 20 ms (50 Hz) | Lectura de la IMU |
| `AMR_BATT_PERIOD_MS` | 1000 ms | Lectura de la batería |
| `AMR_WATCHDOG_MS` | 250 ms | Frenado sin comando |
| `AMR_RC_TIMEOUT_MS` | 5 ms | Espera de respuesta del RoboClaw |

Un ciclo con el RoboClaw (4 lecturas de encoder + 2 escrituras de duty) son 54 bytes: ~4.7 ms a 115 200 baud y
~14 ms a 38 400 baud, que **no cabe** en el periodo de 10 ms. Por eso se fijó 115 200 baud.

## 4. Fundamentos matemáticos
### 4.1 Cinemática inversa mecanum (configuración en X; orden FL, FR, RL, RR)
$x$ hacia el frente, $y$ a la izquierda, $\omega_z$ antihorario. $k = l_x + l_y$; $r$ es el radio de la rueda [m].

$$\begin{bmatrix}\omega_{FL}\\ \omega_{FR}\\ \omega_{RL}\\ \omega_{RR}\end{bmatrix} = \frac{1}{r}
\begin{bmatrix}1 & -1 & -k\\ 1 & 1 & k\\ 1 & 1 & -k\\ 1 & -1 & k\end{bmatrix}
\begin{bmatrix}v_x\\ v_y\\ \omega_z\end{bmatrix}$$

La cinemática directa (odometría) es la pseudoinversa:
- $v_x = \tfrac{r}{4}\sum\omega_i$
- $v_y = \tfrac{r}{4}(-\omega_{FL}+\omega_{FR}+\omega_{RL}-\omega_{RR})$
- $\omega_z = \tfrac{r}{4k}(-\omega_{FL}+\omega_{FR}-\omega_{RL}+\omega_{RR})$

Implementación de referencia: [`kinematics.py`](../proyecto-reto/08-software/navegacion/amr_ws/src/amr_bridge/amr_bridge/kinematics.py).

**Parámetros en uso (PROVISIONALES):** $r = 0.0747$ m, $l_x = 0.25$ m, $l_y = 0.28$ m ($k = 0.53$ m).
**Valores del CAD v7:** $r = 0.0845$ m, $k = 0.457$ m. No se han adoptado; ver [01_Mechanical](../01_Mechanical/plataforma-movil-mecanum.md) §11.

### 4.2 Modelo de la planta e identificación
Modelo de primer orden con retardo (FOPDT), con zona muerta $d_0$:

$$G(s) = \frac{\omega(s)}{u(s)} = \frac{K e^{-\theta s}}{\tau s + 1}, \qquad \omega_{ss} = K (u - d_0)$$

- $u$: duty del RoboClaw, de −32 767 a 32 767.
- $\omega$: velocidad de la rueda en rad/s, medida con $N = 4096$ ticks/vuelta **provisional**.

[`tools/ident_pid.py`](../proyecto-reto/08-software/control/firmware-frdm-s32k344/tools/ident_pid.py) ajusta
$K$ y $d_0$ por regresión sobre escalones de 1500, 2500 y 3500 de duty, y estima $\tau$ y $\theta$.

### 4.3 Ley de control (`core/wheels.c`)
Sintonía IMC / λ [2]:
- $k_{ff} = 1/K$
- $k_p = \tau/(K\lambda)$
- $k_i = k_p/\tau$
- $\lambda = \max(\tau, 0.08\ \text{s})$
- $d_b = d_0$

$$u = k_{ff}\, r_\omega + k_p e + d_b\,\mathrm{sgn}(r_\omega) + \mathrm{sat}_{\pm I_{max}}\!\Big(\sum k_i e\, \Delta t\Big),
\qquad e = r_\omega - \hat\omega$$

Detalles de la implementación:
- **Velocidad medida:** se filtra con un filtro de primer orden discreto, $\hat\omega_k = \alpha\,\omega_k + (1-\alpha)\hat\omega_{k-1}$, con $\alpha = 0.35$.
- **Anti-windup por saturación:** la integral solo acumula si $u$ no satura o si el error ayuda a salir de la saturación. Tope de la integral: $I_{max} = 1500$.
- **Anti-windup por retardo (agregado tras el banco del 2026-11-07):** mientras la rueda no se mueve ($|\hat\omega| < 0.05$ rad/s) con referencia distinta de cero, la integral no acumula durante `AMR_PID_STALL_S` = 0.25 s. Si sigue quieta después de ese tiempo, se libera para vencer la fricción.
- **Rampa de referencia:** 40 rad/s². **Límite de velocidad:** 20 rad/s.

### 4.4 IMU (MPU-6050)
No tiene fusión interna ni magnetómetro, así que el firmware:
- Calcula roll y pitch con un filtro complementario, $\alpha = 0.98$ ($\tau \approx 1$ s).
- Integra el yaw a partir de $g_z$, con zona muerta de 0.3 °/s.
- Mide el sesgo del giroscopio con 100 muestras (~2 s) con el robot quieto al arrancar.

El yaw tiene deriva: sirve para la velocidad angular y el rumbo relativo, no como rumbo absoluto.

## 5. Protocolo con la NUC
Ver [06_Communications](../06_Communications/protocolo-serie-nuc-tlaloc.md).

## 6. Procedimiento de instalación y ejecución (resumen)
1. Proyecto S32DS para el S32K344 con PlatformSDK_S32K3 (RTD). En Config Tools: Siul2_Port/Dio, Lpuart_Uart (LPUART6,
   13 y 4, polling, 8N1, 115 200), FlexCAN (500 kbit/s, polling), LPI2C1 (400 kHz, maestro, polling) y OsIf con
   `OsIfUseSystemTimer = false`.
2. Copiar `core/*` y `port/s32k3_rtd/*` a `src/` y ajustar los nombres generados en `amr_board.h`.
3. Grabar sin IDE (verificado el 2026-11-26 con otro proyecto de la misma placa):
   `pegdbserver_console.exe -startserver -singlesession -device=NXP_S32K3xx_S32K344 -interface=USBMULTILINK -port=USB1 -flashobjectfile=<elf> -quitafterprogramming -runafterprogramming`.
4. Bring-up por etapas: [`docs/etapas-control-motores.md`](../proyecto-reto/08-software/control/firmware-frdm-s32k344/docs/etapas-control-motores.md).
   Comandos de consola: `ver`, `bat`, `enc`, `encw`, `loop U`, `map`, `sign W SM SE`, `duty W D MS`, `step W D MS`,
   `pid W REF MS`, `gains kp ki kff db`, `diag [r]`, `imu`, `stop`.
5. Simulador en PC: `port/posix`, ejecutable `amr_fw_sim --link /tmp/amr_mcu --bringup`.

**Nota de entorno:** si el proyecto queda en una ruta con espacios, hay que poner entre comillas los includes
`${ProjDirPath}/generate/include` y `${ProjDirPath}/RTD/include` en `.cproject`.

## 7. Versiones del firmware
| Versión | Ubicación | Estado |
|---|---|---|
| Proyecto S32DS `Motores_AMR` (fuentes del 2026-11-16) | PC de Rodrigo; **no está en el repositorio** | **IMPLEMENTADO Y VALIDADO** en la placa: consola, RoboClaw, duty, step, PI y las 4 ruedas en el chasis (2026-11-16). Es la última versión **confirmada en hardware** |
| `firmware-frdm-s32k344/` del repositorio (2026-11-21) | Este repo | La de arriba **más la IMU**: `imu.c`, trama 0x12, LPI2C1 en `amr_board.h` y 63 líneas de `hal_s32k3.c`. `roboclaw.c`, `wheels.c` y `main.c` son idénticos. **IMPLEMENTADO, PENDIENTE DE VALIDACIÓN** (la IMU no se ha probado en la placa) |
| Copias `paquete-amr-linux/firmware` y `paquete-motores-equipo/firmware` | Este repo | Copias para el equipo; pueden estar desfasadas. CONFIGURACIÓN HISTÓRICA |
| Prácticas con el S32K312 (comandos 18/32, PID interno del RoboClaw) | Act. 7.2 de M7, laboratorio del 2026-10-03 | CONFIGURACIÓN HISTÓRICA: la arquitectura CC-002 planeaba el S32K312; desde el 2026-11-05 el MCU es el S32K344 |

## 8. Procedimiento experimental y resultados
Datos crudos en [08_Experimental_Data](../08_Experimental_Data/ensayos-control-ruedas.md).

| Ensayo | Resultado |
|---|---|
| Identificación, 4 motores sin rueda, 24 V (2026-11-06/07) | $K$ = 4.26–4.30×10⁻⁴ rad/s por duty; $d_0$ ≈ 275–340; $\tau$ ≈ 11–12 ms; $\theta$ ≈ 29 ms (FL/FR) |
| PI a 0.8 rad/s, FL/FR, sin anti-windup por retardo | Régimen 0.800 rad/s; sobrepaso del 29–31 %; t₉₀ = 70 ms |
| PI a 0.8 rad/s, RL/RR, sin anti-windup por retardo | Sobrepaso del 53 % / 72 %; RR no se mueve hasta ~80 ms después del escalón |
| PI a 0.8 rad/s, RL/RR, **con anti-windup por retardo** | Sobrepaso del **17 % / 21 %**; t₉₀ = 140 ms; régimen 0.800 rad/s |
| 4 ruedas montadas en el chasis, sin apoyar, fuente de 24 V (2026-11-16) | 25 s continuos sin corte con reintentos; signos del mapa de ruedas confirmados |

Ganancias por defecto: `kp = 175`, `ki = 15500`, `kff = 2327`, `db = 300` (`amr_config.h`).

## 9. Problemas y soluciones
| Problema | Solución |
|---|---|
| RL/RR con mucho más sobrepaso que FL/FR, porque la integral se acumula durante el retardo de arranque | Anti-windup por retardo (§4.3) |
| Pérdida de ~7 % de transacciones con el RoboClaw trasero | `AMR_RC_RETRIES_PER_CYCLE` = 2 y `AMR_RC_MAX_FAILS` = 10. Antes, con 5, el robot se detenía "después de un rato" |
| La velocidad del enlace con la NUC no se pudo subir por código (`AMR_NUC_BAUD`); 921 600 baud da 3.6 % de error con ese reloj | Se queda en 115 200 (verificado el 2026-11-12) |
| Config Tools no ofrece LPI2C en PTA2/PTA3 | IMU en PTC6/PTC7 (LPI2C1) |

## 10. Limitaciones, estado y pendientes
- Las unidades de velocidad son relativas mientras no se mida `AMR_TICKS_PER_REV`.
- La identificación es **sin rueda y sin carga**; hay que reidentificar con el robot apoyado.
- **Pendientes:**
  1. Medir los ticks por vuelta.
  2. Validar la IMU en hardware y su decodificación en la NUC (`/imu/data`).
  3. Volver a LPUART13.
  4. Activar el Serial Timeout de los RoboClaw.
  5. Probar CAN con el brazo real.
  6. Medir la frecuencia real del lazo con 4 ruedas.
  7. Control de posición en cascada (no iniciado).

## 11. Referencias
[1] K. M. Lynch and F. C. Park, *Modern Robotics: Mechanics, Planning, and Control*. Cambridge, U.K.: Cambridge Univ. Press, 2017.
[2] S. Skogestad, "Simple analytic rules for model reduction and PID controller tuning," *J. Process Control*, vol. 13, no. 4, pp. 291–309, 2003.
[3] NXP Semiconductors, *FRDM-A-S32K344 Board User Manual*, UM12406.
