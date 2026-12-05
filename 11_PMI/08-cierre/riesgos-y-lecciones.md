# Riesgos residuales y lecciones aprendidas

Registro cualitativo de cierre documental (no evaluación de probabilidad ni certificación). Los controles descritos proceden del código y los documentos; las recomendaciones son acciones propuestas.

| Riesgo | Control observado / evidencia | Tratamiento residual propuesto |
|---|---|---|
| Cambios de alcance y compras | CC-001/003/004, registro OC | Mantener línea base y cambios separados |
| Diferencia de versión entre NUC y NXP | Respaldos y configuración serial | Incorporar fuentes juntos y registrar commit y binarios |
| Pérdida de enlace de ruedas | Watchdog 250 ms y estado serial | Verificar con pruebas controladas sin carga |
| Pérdida de pieza | Sensor de fuerza, histéresis y detección | Registrar pruebas de carga y repetibilidad |
| Órdenes simultáneas | Control de rutina y teleoperación | Verificar arbitraje de cmd_vel y parada |
| Datos privados o licencia | Repositorio público; RTD y credenciales excluidos | Revisar publicación y permisos antes de incorporar archivos |
| Afirmaciones sin evidencia | Matriz de aceptación y ensayos históricos | Vincular logs, videos y registros de aceptación |

## Lecciones

- Separar planificación de implementación y de resultados medidos.
- Mantener interfaces versionadas, en especial parámetros de UART y geometría compartida.
- Conservar fuentes originales y respaldos privados; evitar duplicar dependencias generadas.
- Gestionar costos registrados sin equipararlos al costo completo del robot.
- Documentar criterios de aceptación antes de cerrar actividades.

[Registro de cambios](../../09_Documentation/cambios-alcance-pmi.md) · [Matriz de aceptación](matriz-aceptacion.md)
