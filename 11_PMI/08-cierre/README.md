# Cierre documental — FiLi

[Inicio de FiLi](../../README.md) · [Área de documentación](../README.md) · [Referencia relacionada](matriz-aceptacion.md)

> **Contexto de la revisión del 5/12/2026:** Expediente de cierre de gestión: concentra conciliación, inventario de configuración, criterios de aceptación, riesgos y lecciones aprendidas. No sustituye actas o firmas que no consten en el repositorio.


**Corte:** 5 de diciembre de 2026 · **Curso:** MR3005C.601 · **Naturaleza:** expediente de cierre técnico y administrativo; no es acta firmada de aceptación.

## Resumen ejecutivo

El proyecto evolucionó de una propuesta de alimentación CNC a un manipulador móvil de cuatro GDL y base mecanum coordinado con una celda de inspección y clasificación. La NUC ejecuta ROS 2 Jazzy, navegación, manipulación, visión y gestión de misión; dos NXP S32K344 controlan los actuadores. La revisión final publicada incorpora integración MQTT/Optix y teleoperación. El equipo reporta la demostración del ciclo; se conservan las fuentes y registros disponibles, diferenciando lo reportado de lo medido.

| Dimensión | Estado del expediente |
|---|---|
| Alcance | Cambios trazados; CNC directo fuera de alcance |
| Compras | 10 OC registradas: 5 recibidas, 5 canceladas |
| Fabricación | 7 OF registradas: 6 terminadas, 1 liberada |
| Software | Workspace NUC, firmware de ambas NXP y configuración de proyecto AMR publicados; exclusiones y verificación documentadas |
| Calidad | Ensayos históricos y demostración reportada; aceptación formal no documentada |
| Entrega IEEE | Fuentes organizadas; manuscrito final y entrega no acreditados aquí |

## Expediente

| Documento | Contenido |
|---|---|
| [Conciliación de registros](conciliacion-registros.md) | Importes, OC, OF y límites del registro |
| [Inventario de configuración](inventario-configuracion.md) | Hardware y software, vigencia y procedencia |
| [Matriz de aceptación](matriz-aceptacion.md) | Entregables, criterios y evidencia |
| [Riesgos residuales y lecciones](riesgos-y-lecciones.md) | Riesgos, controles y recomendaciones |
| [Arquitectura e interfaces](../../06_Communications/contrato-interfaces-moma.md) | Contrato técnico de integración |
| [Cambios de alcance](../../09_Documentation/cambios-alcance-pmi.md) | CC-001, CC-003, CC-004 y contexto histórico |

## Cierre de entrega

Se declara organizado el expediente documental, no aprobadas las pruebas sin soporte. La aceptación del socio formador/docente, las firmas de calidad y la entrega del IEEE se registrarán mediante evidencia auténtica. Mantener los respaldos privados íntegros y citar el commit utilizado en el artículo. No se asignan fechas reales de cierre ni responsables nuevos sin confirmación.

[Índice PMI](../README.md) · [Inicio](../../README.md)

## Revisión final del 6/12/2026

Consultar [estado de entrega y seguimiento de issues](estado-entrega-2026-12-06.md), que distingue fuentes publicadas, demostraciones reportadas y materiales pendientes. No sustituye el acta de aceptación formal.
