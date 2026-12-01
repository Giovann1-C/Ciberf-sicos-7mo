# RESUMEN IEEE — Control embebido de las ruedas (Tláloc, NXP S32K344)

Documento base: [firmware-tlaloc-control-ruedas.md](firmware-tlaloc-control-ruedas.md).

## Metodología (redacción sugerida)
El control de bajo nivel se implementó en un microcontrolador automotriz NXP S32K344. El firmware está organizado en
un núcleo portable en C y dos capas de abstracción de hardware: una para la placa, con los controladores RTD de NXP, y
otra para PC, que simula los controladores de motor. Así, la misma lógica se verificó con pruebas unitarias y en
simulación antes de llevarla al hardware.

El controlador recibe la velocidad deseada del cuerpo, calcula la cinemática inversa de la base mecanum [1] y cierra
un lazo PI de velocidad por rueda a 100 Hz.

Para la sintonía se identificó cada motor con escalones de *duty* y se ajustó un modelo de primer orden con retardo y
zona muerta. Las ganancias se calcularon con reglas IMC/λ [2], agregando un término de prealimentación y una
compensación de zona muerta. Las pruebas en banco mostraron que el retardo de arranque de los motores traseros (~80 ms)
provocaba acumulación integral y sobrepasos de hasta 72 %. Se añadió una regla anti-windup que suspende la integración
mientras la rueda no se mueve, y con ella el sobrepaso bajó a 17–21 %.

## Ecuaciones fundamentales
$$\boldsymbol\omega = \frac{1}{r}\begin{bmatrix}1&-1&-k\\1&1&k\\1&1&-k\\1&-1&k\end{bmatrix}\begin{bmatrix}v_x\\v_y\\\omega_z\end{bmatrix},\quad k=l_x+l_y$$

$$G(s)=\frac{K e^{-\theta s}}{\tau s+1},\qquad u = k_{ff}r_\omega + k_p e + d_b\,\mathrm{sgn}(r_\omega) + k_i\!\int e\,dt$$

$$k_{ff}=\frac{1}{K},\quad k_p=\frac{\tau}{K\lambda},\quad k_i=\frac{k_p}{\tau},\quad \lambda=\max(\tau,\,0.08\ \text{s})$$

## Tabla de resultados (banco, motores sin rueda ni carga, 24 V)
| Rueda | K [rad/s/duty] | d₀ | Sobrepaso sin / con anti-windup por retardo | t₉₀ | Régimen (ref. 0.8) |
|---|---|---|---|---|---|
| FL | 4.297e-4 | 297 | 31 % / — | 70 ms | 0.800 |
| FR | 4.298e-4 | 312 | 29 % / — | 70 ms | 0.800 |
| RL | 4.26e-4 | ~275 | 53 % / 17 % | 120 / 140 ms | 0.800 |
| RR | 4.29e-4 | ~340 | 72 % / 21 % | 120 / 140 ms | 0.800 |

Los valores de sobrepaso y t₉₀ de la tabla los calculé de los CSV el 2026-11-30, con el script
[`analisis_pid_banco.py`](../08_Experimental_Data/analisis_pid_banco.py). Las rad/s usan 4096 ticks/vuelta **provisional**.

## Interpretación
- Las cuatro plantas son casi idénticas en ganancia: menos de 1 % de diferencia en K.
- Lo que difiere es el retardo de arranque y la zona muerta, que dependen de la fricción y del cableado de cada motor.
- El anti-windup condicionado al movimiento cambia sobrepaso por tiempo de subida (t₉₀ de 120 a 140 ms).

## Limitaciones
- Sin carga, sin ruedas apoyadas y con escala de velocidad provisional.
- La IMU y la puerta CAN no están validadas en hardware.

## Figuras recomendadas
1. Respuesta al escalón de RR con y sin anti-windup (de `pid_w3_ref0.8*.csv`).
2. Arquitectura del firmware (núcleo + HAL).

## Referencias (IEEE)
[1] K. M. Lynch and F. C. Park, *Modern Robotics: Mechanics, Planning, and Control*. Cambridge, U.K.: Cambridge Univ. Press, 2017.
[2] S. Skogestad, "Simple analytic rules for model reduction and PID controller tuning," *J. Process Control*, vol. 13, no. 4, pp. 291–309, 2003.

## Lo que falta
- Ticks por vuelta.
- Reidentificación con el robot apoyado y con carga.
- Frecuencia real del lazo con 4 ruedas.
- Validación de la IMU.
- Subir al repositorio el proyecto S32DS validado o confirmar que las fuentes del repo lo reproducen.
