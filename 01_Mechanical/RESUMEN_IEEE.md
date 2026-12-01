# RESUMEN IEEE — Plataforma móvil mecanum (mecánica)

Documento base: [plataforma-movil-mecanum.md](plataforma-movil-mecanum.md).

## Redacción sugerida
La plataforma móvil del MoMA es una base holonómica de cuatro ruedas mecanum en configuración en X [1].
- **Dimensiones:** 684 × 465 mm en planta y 191 mm de altura a la cubierta superior.
- **Chasis:** bastidor de tubular de acero calibre 18 soldado, con dos niveles unidos por seis columnas.
- **Ruedas:** de diseño propio, de 169 mm de diámetro. Cada una tiene doce rodillos de PETG con una funda termoencogible
  texturizada para la tracción. Cada rodillo gira sobre un tubo de aluminio. Todo va montado entre dos cubiertas de PETG impresas por FDM.
- **Tracción:** cada rueda la mueve un motorreductor DC planetario de 24 V (relación 49:1, 165 rpm).

El dimensionamiento siguió un procedimiento iterativo:
1. Memoria de cargas con factores dinámico ($K_d = 2.0$) y de reparto ($K_r = 1.33$) para una masa de diseño de 35 kg.
2. Revisión analítica por elemento, incluido el contacto de Hertz rodillo–piso [3].
3. Análisis por elementos finitos de la rueda (estático, torsional y combinado, ~3.2×10⁵ nodos).

La FEA identificó dos zonas críticas, la raíz de la oreja de la cubierta (FS ≈ 1.2 entre capas en operación) y los
bujes poliméricos de los rodillos, y motivó cambios de geometría y de componentes.

## Ecuaciones fundamentales
$$F_{rod} = \frac{m g}{4} K_d K_r \qquad T_{pat} = \mu \frac{m g}{4} r \qquad v_{max} = \frac{2 \pi n}{60} r$$

## Tabla de especificaciones
| Parámetro | Valor | Estado |
|---|---|---|
| Largo × ancho (con ruedas) | 684 × 465 mm | CAD |
| Distancia entre ejes / vía | 515.2 / 398.6 mm | CAD |
| Altura a la cubierta superior | 191 mm | CAD |
| Diámetro de rueda | 169 mm | CAD |
| Masa de diseño | 35 kg | DISEÑO PRELIMINAR |
| Masa CAD (incompleta) | 22.3 kg | CAD, no representativa |
| Masa estimada sin pieza | 29.2 kg | CÁLCULO |
| Carga de diseño por rodillo | 482 N | CÁLCULO |
| FS del hub (FEA) | 3.9 | SIMULACIÓN |
| FS contra vuelco (5 kg, brazo a 0.75 m) | 1.7 | CÁLCULO |
| Velocidad teórica sin carga | 1.46 m/s | CÁLCULO |

## Aportaciones de ingeniería
1. Rueda mecanum fabricable con impresión 3D. Su diseño se validó por FEA, se pasó a rodamientos y en la v7 redujo 33 % el material impreso.
2. Fixture de referencia en MDF para recuperar la precisión de un chasis soldado a mano.
3. Trazabilidad de fabricación con órdenes de fabricación y hojas viajeras.

## Resultados verificables e interpretación
- Solo hay resultados de **cálculo y simulación**.
- La FEA indica que la rueda soporta la carga de diseño en el hub y en los ejes. El material impreso es el límite: sin
  rodamientos ni redondeo, la unión entre capas trabaja con FS ≈ 1.2.
- **No existen mediciones experimentales de capacidad, masa ni velocidad.**

## Limitaciones
- La FEA y el cálculo de capacidad suponían rodillos de TPU y ejes de acero. La configuración final (PETG + termofit, tubo de aluminio) **no se ha recalculado**.
- La FEA es de la V6, no de la v7.
- Los factores $K_d$ y $K_r$ son supuestos.
- La masa es estimada.
- El firmware y ROS 2 aún usan la geometría provisional.

## Figuras recomendadas
1. Isométrica del MoMA: [`moma_isometrica.png`](../proyecto-reto/06-documentacion/datos-moma-articulo/imagenes-cad/moma_isometrica.png).
2. Vistas lateral y en planta con cotas (generar desde CAD).
3. Corte de la rueda v7: [`rueda-mecanum-v7-corte.png`](../proyecto-reto/06-documentacion/datos-moma-articulo/imagenes-cad/rueda-mecanum-v7-corte.png).
4. FEA comparativa, estudio 3: [`comparacion_estudio_3.png`](../proyecto-reto/06-documentacion/datos-moma-articulo/imagenes-cad/comparacion_estudio_3.png).

## Referencias (IEEE)
[1] B. E. Ilon, "Wheels for a course stable selfpropelling vehicle movable in any desired direction on the ground or some other base," U.S. Patent 3 876 255, Apr. 8, 1975.
[2] K. M. Lynch and F. C. Park, *Modern Robotics: Mechanics, Planning, and Control*. Cambridge, U.K.: Cambridge Univ. Press, 2017.
[3] K. L. Johnson, *Contact Mechanics*. Cambridge, U.K.: Cambridge Univ. Press, 1985.

## Lo que falta medir o proporcionar
- Masa real total y por subsistema.
- Espesor y material de las bases y las cubiertas.
- Prueba de carga.
- Inspección del chasis (escuadra y diagonales).
- FEA de la v7.
- Fotos de fabricación.
- Plano general.
- Motivo documentado del cambio de aluminio a acero.
