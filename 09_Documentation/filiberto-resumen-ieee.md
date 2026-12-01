# Filiberto — síntesis para el artículo IEEE

El manipulador de cuatro grados de libertad se integra mediante una arquitectura que separa la planificación de movimiento en MoveIt 2, sobre ROS 2 Jazzy en Intel NUC, de la ejecución y supervisión en una FRDM-A-S32K344 independiente del controlador móvil. Cuatro motores GIM8108-48-D se comunican por CAN; el enlace NUC–Tláloc utiliza USB/UART a 115200 baudios.

El modelo URDF fue visualizado en RViz y se incorporó a MoveIt 2. El puente Python expone FollowJointTrajectory, traduce referencias al protocolo SYNC4 y publica realimentación articular. El equipo reportó ejecución física, interrupción por paro y recuperación seguida de nueva ejecución el 21/11/2026. No se acredita seguimiento temporal exacto de todos los puntos, prevención de colisiones físicas ni seguridad funcional certificada.

Dos ensayos individuales de M2 documentados el 7/11 registraron referencias de −30° y −20° y lecturas finales de −30.06° y −20.15°, respectivamente. Los errores absolutos de lectura son 0.06° y 0.15°. No permiten caracterizar exactitud cartesiana o repetibilidad.

Se reporta efector intercambiable con dedos flexibles y sensor resistivo; la opción neumática/de vacío es propuesta futura. Faltan validación de agarre, carga y cambio de herramienta.

## Fuentes y detalle complementario
- [Modelo mecánico](../01_Mechanical/filiberto-modelo-mecanico.md)
- [Instrumentación](../02_Electronics/filiberto-instrumentacion.md)
- [Firmware y seguridad](../03_Embedded/filiberto-firmware-y-seguridad.md)
- [ROS 2 y MoveIt](../04_ROS2/filiberto-moveit-integracion.md)
- [Comunicaciones](../06_Communications/filiberto-uart-can.md)
- [Validación](../08_Experimental_Data/filiberto-validacion-preliminar.md)
- [Trazabilidad](filiberto-trazabilidad-versiones.md)
- [Evidencias pendientes](../10_Evidence/filiberto-evidencias-pendientes.md)

Borrador basado en memoria técnica del 7/11, historial de integración 10–21/11 y [README del equipo](../proyecto-reto/06-documentacion/datos-moma-articulo/README.md). No se repitieron pruebas. Mantener el artículo IEEE Journal en un único main.tex de máximo 15 páginas, con anexos por commit.
