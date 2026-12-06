# brazo de MoMA — trazabilidad y recuperación de archivos

| Fuente | Fecha | Estado |
|---|---|---|
| Memoria_Tecnica_Cobot_AMR_ROS2_2026-11-07.docx | 7/11 | Inspeccionada, histórica |
| Sesiones de integración | 10–21/11 | Modelo, puente y pruebas reportados; logs pendientes |
| moma_moveit_bridge.py en filiVS | 21/11 | Base funcional descrita; bytes exactos no recuperados |
| LEEME_Tlaloc_V2.txt | 21/11 | Inspeccionado; prototipo sin validación física |
| moma_trayectorias_V3.launch.py | 21/11 | Inspeccionado; lanzamiento experimental |
| Datos técnicos MoMA, README | 30/11 | Reporta V3.1-NC y dos FRDM independientes |

## Archivos por exportar
Proyecto S32DS real del brazo, main.c y configuración generada, SDK/RTD; ~/moma_final_ws/filiVS/moma_moveit_bridge.py y lanzador funcional; paquetes fuente, URDF/SRDF, mallas y YAML de MoveIt; CAD autorizado; registros UART/CAN, ROS, encoders y evidencia física. No sustituir originales por reconstrucciones, no subir build/install/log como código fuente. Registrar versión, hash SHA-256 y fecha; revisar licencias, credenciales y permisos antes de publicar. No confundir V3 experimental con V3.1-NC.

## Enlaces
- [Mecánica](../01_Mechanical/brazo-moma-modelo-mecanico.md)
- [Instrumentación](../02_Electronics/brazo-moma-instrumentacion.md)
- [Firmware y seguridad](../03_Embedded/brazo-moma-firmware-y-seguridad.md)
- [ROS 2 y MoveIt](../04_ROS2/brazo-moma-moveit-integracion.md)
- [Comunicaciones](../06_Communications/brazo-moma-uart-can.md)
- [Validación](../08_Experimental_Data/brazo-moma-validacion-preliminar.md)
- [Evidencias](../10_Evidence/brazo-moma-evidencias-pendientes.md)
- [Síntesis IEEE](brazo-moma-resumen-ieee.md)

**Procedencia:** memoria técnica del 7/11/2026 y sesiones de integración del 10–21/11, contrastadas con el [README técnico del equipo](../09_Documentation/datos-moma-articulo/README.md). No se repitieron ensayos ni se inspeccionó el código instalado. Los archivos y logs originales prevalecen sobre esta síntesis.
