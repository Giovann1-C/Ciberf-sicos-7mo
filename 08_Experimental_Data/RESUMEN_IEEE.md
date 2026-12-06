# Resumen técnico para IEEE — Simulaciones, ensayos y datos originales

Borrador basado en documentación del repositorio; revisar por responsable antes de citar. No constituye una medición nueva.

Los ensayos de 3/10 y los CSV de banco de 6–7/11 tienen montajes y controladores distintos. El README 6/11 reporta t90=70 ms y régimen 0.800 rad/s para FL/FR; las unidades usan 4096 ticks/vuelta provisional. El 7/11 reporta sobrepasos RL 53 % y RR 72 % con ganancias iniciales; hay CSV antiwindup que requieren análisis por separado. No mezclar identificación del PI externo con PID interno del RoboClaw. El README 30/11 reporta calibración en piso y navegación física, pero no aporta en sí una serie repetida ni certifica replanificación.

**Pendiente:** conservar CSV originales y condiciones, calcular métricas con resolución real del encoder, generar gráficas, distinguir FEA V6 de prueba física y medir ciclo integrado.

## Fuentes
- [09_Documentation/datos-moma-articulo/README.md](../09_Documentation/datos-moma-articulo/README.md)
- [03_Embedded/AMR/control/firmware-frdm-s32k344/datos/2026-11-06-banco-un-roboclaw/README.md](../03_Embedded/AMR/control/firmware-frdm-s32k344/datos/2026-11-06-banco-un-roboclaw/README.md)
- [03_Embedded/AMR/control/firmware-frdm-s32k344/datos/2026-11-07-banco-dos-roboclaw/README.md](../03_Embedded/AMR/control/firmware-frdm-s32k344/datos/2026-11-07-banco-dos-roboclaw/README.md)
- [01_Mechanical/Fabricacion/simulacion/rueda-mecanum-simulacion-fea.md](../01_Mechanical/Fabricacion/simulacion/rueda-mecanum-simulacion-fea.md)
- [04_ROS2/AMR_historico/navegacion/seguimiento-fases.md](../04_ROS2/AMR_historico/navegacion/seguimiento-fases.md)
- [Índice de fuentes](INDICE_FUENTES.md)

## Corte documental del 5/12/2026

Se conservan datos originales de banco, registros de control de calidad y evidencia reportada del desarrollo. Separar ensayos de motores, simulación FEA/CAM, pruebas del brazo y demostración integrada. El README_AI del respaldo reporta un ciclo físico integrado; los ZIP no contienen la serie de logs necesaria para inferir tasa de éxito o tiempo de ciclo.

No presentar una configuración de control como frecuencia medida ni una simulación como ensayo físico.

Fuente adicional: [revisión de los respaldos](../09_Documentation/actualizacion-respaldos-2026-12-05.md).

## Evidencias incorporadas el 5/12/2026

- [Calibración de odometría](Ensayos_AMR/2026-11-28-calibracion-odometria/README.md): mediciones iniciales y comprobación posterior del giro sin medición física exacta final.
- [Filtro LiDAR](Ensayos_AMR/2026-11-28-filtro-lidar/README.md): 30 barridos por tópico; promedio de 45.8 puntos internos antes y 0 después, 527.4 externos en ambos. Prueba estática.
