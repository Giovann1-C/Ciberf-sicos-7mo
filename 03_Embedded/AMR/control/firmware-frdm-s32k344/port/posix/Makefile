# Compila el firmware del AMR para PC (simulador) y las pruebas del nucleo.
#   make          -> amr_fw_sim y test_core
#   make test     -> corre las pruebas
CC      ?= gcc
CFLAGS  ?= -std=c11 -O2 -Wall -Wextra -Werror -Wshadow -Wconversion -Wno-sign-conversion
CORE     = ../../core
INC      = -I$(CORE) -DAMR_RC_ACTIVE_MASK=0x3u   # el simulador emula los dos RoboClaw
CORE_SRC = $(CORE)/amr_proto.c $(CORE)/imu.c $(CORE)/roboclaw.c $(CORE)/wheels.c $(CORE)/amr_app.c $(CORE)/bringup.c

all: amr_fw_sim test_core

amr_fw_sim: $(CORE_SRC) hal_posix.c main_posix.c
	$(CC) $(CFLAGS) $(INC) -o $@ $^ -lm

test_core: $(CORE_SRC) ../../tests/test_core.c
	$(CC) $(CFLAGS) -Wno-float-conversion $(INC) -o $@ $^ -lm

test: test_core
	./test_core

clean:
	rm -f amr_fw_sim test_core

.PHONY: all test clean
