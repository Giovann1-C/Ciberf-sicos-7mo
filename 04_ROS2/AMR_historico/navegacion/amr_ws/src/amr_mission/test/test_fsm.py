from amr_mission.fsm import Mision, S


def ciclo(m):
    acciones = [m.evento(e) for e in
                ["iniciar", "llegada", "acoplado", "pieza_lista", "llegada", "llegada"]]
    return acciones


def test_ciclo_completo():
    m = Mision()
    assert ciclo(m) == ["nav:estacion", "dock:start", "esperar:pieza",
                        "nav:destino", "nav:inicio", "fin"]
    assert m.estado is S.IDLE


def test_evento_fuera_de_contexto_se_ignora():
    m = Mision()
    assert m.evento("acoplado") == "" and m.estado is S.IDLE


def test_un_reintento_de_navegacion():
    m = Mision()
    m.evento("iniciar")
    assert m.evento("fallo_nav") == "nav:estacion" and m.estado is S.A_ESTACION
    assert m.evento("fallo_nav") == "detener" and m.estado is S.ERROR


def test_fallo_de_dock_va_a_error():
    m = Mision()
    for e in ["iniciar", "llegada"]:
        m.evento(e)
    assert m.evento("fallo_dock") == "detener" and m.estado is S.ERROR


def test_paro_en_cualquier_estado_y_reinicio():
    m = Mision()
    m.evento("iniciar")
    assert m.evento("paro") == "detener" and m.estado is S.ERROR
    assert m.evento("iniciar") == ""            # bloqueado hasta reiniciar
    m.evento("reiniciar")
    assert m.estado is S.IDLE
    assert m.evento("iniciar") == "nav:estacion"


def test_reintentos_se_reinician_al_avanzar():
    m = Mision()
    m.evento("iniciar"); m.evento("fallo_nav"); m.evento("llegada")
    m.evento("acoplado"); m.evento("pieza_lista")
    assert m.evento("fallo_nav") == "nav:destino"
