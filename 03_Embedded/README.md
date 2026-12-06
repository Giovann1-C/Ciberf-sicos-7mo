# 03 · Control embebido y evolución de firmware

[Inicio del repositorio](../README.md) · [Resumen IEEE](RESUMEN_IEEE.md) · [Índice de fuentes](INDICE_FUENTES.md)

## Propósito

El código actual se conserva en firmware/, no en los paquetes de banco de esta carpeta. Tláloc superior ejecuta trayectorias TRJ y gripper; Tláloc inferior calcula cinemática mecanum, referencias con rampas, PI con prealimentación y telemetría.



## Configuración y datos relevantes

| Placa | Configuración de código |
|---|---|
| Brazo superior | UART texto 115200, 4 CAN IDs, TRJ, Hermite, C1 30 ms mínimo, heartbeat 1200 ms |
| AMR inferior | UART binario 230400, control 100 Hz, STATE 50 Hz, watchdog 250 ms |
| Gripper | PWM / ADC 12 bits, periodo 8 ms, confirmación 3 lecturas |

## Contenido y subsecciones

| Recurso | Descripción |
|---|---|
| [Firmware superior actual](../firmware/Tlaloc_Cobot) | 3 archivos originales y proyecto S32DS previo. |
| [Firmware inferior actual](../firmware/Motores_AMR_IMU) | 19 fuentes y configuración S32DS. |
| [AMR histórico](AMR) | Banco, control, diagnóstico, librerías, seguridad y paquetes anteriores. |
| [Evolución TRJ](moma-evolucion-trayectorias.md) | De SYNC4 a seguimiento continuo. |
| [Firmware y seguridad histórico](brazo-moma-firmware-y-seguridad.md) | Base histórica, no reemplaza TRJ actual. |
| [PI/PD/PID inicial](control-pi-pd-pid-diseno-inicial.md) | Diseño previo de control. |
| [RESUMEN_IEEE.md](RESUMEN_IEEE.md) | Síntesis técnica para el artículo. |
| [INDICE_FUENTES.md](INDICE_FUENTES.md) | Inventario y procedencia documental. |

## Criterios de lectura y validación

Los 22 archivos de aplicación publicados coinciden con los ZIP originales. Los períodos, tolerancias y watchdog son parámetros configurados, no métricas medidas ni certificación de seguridad.

Corte de integración: 5/12/2026. [Expediente de cierre PMI](../11_PMI/08-cierre/README.md).
