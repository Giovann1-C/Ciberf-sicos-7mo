# 08 · Ensayos, mediciones y validación

[Inicio del repositorio](../README.md) · [Resumen IEEE](RESUMEN_IEEE.md) · [Índice de fuentes](INDICE_FUENTES.md)

## Propósito

La evidencia se organiza por fecha y tipo de prueba. Los CSV originales y resultados cualitativos no se mezclan con estimaciones CAD, simulación FEA ni parámetros de código.



## Configuración y datos relevantes

| Fecha / ensayo | Evidencia |
|---|---|
| 03/10 | Cinco CSV de banco NXP/RoboClaw; hasta 5050 cuentas/s reportadas a 23.6 V |
| 06–07/11 | Banco con uno/dos RoboClaw, escalones y PI |
| 07/11 | M2: errores absolutos 0.06° y 0.15° (dos lecturas) |
| 21/11 | Movimiento físico del brazo, interrupción y recuperación reportados |
| 28–30/11 | Calibración odométrica, mapeo y navegación reportados |
| 04/12 | Ciclo MoMA integrado y MQTT reportados; faltan registros completos |

## Contenido y subsecciones

| Recurso | Descripción |
|---|---|
| [Ensayos originales AMR](Ensayos_AMR) | CSV de laboratorio. |
| [Índice de ensayos](ensayos-amr-indice.md) | Banco histórico y rutas a datos. |
| [Validación del brazo](brazo-moma-validacion-preliminar.md) | Dos lecturas y pruebas cualitativas. |
| [Evidencia integrada](moma-evidencias-validacion.md) | Versiones y límites. |
| [Calidad](registro-controles-calidad.md) | Registros históricos. |
| [Matriz de aceptación](../11_PMI/08-cierre/matriz-aceptacion.md) | Criterios de evaluación y evidencia. |
| [RESUMEN_IEEE.md](RESUMEN_IEEE.md) | Síntesis técnica para el artículo. |
| [INDICE_FUENTES.md](INDICE_FUENTES.md) | Inventario y procedencia documental. |

## Criterios de lectura y validación

No inferir tasa de éxito, precisión cartesiana, carga ni latencia sin repeticiones y registros. Los videos se conservan por separado.

Corte de integración: 5/12/2026. [Expediente de cierre PMI](../11_PMI/08-cierre/README.md).

## Evidencias incorporadas el 5/12/2026

- [Calibración de odometría](Ensayos_AMR/2026-11-28-calibracion-odometria/README.md): mediciones iniciales y comprobación posterior del giro sin medición física exacta final.
- [Filtro LiDAR](Ensayos_AMR/2026-11-28-filtro-lidar/README.md): 30 barridos por tópico; promedio de 45.8 puntos internos antes y 0 después, 527.4 externos en ambos. Prueba estática.
