#ifndef GRIPPER_H
#define GRIPPER_H

#include <stdint.h>

typedef void (*Gripper_SalidaFn)(const char *texto);

/* Inicializa PWM y ADC, abre el gripper y hace la tara. Devuelve 1 si todo inicio bien. */
uint8_t Gripper_Init(Gripper_SalidaFn salida);

/* Llamar seguido (cada pocos ms) con el reloj en ms: avanza el movimiento. */
void Gripper_Servicio(uint32_t ahoraMs);

/* Procesa una linea "GRIP_...". moverPermitido=0 rechaza ordenes que mueven el servo. */
void Gripper_Orden(const char *linea, uint8_t moverPermitido);

/* Paro de emergencia: el servo se queda donde esta (no suelta la pieza). */
void Gripper_Paro(void);

#endif /* GRIPPER_H */
