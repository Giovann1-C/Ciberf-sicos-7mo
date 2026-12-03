import struct

from amr_bridge import protocol as P


def test_crc_valor_conocido():
    # CRC-16/CCITT-FALSE de "123456789" = 0x29B1
    assert P.crc16(b"123456789") == 0x29B1


def test_cmd_ida_y_vuelta():
    f = P.encode_cmd(P.Cmd(7, 0.3, -0.2, 0.5))
    out = P.FrameParser().feed(f)
    assert len(out) == 1 and out[0].seq == 7
    assert abs(out[0].vx - 0.3) < 1e-6 and abs(out[0].vy + 0.2) < 1e-6


def test_state_ida_y_vuelta():
    s = P.State(123456, (1.0, -2.0, 3.0, 4.0), (10, -20, 30, 40), P.FLAG_WATCHDOG, 24100)
    out = P.FrameParser().feed(P.encode_state(s))
    assert len(out) == 1
    assert out[0].ticks == (10, -20, 30, 40) and out[0].vbat_mv == 24100
    assert out[0].flags == P.FLAG_WATCHDOG


def test_basura_y_trama_cortada():
    p = P.FrameParser()
    f = P.encode_cmd(P.Cmd(1, 0, 0, 0))
    out = p.feed(b"\x00\xAA\x13" + f[:5])
    assert out == []
    out = p.feed(f[5:])
    assert len(out) == 1


def test_crc_malo_se_descarta_y_se_recupera():
    p = P.FrameParser()
    bad = bytearray(P.encode_cmd(P.Cmd(1, 1, 1, 1)))
    bad[6] ^= 0xFF
    good = P.encode_cmd(P.Cmd(2, 0, 0, 0))
    out = p.feed(bytes(bad) + good)
    assert [m.seq for m in out] == [2]
    assert p.crc_errors == 1


def test_largo_invalido():
    p = P.FrameParser()
    out = p.feed(b"\xAA\x55\xFF\x01")
    assert out == [] and p.length_errors == 1


def test_sync_partido_entre_lecturas():
    p = P.FrameParser()
    f = P.encode_cmd(P.Cmd(9, 0, 0, 0))
    assert p.feed(f[:1]) == []
    assert len(p.feed(f[1:])) == 1


def test_tamanos():
    assert P.CMD_SIZE == 14 and P.STATE_SIZE == 40


def test_can_ida_y_vuelta():
    f = P.CanFrame(0x1ABCDE, True, b"\x01\x02\x03")
    out = P.FrameParser().feed(P.encode_can(f, P.TYPE_CAN_RX))
    assert len(out) == 1 and out[0].id == 0x1ABCDE and out[0].extended
    assert out[0].data == b"\x01\x02\x03"


def test_can_estandar_8_bytes():
    f = P.CanFrame(0x123, False, bytes(range(8)))
    raw = P.encode_can(f)
    assert len(raw) == 6 + P.CAN_SIZE
    out = P.FrameParser().feed(raw)[0]
    assert out.id == 0x123 and not out.extended and out.data == bytes(range(8))
