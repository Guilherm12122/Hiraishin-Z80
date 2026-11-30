"""Gera a REV2 e verifica os pinos exportados contra SimulIDE e protoboard."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET
from functools import lru_cache
from itertools import product


NAME = "Hiraishin-Z80-REV2"
GRID = 1.27
VERSION = "20260306"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from tools.gerar_simulacao_fisica import D373, Q373, groups, read_wires

OFFICIAL_CIRCUIT = ROOT / "simulation/circuit-2/physical"
SIM_FILE = "hiraishin-integrado-cis-fisico.sim1"
MAP_FILE = "hiraishin-mapeamento-fisico.json"
PIN_FILE = "conexoes-fisicas.csv"
ZILOG = "https://www.radiomag.com.de/datasheets/ps0178-19386.pdf"
SAMSUNG = "https://www.knjn.com/datasheets/KM62256D.pdf"
MICROCHIP = ("https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/"
             "ProductDocuments/DataSheets/AT28C256-Industrial-Grade-256-Kbit-"
             "Paged-Parallel-EEPROM-Data-Sheet-DS20006386.pdf")
ARDUINO = "https://content.arduino.cc/assets/A000066-full-pinout.pdf"
TI = "https://www.ti.com/lit/ds/symlink/sn74hct{}.pdf"
HC373 = "https://www.ti.com/lit/ds/symlink/sn74hc373.pdf"
EPSON = "https://download.epsondevice.com/td/pdf/brief/SG-531PH_en.pdf"
TL7705A = "https://www.ti.com/lit/ds/symlink/tl7705a.pdf"
SG51_FOOTPRINT = "Oscillator:Oscillator_SeikoEpson_SG-8002DB"
JST = "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical"
CAP = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm"
RES = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
OR_PINS = ((1, 2, 3), (4, 5, 6), (9, 10, 8), (12, 13, 11))
INVERTER_PINS = ((1, 2), (3, 4), (5, 6), (9, 8), (11, 10), (13, 12))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identifier(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"Hiraishin-Z80/REV2/{name}"))


def quoted(value):
    return json.dumps(str(value), ensure_ascii=False)


def point(x, y):
    return f"{x:.4f} {y:.4f}"


def parse_sexpr(source):
    stack = [[]]
    for token in re.findall(r'"(?:\\.|[^"\\])*"|[^\s()"]+|[()]', source):
        if token == "(":
            stack.append([])
        elif token == ")":
            group = stack.pop()
            stack[-1].append(group)
        else:
            stack[-1].append(token)
    require(len(stack) == 1 and len(stack[0]) == 1, "S-expression inválida")
    return stack[0][0]


def children(node, tag):
    return [item for item in node if isinstance(item, list) and item[0] == tag]


def child(node, tag):
    return next(iter(children(node, tag)), None)


def sexpr(node):
    return "(" + " ".join(sexpr(item) if isinstance(item, list) else item
                          for item in node) + ")"


@lru_cache(maxsize=None)
def library(path):
    return {json.loads(item[1]): item for item in children(
        parse_sexpr(path.read_text(encoding="utf-8-sig")), "symbol")}


def load_symbol(data, key):
    lib, name = key.split(":")
    symbols = library(data / "symbols" / f"{lib}.kicad_sym")
    symbol = symbols[name]
    parent = child(symbol, "extends")
    if parent is None:
        return ["symbol", quoted(key), *symbol[2:]]
    base = load_symbol(data, f"{lib}:{json.loads(parent[1])}")
    props = {piece[1]: piece for piece in children(base, "property")}
    props.update({piece[1]: piece for piece in children(symbol, "property")})
    inherited = []
    for piece in base[2:]:
        if piece[0] == "symbol":
            suffix = json.loads(piece[1]).rsplit("_", 2)[1:]
            inherited.append(["symbol", quoted("_".join([name, *suffix])), *piece[2:]])
        elif piece[0] != "property":
            inherited.append(piece)
    return ["symbol", quoted(key), *props.values(), *inherited]


def pins_for(symbol, unit):
    for group in children(symbol, "symbol"):
        _, group_unit, style = json.loads(group[1]).rsplit("_", 2)
        if int(group_unit) not in (0, unit) or style not in ("0", "1"):
            continue
        for pin in children(group, "pin"):
            number = json.loads(child(pin, "number")[1])
            name = json.loads(child(pin, "name")[1])
            yield number, name, tuple(map(float, child(pin, "at")[1:]))


def dip(pins, wide=False):
    width = "15.24" if wide else "7.62"
    return f"Package_DIP:DIP-{pins}_W{width}mm_Socket"


def simulide_items(path):
    # O formato parece XML, mas possui nomes de atributos com espaços.
    source = path.read_text(encoding="utf-8-sig")
    return [dict(re.findall(r'([\w-]+)="([^"]*)"', line))
            for line in source.splitlines() if line.lstrip().startswith("<item ")]


def read_sources(folder):
    mapping = json.loads((folder / MAP_FILE).read_text(encoding="utf-8-sig"))["redes"]
    reverse = {pin: net for net, group in mapping.items() for pin in group}
    require(len(reverse) == sum(map(len, mapping.values())),
            "Terminal duplicado no mapeamento")
    direct = folder / SIM_FILE
    entries = simulide_items(direct)
    items = {item["CircId"]: item for item in entries if "CircId" in item}
    require(items["Clock-2"]["Freq"] == "1.8432 MHz", "Clock nominal divergente")
    require(not any(item.get("itemtype") == "Tunnel" for item in entries),
            "O circuito oficial deve conter apenas fiação explícita")
    wires = read_wires(direct.read_text(encoding="utf-8-sig").splitlines())
    pairs = {frozenset((wire.start, wire.end)) for wire in wires}
    require(len(wires) == len(pairs) and all(len(pair) == 2 for pair in pairs),
            "Fio SimulIDE inválido ou duplicado")
    connected = groups(wires)
    require(connected == {frozenset(group) for group in mapping.values() if len(group) > 1},
            "Fiação SimulIDE diverge do JSON")
    require(set(reverse) - set().union(*connected) == {"Z80-1-CPORT0HALT"},
            "Único terminal de origem sem fio deve ser /HALT")
    metadata = {
        direct.name: {
            "clock": items["Clock-2"]["Freq"],
            "cpu_cmos": items["Z80-1"]["CMOS"],
            "rom_sha256": hashlib.sha256(items["Memory-9"]["Mem"].encode()).hexdigest(),
        }
    }
    return mapping, reverse, metadata


class Schematic:
    def __init__(self, data, source):
        self.data = data
        self.source = source
        self.root = identifier("root")
        self.symbols = {}
        self.items = []
        self.terminal_map = {}
        self.physical = {}
        self.unconnected = set()
        self.footprints = {}

    def add(self, kind, content):
        stamp = identifier(f"{kind}-{len(self.items)}")
        self.items.append(f"({kind} {content} (uuid {stamp}))")

    def note(self, contents, x, y, size=1.5, bold=False):
        self.add("text", f'{quoted(contents)} (at {point(x, y)} 0)'
                 f' (effects (font (size {size} {size}) {"(bold yes)" if bold else ""})'
                 ' (justify left))')

    def section(self, title, x, y, right, bottom):
        self.add("rectangle", f"(start {point(x, y)}) (end {point(right, bottom)}) "
                 "(stroke (width 0.25) (type solid)) (fill (type none))")
        self.note(title, x + 4, y + 5, 2.2, True)

    def label_pin(self, net, x, y, angle, length):
        dx, dy = {0: (-1, 0), 90: (0, 1), 180: (1, 0), 270: (0, -1)}[angle]
        end = point(x + length * dx, y + length * dy)
        self.add("wire", f"(pts (xy {point(x, y)}) (xy {end})) "
                 "(stroke (width 0) (type default))")
        self.add("label", f'{quoted(net)} (at {end} 0)'
                 ' (effects (font (size 1.05 1.05)) (justify left bottom))')

    def place(self, key, ref, value, footprint, x, y, bindings, *, unit=1,
              datasheet="", fields=(0, -9), length=8, lengths=None, note=""):
        if key not in self.symbols:
            self.symbols[key] = load_symbol(self.data, key)
        pins = {number: (name, at) for number, name, at in
                pins_for(self.symbols[key], unit)}
        bindings = {str(number): assignment for number, assignment in bindings.items()}
        require(not (bindings.keys() - pins.keys()), f"Pino inválido em {ref}/{unit}")
        x, y = round(x / GRID) * GRID, round(y / GRID) * GRID
        px, py = x + fields[0], y + fields[1]
        properties = []
        is_power = ref.startswith("#")
        for name, contents, offset in (("Reference", ref, -1.5), ("Value", value, 0.3),
                                       ("Footprint", footprint, 0), ("Datasheet", datasheet, 0),
                                       ("Montagem", note, 0)):
            hidden = name not in ("Reference", "Value") or (is_power and name == "Reference")
            properties.append(f'(property {quoted(name)} {quoted(contents)}'
                              f' (at {point(px, py + offset)} 0)'
                              ' (effects (font (size 1.12 1.12))'
                              f' (justify left) {"(hide yes)" if hidden else ""}))')
        stamp = identifier(f"{ref}-{unit}")
        pin_stamps = " ".join(f'(pin {quoted(number)} (uuid {identifier(f"{stamp}-{number}")}))'
                              for number in pins)
        self.items.append(f'(symbol (lib_id {quoted(key)}) (at {point(x, y)} 0)'
                          f' (unit {unit}) (in_bom {"no" if is_power else "yes"})'
                          f' (on_board {"no" if is_power else "yes"}) (dnp no)'
                          f' (uuid {stamp}) {" ".join(properties)} {pin_stamps}'
                          f' (instances (project "{NAME}" (path "/{self.root}"'
                          f' (reference "{ref}") (unit {unit})))))')
        if footprint:
            self.footprints.setdefault((ref, footprint), set()).update(pins)
        for number, (name, (dx, dy, angle)) in pins.items():
            assignment = bindings.get(number)
            target = (ref, number)
            pin_x, pin_y = x + dx, y - dy
            if assignment is None:
                self.unconnected.add(target)
                self.add("no_connect", f"(at {point(pin_x, pin_y)})")
                continue
            if assignment in self.source:
                require(assignment not in self.terminal_map, f"Terminal duplicado: {assignment}")
                self.terminal_map[assignment] = (*target, name)
                net = self.source[assignment]
            else:
                require(assignment.startswith("="), f"Terminal não encontrado: {assignment}")
                net = assignment[1:]
            if not is_power:
                self.physical[target] = net
            self.label_pin(net, pin_x, pin_y, angle,
                           GRID * (lengths or {}).get(number, length))

    def write(self, path):
        symbols = "\n".join(map(sexpr, self.symbols.values()))
        content = "\n".join(self.items)
        path.write_text(f'(kicad_sch (version {VERSION}) (generator "hiraishin_python")'
                        f' (generator_version "10.0") (uuid {self.root})'
                        ' (paper "User" 594 335)'
                        ' (title_block (title "Hiraishin-Z80 | Computador de 8 bits")'
                        ' (rev "2 - protoboard")'
                        ' (comment 1 "Circuito 2 físico | 1,8432 MHz | revisão para auditoria"))'
                        f'\n(lib_symbols\n{symbols}\n)\n{content}\n'
                        '(sheet_instances (path "/" (page "1"))) (embedded_fonts no))\n',
                        encoding="utf-8", newline="\n")

    def check_footprints(self):
        for (ref, footprint), expected in self.footprints.items():
            lib, name = footprint.split(":")
            src = self.data / "footprints" / f"{lib}.pretty" / f"{name}.kicad_mod"
            pads = {json.loads(item[1]): item for item in children(
                parse_sexpr(src.read_text(encoding="utf-8-sig")), "pad") if item[1] != '""'}
            require(pads.keys() == expected, f"{ref}: pads {pads.keys()} divergem dos pinos {expected}")
            if footprint == SG51_FOOTPRINT:
                positions = {pin: tuple(map(float, child(pad, "at")[1:3]))
                             for pin, pad in pads.items()}
                require(positions == {"1": (0, 0), "7": (0, 15.24),
                                      "8": (7.62, 15.24), "14": (7.62, 0)},
                        "Geometria do oscilador difere da folha Epson")


def bank(numbers, prefix, base=0):
    """Traduz a ordem lógica do barramento para números físicos."""
    return {pin: f"{prefix}{bit}" for bit, pin in enumerate(numbers, base)}


def build(data, terminals):
    s = Schematic(data, terminals)
    s.section("CPU", 13, 17, 90, 125)
    s.section("Memória", 94, 17, 225, 125)
    s.section("Interface Arduino", 229, 17, 580, 125)
    s.section("Decodificação de memória e E/S", 13, 130, 371, 272)
    s.section("Clock", 375, 130, 448, 192)
    s.section("Reset da CPU", 451, 130, 580, 192)
    s.section("Alimentação e desacoplamento", 375, 196, 580, 272)
    s.note("A0–A15 endereços   ·   D0–D7 dados da CPU   ·   P0–P7 dados da ponte"
           "   ·   sufixo _N indica nível ativo baixo", 15, 282)

    cpu = bank([30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 1, 2, 3, 4, 5],
               "Z80-1-PORTA")
    cpu.update(bank([14, 15, 12, 8, 7, 9, 10, 13], "Z80-1-PORTD"))
    controls = {6: "CLK", 16: "INT", 17: "NMI", 19: "MREQ", 20: "IORQ",
                21: "RD", 22: "WR", 24: "WAIT", 25: "BUSRQ",
                26: "RESET", 27: "M1", 28: "RFSH"}
    cpu.update({pin: f"Z80-1-CPORT0{signal}" for pin, signal in controls.items()})
    cpu.update({11: "=VCC", 29: "=GND"})
    s.place("CPU:Z84C00xxP", "U10", "Z0840006PSC", dip(40, True),
            53, 70, cpu, datasheet=ZILOG, fields=(-17, -35), lengths={"29": 4},
            note="Soquete DIP-40. Código informado como NMOS; conferir marcação.")
    s.note("U10  •  confirmar marcação NMOS/CMOS\n/HALT e /BUSACK livres.", 18, 117)

    for ref, key, val, source, section_x, dat, purpose in (
        ("U11", "Memory_EEPROM:28C256", "AT28C256-15PU", "Memory-9", 126, MICROCHIP,
         "0000h–7FFFh\nGravação externa."),
        ("U12", "Memory_RAM:KM62256CLP", "KM62256DLP-7L", "Memory-27", 191, SAMSUNG,
         "8000h–FFFFh\nDIP confirmado; conferir sufixo."),
    ):
        numbers = [10, 9, 8, 7, 6, 5, 4, 3, 25, 24, 21, 23, 2, 26, 1]
        mem = bank(numbers, f"{source}-in")
        mem.update(bank([11, 12, 13, 15, 16, 17, 18, 19], f"{source}-out"))
        mem.update({20: f"{source}-Pin_Cs", 22: f"{source}-Pin_outEnable",
                    27: f"{source}-Pin_We", 28: "=VCC", 14: "=GND"})
        s.place(key, ref, val, dip(28, True), section_x, 68, mem,
                datasheet=dat, fields=(-17, -28), note="Soquete DIP-28 de 600 mil.")
        s.note(purpose, section_x - 23, 112)

    for ref, source, center, ctrl in (("U6", "74HC373-430", 260, False),
                                       ("U7", "74HC373-431", 324, True)):
        latch = bank(D373, f"{source}-D")
        latch.update(bank(Q373[:2] if ctrl else Q373, f"{source}-Q"))
        latch.update({1: f"{source}-!OE", 11: f"{source}-LE", 20: "=VCC", 10: "=GND"})
        s.place("74xx:74HC373", ref, "74HC373N", dip(20), center, 65, latch,
                datasheet=HC373, fields=(-15, -22),
                note="HC conforme protótipo. Limiar TTL do Z80 pendente; HCT373 tem a mesma pinagem.")
        s.note("Latch controle" if ctrl else "Latch TX", center - 13, 104)

    for ref, source, center, title in (("U8", "74HC245-440", 391, "Retorno RX"),
                                       ("U9", "74HC245-441", 457, "Retorno ACK")):
        bus = bank(range(2, 10), f"{source}-A")
        bus.update(bank(range(18, 10, -1), f"{source}-B"))
        bus.update({1: f"{source}-AB/!BA", 19: f"{source}-!OE", 20: "=VCC", 10: "=GND"})
        s.place("74xx:74HC245", ref, "SN74HCT245N", dip(20), center, 65, bus,
                datasheet=TI.format("245"), fields=(-15, -23))
        s.note(title, center - 13, 104)

    uno = bank(range(17, 29), "Uno-69-", base=2)
    uno.update({6: "=GND", 7: "=GND", 29: "Uno-69-GND2"})
    s.place("MCU_Module:Arduino_UNO_R3", "A1", "Arduino Uno R3", "Module:Arduino_UNO_R3",
            538, 69, uno, datasheet=ARDUINO, fields=(-20, -40), lengths={"6": 4, "29": 6},
            note="Módulo externo/empilhado. Alimentação USB; VCC da placa separado.")
    s.note("USB serial do Uno · 9600 8N1\nGND comum; +5 V do Uno isolado de VCC.",
           505, 115)

    decode = {1: "A0", 2: "A1", 3: "A2", 4: "!E1", 5: "!E2", 6: "E3", 15: "!Q0"}
    pins = {pin: f"74HC138-404-{suffix}" for pin, suffix in decode.items()}
    pins.update({16: "=VCC", 8: "=GND"})
    s.place("74xx:74HCT138", "U1", "SN74HCT138N", dip(16), 52, 174, pins,
            datasheet=TI.format("138"), fields=(-18, -24))
    s.note("Y0 seleciona 00h–1Fh.\nA0 distingue dados de estado/controle.", 18, 205)

    # Numeração física das portas, sem depender da ordem em que o KiCad as desenha.
    for column, ref, suffix in ((129, "U2", "410"), (203, "U3", "411"),
                                (278, "U4", "412")):
        for unit, group in enumerate(OR_PINS, 1):
            pins = {pin: f"74HC32-{suffix}-{unit}{letter}"
                    for pin, letter in zip(group, "ABY")
                    if (ref, unit, letter) != ("U4", 4, "Y")}
            s.place("74xx:74LS32", ref, "SN74HCT32N", dip(14), column,
                    151 + (unit - 1) * 22, pins, unit=unit,
                    datasheet=TI.format("32"), fields=(-8, -9), length=10)
    for unit, (a, y) in enumerate(INVERTER_PINS, 1):
        pins = {a: f"74HC04-420-{unit}A", y: f"74HC04-420-{unit}Y"}
        s.place("74xx:74HCT04", "U5", "SN74HCT04N", dip(14),
                332, 150 + 19 * (unit - 1), pins, unit=unit,
                datasheet=TI.format("04"), fields=(-8, -8), length=8,
                lengths={str(a): 11} if unit in (4, 5) else None)
    for x, ref, key, value, unit, model in (
        (55, "U2", "74LS32", "SN74HCT32N", 5, "32"),
        (130, "U3", "74LS32", "SN74HCT32N", 5, "32"),
        (204, "U4", "74LS32", "SN74HCT32N", 5, "32"),
        (279, "U5", "74HCT04", "SN74HCT04N", 7, "04"),
    ):
        s.place(f"74xx:{key}", ref, value, dip(14), x, 248, {14: "=VCC", 7: "=GND"},
                unit=unit, datasheet=TI.format(model), fields=(8, -3), length=5)

    connector = "Connector_Generic:Conn_01x02"
    s.place(connector, "J1", "Entrada 5 V", JST, 551, 211,
            {1: "Fixed Voltage-401-outnod", 2: "Ground-403-Gnd"}, fields=(-7, -7))
    s.place("Oscillator:SG-51", "X1", "SG-51P 1,8432 MHz", SG51_FOOTPRINT, 400, 157,
            {1: "=VCC", 7: "=GND", 8: "Clock-2-outnod", 14: "=VCC"},
            datasheet=EPSON, fields=(-19, -15), length=4)
    s.note("Medir níveis e bordas em U10.6.", 380, 185)
    s.place("Power_Supervisor:TL7705A", "U13", "TL7705ACP", dip(8),
            507, 158, {1: "=RESET_REF", 2: "=RESET_BOTAO", 3: "=RESET_CT", 4: "=GND",
                       5: "And Gate-704-out", 6: "=RESET_H", 7: "=VCC", 8: "=VCC"},
            datasheet=TL7705A, fields=(-14, -17), length=4, lengths={"2": 10, "3": 8})
    s.place(connector, "J3", "Botão RESET", JST, 476, 181,
            {1: "Push-706-pinP0", 2: "Push-706-switch0pinN"}, fields=(-7, -7), length=8)
    s.place("Device:R", "R1", "10 kΩ", RES, 550, 144,
            {1: "Resistor-703-rPin", 2: "Resistor-703-lPin"}, fields=(3, -2), length=3)
    s.place("Device:R", "R8", "10 kΩ", RES, 464, 155,
            {1: "=VCC", 2: "=RESET_BOTAO"}, fields=(3, -2), length=3)
    s.place("Device:R", "R9", "10 kΩ", RES, 551, 167,
            {1: "=RESET_H", 2: "=GND"}, fields=(3, -2), length=3)
    s.place("Device:C", "C15", "100 nF", CAP, 570, 144,
            {1: "=RESET_REF", 2: "=GND"}, fields=(3, -2), length=3)
    s.place("Device:C", "C16", "100 nF", CAP, 570, 167,
            {1: "Capacitor-702-lPin", 2: "Capacitor-702-rPin"},
            fields=(3, -2), length=3)
    s.note("J3: botão normalmente aberto. CT: medir atraso na partida.", 496, 187, 1.22)

    for i, (net, x) in enumerate((("VCC", 495), ("GND", 520)), 1):
        s.place("power:PWR_FLAG", f"#FLG0{i:02}", "PWR_FLAG", "", x, 210,
                {1: f"={net}"}, fields=(-7, -8), length=3)
    for i, (net, x) in enumerate((("DRIVE_RX", 510), ("ACK", 548)), 2):
        s.place("Device:R", f"R{i}", "10 kΩ", RES, x, 231, {1: f"={net}", 2: "=GND"},
                fields=(3, -2), length=4)
    for i, net in enumerate(("INT_N", "NMI_N", "WAIT_N", "BUSRQ_N"), 1):
        s.place("Device:R", f"R{i+3}", "10 kΩ", RES, 388 + (i-1) * 29, 223,
                {1: f"Resistor-{710+i}-lPin", 2: f"Resistor-{710+i}-rPin"},
                fields=(3, -2), length=3, note=f"Pull-up de {net}.")
    consumers = [f"U{n}" for n in range(1, 13)] + ["X1", "U13"]
    for i, consumer in enumerate(consumers):
        x, y = 386 + i * 14.1, 252
        capacitor = {1: f"Capacitor-{721+i}-lPin", 2: f"Capacitor-{721+i}-rPin"}
        if i == 13:
            capacitor = {1: "=VCC", 2: "=GND"}
        s.place("Device:C", f"C{i+1}", "100 nF", CAP, x, y, capacitor,
                fields=(3, -2), length=3, note=f"Desacoplamento local de {consumer}.")
    s.note("C1–C12 em U1–U12 · C13 em X1 · C14 em U13 · J1.1 = +5 V.", 380, 266)
    return s


# Portas virtuais internas ao Uno e saídas que não têm consumidor físico.
OMITTED = {
    "Z80-1-CPORT0HALT": "U10.18 sem consumidor na referência; recebe marcador NC.",
    "Uno-69-0": "UART interna do Uno; pad A1.15 sem ligação na PCB.",
    "Uno-69-1": "UART interna do Uno; pad A1.16 sem ligação na PCB.",
    "SerialTerm-70-pin0": "Terminal virtual substituído pelo USB serial do Uno.",
    "SerialTerm-70-pin1": "Terminal virtual substituído pelo USB serial do Uno.",
    "And Gate-704-in0": "O comparador ideal é substituído pelo temporizador do supervisor.",
    "And Gate-704-in1": "A detecção ideal de alimentação é substituída por SENSE em U13.7.",
    "Resistor-701-lPin": "A resistência de carga do modelo é substituída pela fonte interna de CT.",
    "Resistor-701-rPin": "A resistência de carga do modelo é substituída pela fonte interna de CT.",
    "Resistor-705-lPin": "A descarga manual do modelo é substituída pela entrada RESIN.",
    "Resistor-705-rPin": "A descarga manual do modelo é substituída pela entrada RESIN.",
}


def check_logic(net_by_pin):
    """Exercita as portas pela conectividade exportada, com níveis ideais."""
    inputs = ("A15", "A0", "A5", "A6", "A7", "RFSH_N", "M1_N", "MREQ_N",
              "IORQ_N", "RD_N", "WR_N", "DRIVE_RX")
    or_gates = [tuple(net_by_pin[ref, str(pin)] for pin in pins)
                for ref in ("U2", "U3", "U4") for pins in OR_PINS
                if (ref, str(pins[-1])) in net_by_pin]
    inverters = [tuple(net_by_pin["U5", str(pin)] for pin in pins)
                 for pins in INVERTER_PINS]
    decoder = [net_by_pin["U1", str(pin)] for pin in (1, 2, 3, 4, 5, 6, 15)]
    a, b, c, e1, e2, e3, y0 = decoder
    cases = 0
    for levels in product((False, True), repeat=len(inputs)):
        a15, a0, a5, a6, a7, rfsh, m1, mreq, iorq, rd, wr, drive = levels
        signals = {"VCC": True, "GND": False, **dict(zip(inputs, levels))}
        signals[y0] = (signals[a] or signals[b] or signals[c] or signals[e1]
                       or signals[e2] or not signals[e3])
        pending = or_gates + inverters
        while pending:
            unresolved = []
            for *gate_inputs, output in pending:
                if all(pin in signals for pin in gate_inputs):
                    signals[output] = (any(signals[pin] for pin in gate_inputs)
                                       if len(gate_inputs) == 2 else not signals[gate_inputs[0]])
                else:
                    unresolved.append((*gate_inputs, output))
            require(len(unresolved) < len(pending), "Decodificação com entrada indefinida")
            pending = unresolved
        io_select = not (iorq or a5 or a6 or a7) and m1
        memory_select = not mreq and rfsh
        checks = {
            ("U11", "20"): not (memory_select and not a15),
            ("U12", "20"): not (memory_select and a15),
            ("U11", "22"): rd, ("U12", "22"): rd,
            ("U11", "27"): True, ("U12", "27"): wr,
            ("U6", "11"): io_select and not a0 and not wr,
            ("U7", "11"): io_select and a0 and not wr,
            ("U6", "1"): drive,
            ("U8", "1"): True, ("U9", "1"): True,
            ("U8", "19"): not (io_select and not a0 and not rd and drive),
            ("U9", "19"): not (io_select and a0 and not rd),
        }
        require(all(signals[net_by_pin[pin]] == expected for pin, expected in checks.items()),
                f"Decodificação divergente: {dict(zip(inputs, levels))}")
        cases += 1
    return cases


def check_protoboard(csv_path, actual, values):
    expected = {}
    with csv_path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        ref_key, pin_key, _, net_key, *_ = reader.fieldnames
        for row in reader:
            ref, pin, net = row[ref_key], row[pin_key], row[net_key]
            if ref == "SUP1":
                continue  # O CSV remete à variante real, conferida abaixo.
            if ref.startswith("RPU"):
                ref = f"R{int(ref.removeprefix('RPU')) + 3}"
            expected[ref, pin] = {"GND comum": "GND", "aberto ou 5 V": "VCC",
                                  "UART_RX": "NC", "UART_TX": "NC"}.get(net, net)
    expected.update({
        **{("U13", str(pin)): net for pin, net in enumerate((
            "RESET_REF", "RESET_BOTAO", "RESET_CT", "GND",
            "RESET_N", "RESET_H", "VCC", "VCC"), 1)},
        ("J3", "1"): "RESET_BOTAO", ("J3", "2"): "GND",
        ("R1", "1"): "VCC", ("R1", "2"): "RESET_N",
        ("R8", "1"): "VCC", ("R8", "2"): "RESET_BOTAO",
        ("R9", "1"): "RESET_H", ("R9", "2"): "GND",
        ("C14", "1"): "VCC", ("C14", "2"): "GND",
        ("C15", "1"): "RESET_REF", ("C15", "2"): "GND",
        ("C16", "1"): "RESET_CT", ("C16", "2"): "GND",
        ("R2", "1"): "DRIVE_RX", ("R2", "2"): "GND",
        ("R3", "1"): "ACK", ("R3", "2"): "GND",
        **{("A1", str(pin)): "NC" for pin in (4, 5, 8)},
        ("U11", "27"): "VCC",
    })
    discrepancies = {}
    for (ref, pin), net in expected.items():
        observed = actual.get((ref, pin), "NC")
        if observed.startswith("unconnected-"):
            observed = "NC"
        if observed != net:
            discrepancies[f"{ref}.{pin}"] = {"esperado": net, "exportado": observed}
    expected_values = {"U6": "74HC373N", "U7": "74HC373N", "U13": "TL7705ACP",
                       "X1": "SG-51P 1,8432 MHz",
                       **{f"R{i}": "10 kΩ" for i in range(1, 10)},
                       **{f"C{i}": "100 nF" for i in range(1, 17)}}
    for ref, value in expected_values.items():
        if values.get(ref) != value:
            discrepancies[ref] = {"esperado": value, "exportado": values.get(ref)}
    return len(expected), discrepancies


def compare(netlist, schematic, mapping, csv_path):
    root = ET.parse(netlist).getroot()
    actual = {}
    for net in root.findall("./nets/net"):
        name = net.get("name").removeprefix("/")
        for node in net.findall("node"):
            target = (node.get("ref"), node.get("pin"))
            require(target not in actual, f"Pino repetido na netlist: {target}")
            actual[target] = name
    missing = schematic.physical.keys() - actual.keys()
    mismatch = {f"{ref}.{pin}": {"expected": schematic.physical[ref, pin],
                                  "actual": actual[ref, pin]}
                for ref, pin in schematic.physical.keys() & actual.keys()
                if schematic.physical[ref, pin] != actual[ref, pin]}
    unknown = actual.keys() - schematic.physical.keys() - schematic.unconnected
    nc_with_signal = {f"{ref}.{pin}": actual[ref, pin] for ref, pin in schematic.unconnected
                      if (ref, pin) in actual and not actual[ref, pin].startswith("unconnected-")}
    require(not (schematic.terminal_map.keys() & OMITTED.keys()), "Omissão duplicada")
    require(set(schematic.source) == schematic.terminal_map.keys() | OMITTED.keys(),
            f"Terminais de origem sem classificação: "
            f"{set(schematic.source) - schematic.terminal_map.keys() - OMITTED.keys()}")
    details = {}
    mapped_ids = {f"{ref}.{pin}" for ref, pin, _ in schematic.terminal_map.values()}
    for name, group in mapping.items():
        retained = []
        for pin in group:
            if pin in schematic.terminal_map:
                ref, number, function = schematic.terminal_map[pin]
                retained.append({"simulide": pin, "kicad": f"{ref}.{number}",
                                 "funcao": function, "rede_exportada": actual.get((ref, number))})
        details[name] = {
            "traduzidos": retained,
            "terminais_fisicos_adicionais": sorted(
                f"{ref}.{pin}" for (ref, pin), net in schematic.physical.items()
                if net == name and f"{ref}.{pin}" not in mapped_ids),
            "excecoes": {pin: OMITTED[pin] for pin in group if pin in OMITTED},
        }
    for (ref, pin), name in schematic.physical.items():
        if name not in mapping:
            details.setdefault(name, {"traduzidos": [], "terminais_fisicos_adicionais": [],
                                      "excecoes": {}})["terminais_fisicos_adicionais"].append(
                                          f"{ref}.{pin}")
    errors = missing or mismatch or unknown or nc_with_signal
    usable = {pin: name for pin, name in actual.items() if pin in schematic.physical}
    values = {comp.get("ref"): comp.findtext("value")
              for comp in root.findall("./components/comp")}
    checked_pins, proto_diff = check_protoboard(csv_path, actual, values)
    return {"redes_origem": len(mapping), "terminais_origem": len(schematic.source),
            "redes_conectadas_origem": sum(len(group) > 1 for group in mapping.values()),
            "terminais_conectados_origem": sum(len(group) for group in mapping.values()
                                              if len(group) > 1),
            "terminais_traduzidos": len(schematic.terminal_map),
            "redes_fisicas_exportadas": len(set(usable.values())),
            "pinos_fisicos_conferidos": len(schematic.physical),
            "pinos_verificados_csv_e_protoboard": checked_pins,
            "divergencias_csv_e_protoboard": proto_diff,
            "combinacoes_logicas_conferidas": check_logic(usable) if not errors else 0,
            "pinos_ausentes": sorted(missing), "divergencias": mismatch,
            "pinos_inesperados": sorted(unknown), "nc_com_sinal": nc_with_signal,
            "redes": details}


def find_cli(explicit):
    found = explicit or os.environ.get("KICAD_CLI") or shutil.which("kicad-cli")
    if found:
        return Path(found).resolve()
    program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    paths = sorted((program_files / "KiCad").glob("10.*/bin/kicad-cli.exe"), reverse=True)
    require(paths, "kicad-cli não encontrado. Informe --kicad-cli.")
    return paths[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--circuito", type=Path, default=OFFICIAL_CIRCUIT,
                        help="Pasta de referência (padrão: simulation/circuit-2/physical)")
    parser.add_argument("--saida", type=Path, default=HERE)
    parser.add_argument("--kicad-cli", help="Caminho do kicad-cli")
    parser.add_argument("--bibliotecas", type=Path, help="Pasta com symbols e footprints")
    args = parser.parse_args()
    cli = find_cli(args.kicad_cli)
    version = subprocess.check_output([str(cli), "version"], text=True).strip()
    require(version.startswith("10."), f"Gerador destinado ao KiCad 10; encontrado {version}")
    data = args.bibliotecas or cli.parent.parent / "share" / "kicad"
    mapping, terminals, metadata = read_sources(args.circuito)
    schematic = build(data, terminals)
    schematic.check_footprints()
    out = args.saida.resolve()
    out.mkdir(parents=True, exist_ok=True)
    project = out / f"{NAME}.kicad_pro"
    if not project.exists():
        shutil.copyfile(HERE / project.name, project)
    sch = out / f"{NAME}.kicad_sch"
    net = out / f"{NAME}.net.xml"
    erc = out / "erc.json"
    if sch.exists():
        require('(generator "hiraishin_python")' in sch.read_text(encoding="utf-8-sig"),
                "O destino já contém um esquema independente ou salvo no editor. "
                "Escolha outro diretório com --saida.")
    schematic.write(sch)
    subprocess.run([str(cli), "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", str(net), str(sch)], check=True)
    # O caminho absoluto da máquina é acrescentado pelo kicad-cli.
    net_text = net.read_text(encoding="utf-8")
    net_text, count = re.subn(r"<source>[^<]+</source>",
                              f"<source>{sch.name}</source>", net_text, count=1)
    require(count == 1, "A origem da netlist exportada não foi encontrada")
    net.write_text(net_text, encoding="utf-8", newline="\n")
    result = compare(net, schematic, mapping, args.circuito / PIN_FILE)
    result["kicad"] = version
    result["simulacoes"] = metadata
    result["sha256_mapeamento"] = hashlib.sha256(
        (args.circuito / MAP_FILE).read_bytes()).hexdigest()
    result["sha256_csv_pinagem"] = hashlib.sha256((args.circuito / PIN_FILE).read_bytes()).hexdigest()
    erc_run = subprocess.run([str(cli), "sch", "erc", "--format", "json", "--severity-all",
                              "--exit-code-violations", "-o", str(erc), str(sch)])
    require(erc_run.returncode in (0, 5) and erc.is_file(),
            f"Falha ao executar ERC (código {erc_run.returncode})")
    result["erc_exit_code"] = erc_run.returncode
    (out / "comparacao-netlist.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    require(not any(result[key] for key in ("pinos_ausentes", "divergencias",
                                          "pinos_inesperados", "nc_com_sinal",
                                          "divergencias_csv_e_protoboard")),
            "A netlist diverge. Consulte comparacao-netlist.json.")
    subprocess.run([str(cli), "sch", "export", "pdf", "--no-background-color",
                    "-o", str(out / f"{NAME}.pdf"), str(sch)], check=True)
    subprocess.run([str(cli), "sch", "export", "bom", "--group-by", "Value,Footprint",
                    "-o", str(out / "bom.csv"), str(sch)], check=True)
    print(f'{result["terminais_traduzidos"]}/{result["terminais_origem"]} terminais '
          f'traduzidos. ERC retornou {erc_run.returncode}.')
    return erc_run.returncode


if __name__ == "__main__":
    raise SystemExit(main())
