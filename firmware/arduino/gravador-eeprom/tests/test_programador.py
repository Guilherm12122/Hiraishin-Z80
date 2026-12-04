import hashlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import programar_rom as app


class SerialSimulada:
    def __init__(self):
        self.mem = bytearray(app.SIZE)
        self.writes = []
        self.armed = False
        self.reply = b""

    def write(self, packet):
        op, *fields = packet.decode().split()
        args = [int(field, 16) for field in fields]
        response = "OK"
        if op in ("I", "E"):
            self.armed = op == "E"
        elif op == "R":
            response = f"{self.mem[args[0]]:02X}"
        elif op in ("P", "W") and self.armed:
            self.writes.append((op, *args))
            self.mem[args[0]] = args[1]
        else:
            response = "ERR COMMAND"
        self.reply = (response + "\r\n").encode()
        return len(packet)

    def read_until(self, terminator, size):
        return self.reply


class Programador(unittest.TestCase):
    def setUp(self):
        self.port = SerialSimulada()
        self.image = bytearray(app.SIZE)
        self.image[-1] = 0xA5
        self.enterContext(redirect_stdout(StringIO()))
        self.save = self.enterContext(patch.object(app, "salvar"))

    def test_write_verify_32k(self):
        for sdp in (False, True):
            port = SerialSimulada()
            with patch("builtins.input", return_value="GRAVAR"):
                app.operar(port, self.image, "write", sdp)
            self.assertEqual(port.writes, [("P" if sdp else "W", 32767, 165)])
            self.assertEqual(self.save.call_args.args[0], self.image)
            self.assertFalse(port.armed)

    def test_backup_and_cancel(self):
        app.operar(self.port, None, "backup")
        with patch("builtins.input", return_value="não"):
            app.operar(self.port, self.image, "write")
        self.assertEqual(self.save.call_count, 2)
        self.assertFalse(self.port.writes)
        self.assertFalse(self.port.armed)

    def test_verify_catches_last_byte(self):
        with self.assertRaisesRegex(ValueError, "1 divergências"):
            app.operar(self.port, self.image, "verify")
        self.assertFalse(self.port.writes)

    def test_invalid_serial(self):
        for reply, error in [(b"", TimeoutError), (b"F", TimeoutError),
                             (b"000\n", RuntimeError), (b"ERR VERIFY\n", RuntimeError)]:
            with patch.object(self.port, "read_until", return_value=reply):
                with self.assertRaises(error):
                    app.ler_rom(self.port)

    def test_disconnect_during_write_and_disarm(self):
        with patch.object(app, "enviar", side_effect=[None, OSError("USB"), TimeoutError("I")]):
            with self.assertRaisesRegex(OSError, "USB") as caught:
                app.gravar(self.port, self.image, self.port.mem, False)
        self.assertIn("desarmar", caught.exception.__notes__[0])

    def test_hex_errors(self):
        data = ":01000000C33C\n"
        eof = ":00000001FF\n"
        for raw in ("", data, eof, data + data + eof, data + eof + data,
                    ":01000000C33D\n" + eof, ":01800000007F\n" + eof):
            with self.subTest(raw=raw), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "test.hex"
                path.write_text(raw)
                with self.assertRaises(ValueError):
                    app.carregar_rom(path)

    def test_canonical_image_and_dry_run(self):
        path = app.ROOT / "simulation/circuit-2/rom-completa.hex"
        with patch.object(app.serial, "Serial", side_effect=AssertionError):
            app.main(["--dry-run", str(path)])
        image = app.carregar_rom(path)
        self.assertEqual(len(image), 32768)
        self.assertEqual(image[:4], bytes.fromhex("C3 00 01 00"))
        self.assertEqual(hashlib.sha256(image).hexdigest(),
                         "0793a2472edee3ab4a1d64cc2d410dafc457d4ee77751c384a90287ceb1cdaa5")
