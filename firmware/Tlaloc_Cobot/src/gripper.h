/*
 * gripper.h - Gripper del cobot MoMa: dedos de TPU + servo MG996R + sensor de fuerza MF01.
 *
 * Hardware: servo en PTB13 (eMIOS0 canal 1, PWM 50 Hz), sensor en PTD1 (ADC0 P0).
 *
 * Ordenes por la UART de la NXP (una por linea):
 *   GRIP_ABRIR        abrir
 *   GRIP_CERRAR       cerrar lento hasta sentir la pieza (o hasta el tope)
 *   GRIP_ANG=0..81    ir a un angulo (para calibrar)
 *   GRIP_FUERZA       lectura del sensor (cruda y sobre la tara)
 *   GRIP_TARA         poner el sensor en cero (con el gripper abierto, sin tocar nada)
 *   GRIP_UMBRAL=n     umbral de agarre U (cuentas de ADC sobre la tara); pone H = U/4
 *   GRIP_HIST=n       histeresis H (< U): si la fuerza baja de U-H, re-aprieta hasta U
 *   GRIP_ESTADO       estado, posicion, fuerza y umbral
 *
 * Respuestas: "GRIP_OK ...", "GRIP_ESTADO ...", "GRIP_FUERZA ...", "GRIP_TARA ...",
 *             "GRIP_ERR ..." (orden rechazada o falla del sensor).
 * Eventos:    "GRIP LISTO ...", "GRIP ABIERTO", "GRIP AGARRADO ...", "GRIP SIN_PIEZA",
 *             "GRIP REAPRETANDO ...", "GRIP REAPRIETE_AL_LIMITE ...",
 *             "GRIP EN_POSICION ...", "GRIP PIEZA_PERDIDA ...", "GRIP DETENIDO ...".
 * Ninguna linea del gripper empieza con "ERR ": no se confunde con fallas del brazo.
 */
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
