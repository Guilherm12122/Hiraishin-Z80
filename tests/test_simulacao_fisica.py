"""Verifica os arquivos SimulIDE físicos sem abrir o simulador."""

import csv
import importlib.util
import json
import unittest

from tools import gerar_simulacao_fisica as sim


class PhysicalCircuitTests(unittest.TestCase):
    def test_perfis_usam_a_mesma_fiacao_e_rom(self):
        main = (sim.OUT / f"{sim.NAME}.sim1").read_text(encoding="utf-8")
        slow = (sim.OUT / f"{sim.NAME}-diagnostico.sim1").read_text(encoding="utf-8")
        slow_expected = main.replace('Freq="1.8432 MHz"', 'Freq="10 kHz"').replace(
            'label="SG-51P (clock ideal)"', 'label="Diagnostico 10 kHz (clock ideal)"')
        self.assertEqual(slow, slow_expected)
        rom = next(line for line in sim.BASE.read_text(encoding="utf-8").splitlines()
                   if 'CircId="Memory-9"' in line)
        other = next(line for line in main.splitlines() if 'CircId="Memory-9"' in line)
        self.assertEqual(dict(sim.ATTR.findall(rom))["Mem"], dict(sim.ATTR.findall(other))["Mem"])
        self.assertEqual((sim.OUT / "../../../firmware/arduino/ponte-bidirecional/"
                          "ponte-bidirecional.ino.hex").resolve(), sim.SKETCH)
        original = json.loads(sim.ORIGINAL_MAP.read_text(encoding="utf-8"))
        extracted = dict(sim.audit(main, original))
        delivered = json.loads((sim.OUT / "hiraishin-mapeamento-fisico.json").read_text(
            encoding="utf-8"))
        self.assertEqual(extracted, delivered["redes"])

    def test_fios_unicos_e_terminacoes_numeradas(self):
        lines = (sim.OUT / f"{sim.NAME}.sim1").read_text(encoding="utf-8").splitlines()
        self.assertFalse(any('itemtype="Tunnel"' in line for line in lines))
        pins = [pin for wire in sim.read_wires(lines) for pin in (wire.start, wire.end)]
        self.assertEqual(len(pins), len(set(pins)))
        with (sim.OUT / "conexoes-fisicas.csv").open(encoding="utf-8-sig", newline="") as file:
            rows = {(row["Componente"], int(row["Pino ou pad"])): row
                    for row in csv.DictReader(file)}
        for bit, pin in enumerate(sim.D373):
            self.assertEqual(rows["U6", pin]["Rede física prevista"], f"D{bit}")
        for bit, pin in enumerate(sim.Q373):
            self.assertEqual(rows["U6", pin]["Rede física prevista"], f"P{bit}")
        for name, (pin, _) in sim.PULLS.items():
            self.assertEqual(rows["U10", pin]["Rede física prevista"], f"{name}_N")

    def test_decodificacao_a_partir_dos_pinos_fisicos(self):
        path = sim.REV1 / "gerar_esquematico.py"
        spec = importlib.util.spec_from_file_location("gerador_kicad", path)
        kicad = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kicad)
        with (sim.OUT / "conexoes-fisicas.csv").open(encoding="utf-8-sig", newline="") as file:
            source = list(csv.DictReader(file))
        pins = {}
        for row in source:
            ref, _, pin = row["Pino KiCad REV1"].partition(".")
            if ref.startswith("U") and row["Rede física prevista"] not in ("NC", ""):
                pins[ref, pin] = row["Rede física prevista"]
        self.assertEqual(kicad.check_logic(pins), 4096)
