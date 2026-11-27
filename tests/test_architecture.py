"""Contrato de endereçamento e habilitação do Circuito 2."""

import importlib.util
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
REV1 = ROOT / "hardware/kicad/REV1"
spec = importlib.util.spec_from_file_location("gerador_kicad", REV1 / "gerar_esquematico.py")
kicad = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kicad)


def memory_selection(address, mreq=0, rfsh=1):
    enabled = mreq == 0 and rfsh == 1
    return (enabled and address < 0x8000,
            enabled and address >= 0x8000)


def io_selection(address, iorq=0, m1=1):
    selected = iorq == 0 and m1 == 1 and not (address & 0xE0)
    return selected and address & 1 == 0, selected and address & 1 == 1


class ArchitectureTests(unittest.TestCase):
    def test_memory_map_and_refresh(self):
        for address in range(0x10000):
            self.assertEqual(sum(memory_selection(address)), 1)
            self.assertFalse(any(memory_selection(address, mreq=1)))
            self.assertFalse(any(memory_selection(address, rfsh=0)))
        self.assertEqual(memory_selection(0), (True, False))
        self.assertEqual(memory_selection(0x8000), (False, True))

    def test_io_windows_and_acknowledge(self):
        for address in range(0x10000):
            self.assertLessEqual(sum(io_selection(address)), 1)
            self.assertEqual(sum(io_selection(address)), int((address & 255) < 32))
            self.assertFalse(any(io_selection(address, iorq=1)))
            self.assertFalse(any(io_selection(address, m1=0)))
        self.assertEqual(io_selection(0x00), (True, False))
        self.assertEqual(io_selection(0x01), (False, True))
        self.assertEqual(io_selection(0x1F), (False, True))
        self.assertEqual(io_selection(0x20), (False, False))

    def test_documented_mirrors(self):
        for high in range(256):
            for low in range(256):
                self.assertEqual(io_selection((high << 8) | low), io_selection(low))
        self.assertEqual(io_selection(0x00), io_selection(0x18))

    def test_conectividade_da_simulacao(self):
        mapping, pins, _ = kicad.read_sources(ROOT / "simulation/circuit-2")
        self.assertEqual(len(mapping), 67)
        self.assertEqual(len(pins), 229)
        self.assertEqual(mapping["HALT_N"]["pins"], ["Z80-1-CPORT0HALT"])

    def test_decodificacao_pela_netlist(self):
        root = ET.parse(REV1 / "Hiraishin-Z80-REV1.net.xml").getroot()
        pins = {(node.get("ref"), node.get("pin")): net.get("name").removeprefix("/")
                for net in root.findall("./nets/net") if not net.get("name").startswith("unconnected-")
                for node in net.findall("node")}
        self.assertEqual(kicad.check_logic(pins), 4096)
        for bit in range(8):
            self.assertEqual(pins["A1", str(17 + bit)], f"P{bit}")
            self.assertEqual(pins["U6", str(19 - bit)], f"P{bit}")
            self.assertEqual(pins["U8", str(18 - bit)], f"D{bit}")
            self.assertEqual(pins["U9", str(18 - bit)], f"D{bit}")
        self.assertEqual(pins["U9", "2"], "ACK")
        for pin in range(3, 10):
            self.assertEqual(pins["U9", str(pin)], "GND")


if __name__ == '__main__':
    unittest.main()
