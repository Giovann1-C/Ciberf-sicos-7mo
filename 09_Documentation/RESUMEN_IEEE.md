# RESUMEN IEEE — Visión general de la base móvil del MoMA

Documentos base:
- [matriz-decisiones-diseno.md](matriz-decisiones-diseno.md)
- [estado-y-contradicciones.md](estado-y-contradicciones.md)

## Aportaciones de ingeniería de la base móvil (para Introducción y Conclusiones)
1. Base holonómica de 684 × 465 mm con ruedas mecanum de diseño y fabricación propios, dimensionadas por cálculo y FEA.
2. Control embebido portable (núcleo en C + HAL de placa y de PC) con PI por rueda identificado y sintonizado
   experimentalmente, incluida una regla anti-windup que reduce el sobrepaso de 72 % a 21 %.
3. Protocolo binario con CRC y *watchdog* entre el cómputo supervisor ROS 2 y el control embebido, con encapsulado CAN
   para el manipulador.
4. Pila de navegación Nav2 holonómica (AMCL omni + MPPI) verificada en simulación de lazo cerrado en el hardware
   supervisor real.

## Decisiones clave para la sección de metodología
- Fabricación propia de ruedas (CC-003).
- Drivers RoboClaw con PI propio en el MCU (CC-002).
- NUC en lugar de Jetson (CC-004).
- Salida del CNC del alcance (CC-001).

La justificación y los archivos de soporte de cada una están en la matriz.

## Estado honesto para el artículo
- **Validado experimentalmente:** solo el control de velocidad en banco, sin carga.
- **En simulación:** la navegación y la resistencia mecánica.
- **Pendientes que conviene reportar como trabajo futuro:** masa real, odometría calibrada, navegación con el robot real e integración MQTT con la celda.

## Información que debe proporcionar el resto del equipo
Manipulador de 4 GDL y MoveIt 2, efectores y gripper con sensor resistivo, cámara y visión, PLC Allen-Bradley,
FactoryTalk Optix, UR3 con perfilómetro Cognex, Kinova sobre riel y el broker Mosquitto con sus tópicos.
