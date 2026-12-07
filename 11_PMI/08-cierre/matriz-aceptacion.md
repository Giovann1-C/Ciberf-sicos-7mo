# Matriz de aceptación y entregables

Estados: **Documentado** = fuente existente; **Reportado** = declaración del equipo sin conjunto de registros completo; **No acreditado** = no consta evidencia suficiente. No equivalen a aprobación formal.

| Entregable | Criterio verificable | Evidencia | Estado |
|---|---|---|---|
| Diseño mecánico | CAD y órdenes trazables | [CAD](../../01_Mechanical/CAD/README.md), [OF](../04-fabricacion/ordenes-fabricacion/registro-of.csv) | Documentado |
| Control ruedas | Respuesta a referencias, watchdog y telemetría | [Ensayos](../../08_Experimental_Data/ensayos-amr-indice.md), [respaldo](../../09_Documentation/actualizacion-respaldos-2026-12-05.md) | Ensayos históricos documentados; configuración nueva revisada |
| Manipulación | Trayectoria de cuatro articulaciones y agarre | [Validación](../../08_Experimental_Data/fili-validacion-preliminar.md), [registros](../../08_Experimental_Data/moma-evidencias-validacion.md) | Reportado; evidencia preliminar |
| Navegación | Mapa, localización y desplazamiento entre estaciones | [Mapas](../../04_ROS2/Mapas/README.md), [workspace](../../MOMA_FILI/) | Configuración documentada; operación reportada |
| Visión | Localización y entrega de objetivo | [Percepción](../../07_Perception/README.md) | Entrenamiento y métricas de validación documentados; exactitud global y test independiente no acreditados |
| MQTT | Orden, estado y confirmación de entrega | [Contrato](../../06_Communications/contrato-interfaces-moma.md) | Implementación publicada; logs de ejecución no acreditados |
| Ciclo integrado | Recoger, transportar, depositar y regresar | [README_AI público](../../README_AI.md); [video demostrativo](https://youtu.be/Q15CuhS-AMk); [videos de desarrollo](../../10_Evidence/Videos_Funcionamiento/README.md) | Reportado; sin serie de repeticiones |
| Celda industrial | Inspección y clasificación enlazadas al ciclo | [Alcance](../../05_Industrial_Control/README.md) | Reportado; programas externos no acreditados |
| Seguridad | Ensayos de paro, fallos y recuperación en condiciones definidas | [Firmware](../../firmware/README.md) | Lógica documentada; certificación no acreditada |
| Gestión y costos | Registro OC, OF y trazabilidad | [Conciliación](conciliacion-registros.md) | Documentado; firma final no acreditada |
| Artículo y entrega | main.tex IEEE, versión final y registro de entrega | [Documentación](../../09_Documentation/README.md) | Fuentes organizadas; entrega no acreditada |

## Registro de aceptación formal

No consta acta firmada en las fuentes revisadas. Cualquier cierre formal debe identificar el entregable, commit, fecha real, responsable que acepta y evidencia. No rellenar firmas o resultados por inferencia.
