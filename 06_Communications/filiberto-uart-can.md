# Interfaces NUC–Tláloc–GIM8108

NUC–brazo: USB virtual COM / UART6 a 115200 baud, /dev/ttyACM0 observado, sujeto a cambio. NUC–ruedas: 230400 baud según README 30/11, no intercambiar. CAN brazo: 1 Mbps en configuración funcional histórica. ROS usa radianes; referencias físicas en grados. Convertir q_deg = q_rad * 180/pi y aplicar signos/offsets calibrados.

| Comando/campo | Función documentada |
|---|---|
| PING → PONG | Comprobación del enlace |
| STATUS | Lectura STAT M1…M4 y SYNC |
| ACK | Confirmación de disponibilidad |
| M1=… a M4=… | Referencias individuales históricas |
| SYNC4 | Referencias coordinadas |
| VEL | Configuración de velocidad reportada |
| STOP | Interrupción/enclavamiento |
| RECOVER | Restablecimiento según estado |
| POS100, OBJ100 | Posición/objetivo en centésimas de grado |
| RPM100 | Centésimas de RPM según descripción del puente |
| REF, ERR, FCAN, BLOQ | Indicadores de referencia/error/bloqueo; confirmar semántica |

No reconstruir sintaxis SYNC4, bytes CAN ni terminadores por inferencia. IDs lógicos 0x01…0x04; confirmar identificadores de trama en código. Una sola entidad abre el serial. TRJ_* pertenece a prototipos temporizados no validados.

Registrar marcas temporales monotónicas, comando/respuesta, firmware/hash, estados, referencia y medida, incluidos fallos. Los servicios ROS no equivalen por sí solos a E-stop certificado.

**Procedencia:** memoria técnica del 7/11/2026 y sesiones de integración del 10–21/11, contrastadas con el [README técnico del equipo](../proyecto-reto/06-documentacion/datos-moma-articulo/README.md). No se repitieron ensayos ni se inspeccionó el código instalado. Los archivos y logs originales prevalecen sobre esta síntesis.
