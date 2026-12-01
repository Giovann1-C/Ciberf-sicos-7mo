# Filiberto — instrumentación

| Elemento | Reportado | Pendiente |
|---|---|---|
| Controlador de brazo | FRDM-A-S32K344 Tláloc independiente de ruedas | Proyecto S32DS real |
| Actuadores | 4 GIM8108-48-D; IDs CAN lógicos 0x01…0x04 | Fichas, corriente y límites |
| Realimentación | Posición/velocidad de motores vía CAN | Resolución y escalas exactas |
| Enlace NUC | USB virtual COM / UART6 a 115200 baud | Identificador estable |
| Bus de actuadores | FlexCAN0, 1 Mbps en configuración del 7/11 | Confirmar versión final |
| Efector | MG996 y MF01 reportados 30/11 | Alimentación, PWM, ADC y calibración |
| Paro | Entrada física PTA17 reportada | Circuito y evaluación de riesgos |

No deducir torque continuo, consumo, capacidad de carga ni voltajes a partir de catálogos no verificados. La entrada GPIO no equivale a un paro certificado. Las dos tarjetas utilizan interfaces independientes.

Recopilar esquema de potencia y señales, terminaciones CAN, fuentes del brazo y NUC, protecciones, tierra, conectores, pinout, fotos y datos de calibración. No publicar credenciales ni identificadores privados.

**Procedencia:** memoria técnica del 7/11/2026 y sesiones de integración del 10–21/11, contrastadas con el [README técnico del equipo](../proyecto-reto/06-documentacion/datos-moma-articulo/README.md). No se repitieron ensayos ni se inspeccionó el código instalado. Los archivos y logs originales prevalecen sobre esta síntesis.
