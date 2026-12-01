# RESUMEN IEEE — Comunicación entre el cómputo supervisor y el control embebido

Documento base: [protocolo-serie-nuc-tlaloc.md](protocolo-serie-nuc-tlaloc.md).

## Redacción sugerida
La comunicación entre la NUC y el microcontrolador usa un protocolo binario propio sobre UART a 115 200 baud. Cada
trama lleva:
- Dos bytes de sincronía.
- Longitud y tipo.
- La carga útil en *little-endian*.
- Un CRC-16/CCITT-FALSE.

Se definieron cinco tipos de mensaje: comando de velocidad del cuerpo, estado (velocidades y cuentas de las cuatro
ruedas, banderas y voltaje), tramas CAN encapsuladas en ambos sentidos para el manipulador, y datos inerciales. Cualquier
mensaje se valida antes de usarse. Un temporizador de vigilancia de 250 ms en el microcontrolador detiene la base si
deja de recibir comandos válidos. El microcontrolador se comunica a su vez con dos controladores de motor por Packet
Serial en un ciclo de 54 bytes, compatible con el periodo de control de 10 ms solo a 115 200 baud o más.

## Tabla de mensajes
| Tipo | Dirección | Bytes | Frecuencia |
|---|---|---|---|
| CMD | NUC→MCU | 14 | Según Nav2 (20 Hz) |
| STATE | MCU→NUC | 40 | 50 Hz |
| CAN_TX / CAN_RX | ↔ | 13 | Por evento |
| IMU | MCU→NUC | 32 | 50 Hz |

## Resultados
- Simulación: 49.99 tramas STATE/s sin pérdida (2026-11-04).
- Placa: enlace a 115 200 verificado en modo marcha (2026-11-12).
- **No hay medición de latencia de extremo a extremo.**

## Limitaciones
- MQTT no está implementado en este subsistema.
- CAN validado solo en simulación.
- La trama IMU conserva un formato pensado para el BNO055.

## Lo que falta
- Latencia CMD→rueda.
- Tasa de errores CRC con motores girando.
- Integración MQTT con la celda (PLC / Optix), a cargo de otro responsable.
- Prueba CAN con el brazo.
