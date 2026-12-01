# RESUMEN IEEE — Resultados experimentales de la base móvil

Índice completo: [ensayos-control-ruedas.md](ensayos-control-ruedas.md).

## Redacción sugerida
La validación experimental se hizo en banco, por etapas y con los motores sin rueda ni carga, alimentados a 24 V.

**Identificación.** Para cada motor se aplicaron escalones de *duty* de 1500, 2500 y 3500 (sobre 32 767) y se ajustó un
modelo de primer orden con retardo y zona muerta. Las cuatro plantas presentaron ganancias prácticamente iguales
(4.26–4.30×10⁻⁴ rad/s por unidad de duty) y zonas muertas de 275 a 340 unidades.

**Lazo cerrado.** Con las ganancias obtenidas por IMC/λ, el lazo alcanzó la referencia de 0.8 rad/s sin error en
régimen en todas las ruedas, con tiempos de subida al 90 % de 70 a 140 ms. Las ruedas traseras mostraron un retardo de
arranque mayor que provocó sobrepasos del 53 % y 72 %. La regla anti-windup condicionada al movimiento los redujo al
17 % y 21 %, a costa de 20 ms adicionales en t₉₀.

## Tabla resumen
| Rueda | Sobrepaso (base → anti-windup) | t₉₀ | e_ss |
|---|---|---|---|
| FL | 31 % → n/d | 70 ms | ≈0 |
| FR | 29 % → n/d | 70 ms | ≈0 |
| RL | 53 % → 17 % | 120 → 140 ms | ≈0 |
| RR | 72 % → 21 % | 120 → 140 ms | ≈0 |

## Limitaciones (decirlas explícitamente en el artículo)
- Sin ruedas, sin carga y sin el robot apoyado.
- Velocidades relativas: la resolución del encoder está sin medir.
- No hay datos crudos de la prueba con las 4 ruedas en el chasis.
- Los resultados de navegación son de simulación.

## Figuras recomendadas
1. Respuesta al escalón de RR con y sin anti-windup.
2. Regresión de ω_ss contra el duty (zona muerta).

## Lo que falta medir
Ver la §3 del índice. Lo prioritario: ticks por vuelta, masa y odometría con el robot real.
