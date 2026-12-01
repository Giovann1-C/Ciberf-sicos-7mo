# RESUMEN IEEE — ROS 2 de la base móvil

Documento base: [ros2-navegacion-amr.md](ros2-navegacion-amr.md).

## Metodología (redacción sugerida)
El cómputo supervisor es una Intel NUC (i3-7100U, 8 GB) con Ubuntu 24.04 y ROS 2 Jazzy [4].

Un nodo puente traduce los comandos de velocidad del cuerpo a tramas binarias con verificación CRC-16 hacia el
microcontrolador y reconstruye la odometría a partir de las velocidades de las ruedas que este reporta a 50 Hz.

La navegación usa la pila Nav2 [1]:
- Localización AMCL con modelo de movimiento omnidireccional [3].
- Controlador MPPI [2] configurado para cinemática holonómica, a 20 Hz con 1000 trayectorias muestreadas de 56 pasos.

Antes de disponer del robot, el lazo completo (Nav2 → puente → MCU simulado → odometría → LiDAR simulado → AMCL) se
verificó en simulación. Este enfoque permitió:
- Ajustar parámetros críticos, como la consideración de la huella en el crítico de costo y el tiempo de espera del navegador.
- Reducir a la mitad el uso de CPU del puente (40 % → 19 % de un núcleo) sin pérdida de tramas.

## Resultados (simulación, no experimentales)
| Métrica | Laptop | NUC |
|---|---|---|
| Éxito hacia la meta (5, 3) con 2 obstáculos | 5/5 | 3/3 |
| Tiempo a la meta | ≈40 s | 41–43 s |
| Frecuencia del MPPI | 20 Hz | 14–16 Hz en algunos ciclos |
| CPU total | — | ≈56 % |

## Interpretación y limitaciones
- La NUC alcanza a ejecutar la pila en simulación con un margen de CPU de ≈44 %, pero el MPPI no sostiene 20 Hz. Con el
  LiDAR real, SLAM y la cámara habrá que medir de nuevo, y posiblemente bajar `batch_size` o la frecuencia.
- **No hay navegación con el robot real.**
- La geometría cinemática (r, k) en ROS sigue siendo provisional.

## Figuras recomendadas
1. Grafo de nodos y tópicos (Mermaid del documento base).
2. Captura de rviz con la trayectoria MPPI en el mapa de prueba (por generar; ver [10_Evidence](../10_Evidence/)).

## Referencias (IEEE)
[1] S. Macenski, F. Martín, R. White, and J. Ginés Clavero, "The Marathon 2: A navigation system," in *Proc. IEEE/RSJ IROS*, 2020, pp. 2718–2725.
[2] G. Williams *et al.*, "Information theoretic MPC for model-based reinforcement learning," in *Proc. IEEE ICRA*, 2017, pp. 1714–1721.
[3] S. Thrun, W. Burgard, and D. Fox, *Probabilistic Robotics*. Cambridge, MA, USA: MIT Press, 2005.
[4] S. Macenski, T. Foote, B. Gerkey, C. Lalancette, and W. Woodall, "Robot Operating System 2: Design, architecture, and uses in the wild," *Science Robotics*, vol. 7, no. 66, 2022.

## Lo que falta
- Prueba del puente con la FRDM real.
- Calibración de la odometría.
- Driver del LiDAR y SLAM.
- Mapa de la celda real.
- Detección del AprilTag.
- MoveIt 2 y MQTT (otros responsables).
