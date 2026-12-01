# RESUMEN IEEE — Electrónica de la base móvil

Documento base: [electronica-potencia-y-actuadores.md](electronica-potencia-y-actuadores.md).

## Redacción sugerida
La base móvil se alimenta de una batería LiFePO4 de 24 V y 20 Ah (480 Wh) con sistema de gestión integrado.
- **Potencia:** la tensión de la batería llega, a través de un paro de emergencia que la interrumpe por hardware, a dos
  controladores RoboClaw 2x45A. Cada uno acciona dos motorreductores DC CHP 42GP-775 (24 V, 49:1, 165 rpm) y decodifica
  sus encoders de cuadratura.
- **Control:** la tarjeta FRDM-A-S32K344 (denominada Tláloc) comanda a los controladores por UART en modo Packet Serial a
  115 200 baud. Además lee una IMU MPU-6050 por I²C y ofrece una interfaz CAN a 500 kbit/s hacia el manipulador.
- **Supervisión:** el cómputo supervisor es una Intel NUC conectada a la tarjeta por USB y al LiDAR 2D.

La puesta en marcha se hizo por etapas, con un solo controlador y después con dos. En ella se detectaron fallas de
cableado (encoders cruzados, tierras abiertas y conductores rotos) y pérdida de transacciones por ruido con los motores
energizados (~7 % en un enlace), que se mitigó con reintentos en el firmware.

## Tabla de especificaciones
| Elemento | Especificación | Estado |
|---|---|---|
| Batería | LiFePO4 24 V, 20 Ah, 480 Wh, BMS | Medida: 23.6–24.4 V |
| Motores | 4 × CHP 42GP-775, 24 V, i = 49, 165 rpm | Nominal (proveedor) |
| Drivers | 2 × RoboClaw 2x45A, fw 4.4.9, Packet Serial 115 200 | Validado en banco |
| MCU | NXP S32K344 (FRDM-A-S32K344) | Validado en banco |
| IMU | MPU-6050, I²C 400 kHz, 50 Hz | Sin validar en hardware |
| Encoders | Cuadratura; resolución por medir | Máx. medido: 5050 cuentas/s |

## Resultados verificables
- Telemetría válida (posición, velocidad y voltaje) a 23.6 V durante 55–600 s (2026-10-03).
- Tasa de pérdida de transacciones UART con motores girando: ~7 % (trasero) y ~0.1 % (delantero) tras reparar el
  cableado. Con 2 reintentos por ciclo, 25 s de operación continua de las 4 ruedas sin corte (2026-11-16).

## Limitaciones
- No hay diagrama eléctrico formal.
- La alimentación de la NUC y del brazo no está definida.
- La resolución de los encoders está sin medir.
- No hay ficha técnica de los motores.

## Figuras recomendadas
1. Diagrama de bloques eléctrico (Mermaid del documento base, redibujado).
2. Tabla de pines.

## Referencias (IEEE)
[1] NXP Semiconductors, *FRDM-A-S32K344 Board User Manual*, UM12406.
[2] Basicmicro Motion Control, *RoboClaw user manual* (título y revisión PENDIENTES DE CONFIRMACIÓN).

## Lo que falta
- Diagrama eléctrico con protecciones.
- Ficha del motor (par y corriente).
- Ticks por vuelta.
- Marca y modelo exactos de la batería y del LiDAR.
- Electrónica del brazo, del gripper y del sensor de presión (otros responsables).
