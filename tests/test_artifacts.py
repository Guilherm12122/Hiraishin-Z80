"""Regressões de formato e consistência dos artefatos executáveis."""

from pathlib import Path
import tempfile
import unittest

from tools.gerar_software import ROOT, check_release
from tools.intel_hex import read_image, write_image


class IntelHexTests(unittest.TestCase):
    def test_official_images_and_simulator_configuration(self):
        check_release()

    def test_diagnostic_hex_images(self):
        diagnostics = ROOT / "tests/diagnostics"
        memory = read_image(diagnostics / "teste-ram.hex")
        copy = read_image(diagnostics / "teste-copia-ram.hex")
        self.assertEqual(memory[0], 0xF3)
        self.assertEqual([copy[address] for address in range(0x4000, 0x4008)],
                         [0x3E, 0x42, 0x32, 0x00, 0x90, 0x76, 0x18, 0xFE])

    def test_sparse_round_trip(self):
        image = {0x0000: 0, 0x0001: 0xFF, 0x4000: 0xC3, 0xFFFF: 0x80}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "image.hex"
            write_image(path, image)
            self.assertEqual(read_image(path), image)

    def test_rejects_bad_checksum_missing_eof_and_overlaps(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "image.hex"
            cases = (":01000000F300\n:00000001FF\n", ":01000000F30C\n",
                     ":01000000F30C\n:01000000F30C\n:00000001FF\n")
            for data in cases:
                with self.subTest(data=data):
                    path.write_text(data, encoding="ascii")
                    with self.assertRaises(ValueError):
                        read_image(path)
