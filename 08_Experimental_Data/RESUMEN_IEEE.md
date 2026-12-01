# Resumen técnico para IEEE — Simulaciones, ensayos y datos originales

Borrador basado en documentación del repositorio; revisar por responsable antes de citar. No constituye una medición nueva.

Los ensayos de 3/10 y los CSV de banco de 6–7/11 tienen montajes y controladores distintos. El README 6/11 reporta t90=70 ms y régimen 0.800 rad/s para FL/FR; las unidades usan 4096 ticks/vuelta provisional. El 7/11 reporta sobrepasos RL 53 % y RR 72 % con ganancias iniciales; hay CSV antiwindup que requieren análisis por separado. No mezclar identificación del PI externo con PID interno del RoboClaw. El README 30/11 reporta calibración en piso y navegación física, pero no aporta en sí una serie repetida ni certifica replanificación.

**Pendiente:** conservar CSV originales y condiciones, calcular métricas con resolución real del encoder, generar gráficas, distinguir FEA V6 de prueba física y medir ciclo integrado.

## Fuentes
- [proyecto-reto/06-documentacion/datos-moma-articulo/README.md](../proyecto-reto/06-documentacion/datos-moma-articulo/README.md)
- [proyecto-reto/08-software/control/firmware-frdm-s32k344/datos/2026-11-06-banco-un-roboclaw/README.md](../proyecto-reto/08-software/control/firmware-frdm-s32k344/datos/2026-11-06-banco-un-roboclaw/README.md)
- [proyecto-reto/08-software/control/firmware-frdm-s32k344/datos/2026-11-07-banco-dos-roboclaw/README.md](../proyecto-reto/08-software/control/firmware-frdm-s32k344/datos/2026-11-07-banco-dos-roboclaw/README.md)
- [proyecto-reto/04-fabricacion/simulacion/rueda-mecanum-simulacion-fea.md](../proyecto-reto/04-fabricacion/simulacion/rueda-mecanum-simulacion-fea.md)
- [proyecto-reto/08-software/navegacion/seguimiento-fases.md](../proyecto-reto/08-software/navegacion/seguimiento-fases.md)
- [Índice de fuentes](INDICE_FUENTES.md)
