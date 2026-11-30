"""Gera duas variantes do Circuito 2 físico e audita a fiação por terminal."""

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from html import escape
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "simulation/circuit-2"
OUT = SOURCE / "physical"
SKETCH = ROOT / "firmware/arduino/ponte-bidirecional/ponte-bidirecional.ino.hex"
BASE = SOURCE / "hiraishin-integrado-cis-tudo-por-fios.sim1"
ORIGINAL_MAP = SOURCE / "hiraishin-mapeamento-fios.json"
REV1 = ROOT / "hardware/kicad/REV1"
NAME = "hiraishin-integrado-cis-fisico"
VCC = "Fixed Voltage-401-outnod"
GND = "Ground-403-Gnd"
CLOCK = "Clock-2-outnod"
RESET = "And Gate-704-out"
CT = "Capacitor-702-lPin"
PULLS = {"INT": (16, (-272, 112)), "NMI": (17, (-272, 168)),
         "WAIT": (24, (-272, 224)), "BUSRQ": (25, (-272, 280))}
D373 = (3, 4, 7, 8, 13, 14, 17, 18)
Q373 = (2, 5, 6, 9, 12, 15, 16, 19)
HCT = ("74HC138", "74HC32", "74HC04", "74HC245")
ATTR = re.compile(r'([\w-]+)="([^"]*)"')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def parse_point(raw):
    return tuple(map(int, raw.split(",")))


def terminal_item(pin):
    return pin.rsplit("-", 1)[0]


def attrs(line, **changes):
    for key, value in changes.items():
        value = escape(str(value), quote=True)
        pattern = rf'\b{key}="[^"]*"'
        if re.search(pattern, line):
            line = re.sub(pattern, lambda _: f'{key}="{value}"', line, count=1)
        else:
            pos = line.rfind("/>") if line.rstrip().endswith("/>") else line.rfind(">")
            line = line[:pos].rstrip() + f' {key}="{value}" ' + line[pos:]
    return line


@dataclass
class Wire:
    start: str
    end: str
    points: list

    def render(self, number):
        points = ",".join(str(n) for point in self.points for n in point)
        return (f'<item itemtype="Connector" uid="Connector-{number}" '
                f'startpinid="{self.start}" endpinid="{self.end}" pointList="{points}" />')


def read_wires(lines):
    wires = []
    for line in lines:
        if 'itemtype="Connector"' in line:
            data = dict(ATTR.findall(line))
            coords = parse_point(data["pointList"])
            wires.append(Wire(data["startpinid"], data["endpinid"],
                              list(zip(coords[::2], coords[1::2]))))
    return wires


def groups(wires):
    """Conecta internamente os três pinos de cada Node, sem unir cruzamentos."""
    graph = defaultdict(set)
    for wire in wires:
        start, end = (terminal_item(pin) if pin.startswith("Node-") else pin
                      for pin in (wire.start, wire.end))
        graph[start].add(end)
        graph[end].add(start)
    visited = set()
    result = set()
    for terminal in graph:
        if terminal in visited:
            continue
        pending = [terminal]
        found = set()
        while pending:
            pin = pending.pop()
            if pin not in found:
                found.add(pin)
                pending.extend(graph[pin] - found)
        result.add(frozenset(pin for pin in found if not pin.startswith("Node-")))
        visited.update(found)
    return result


def orthogonal(points):
    clean = [points[0]]
    for x, y in points[1:]:
        a, b = clean[-1]
        if a != x and b != y:
            clean.append((x, b))
        if clean[-1] != (x, y):
            clean.append((x, y))
    return clean


def normalize_junctions(wires, locations):
    """Cada pino de componente recebe um fio. As derivações usam Node nativos."""
    ends = defaultdict(list)
    for wire in wires:
        ends[wire.start].append((wire, True))
        ends[wire.end].append((wire, False))
    extra, nodes = [], []
    for pin, uses in ends.items():
        if len(uses) == 1:
            continue
        origin = locations[pin]
        first, forward = uses[0]
        route = first.points if forward else first.points[::-1]
        near = next((pt for pt in route[1:] if pt != origin), None)
        require(near is not None, f"Ramo sem extensão: {pin}")
        dx = 0 if near[0] == origin[0] else (4 if near[0] > origin[0] else -4)
        dy = 0 if dx or near[1] == origin[1] else (4 if near[1] > origin[1] else -4)
        upstream, previous = pin, origin
        for index in range(len(uses) - 1):
            node = f"Node-{3000 + len(nodes)}"
            x, y = origin[0] + dx * (index + 1), origin[1] + dy * (index + 1)
            nodes.append(f'<item itemtype="Node" CircId="{node}" mainComp="false" Pos="{x},{y}" />')
            extra.append(Wire(upstream, f"{node}-0", [previous, (x, y)]))
            targets = uses[index:index+1] if index < len(uses) - 2 else uses[index:]
            for port, (wire, forward) in enumerate(targets, 1):
                if forward:
                    wire.start, wire.points[0] = f"{node}-{port}", (x, y)
                else:
                    wire.end, wire.points[-1] = f"{node}-{port}", (x, y)
            upstream, previous = f"{node}-2", (x, y)
    for wire in wires + extra:
        wire.points = orthogonal(wire.points)
        require(len(wire.points) >= 2, f"Fio sem comprimento: {wire.start} / {wire.end}")
    require(max(Counter(pin for w in wires + extra for pin in (w.start, w.end)).values()) == 1,
            "Um mesmo pino recebeu mais de um conector")
    return nodes, wires + extra


def component(kind, number, pos, label, **values):
    x, y = pos
    return attrs(f'<item itemtype="{kind}" CircId="{kind}-{number}" mainComp="false" '
                 f'Show_id="true" Show_Val="false" Pos="{x},{y}" rotation="0" hflip="1" '
                 'vflip="1" idLabPos="-16,-20" labelrot="0" valLabPos="-16,16" '
                 'valLabRot="0" />', label=label, **values)


def peripheral_network(model, wires, locations):
    def passive(kind, number, pos, label, **values):
        model.append(component(kind, number, pos, label, **values))
        x, y = pos
        if values.get("rotation", "0") == "90":
            locations[f"{kind}-{number}-lPin"] = (x, y-16)
            locations[f"{kind}-{number}-rPin"] = (x, y+16)
        else:
            locations[f"{kind}-{number}-lPin"] = (x-16, y)
            locations[f"{kind}-{number}-rPin"] = (x+16, y)

    def connect(first, last, *via):
        wires.append(Wire(first, last, orthogonal([locations[first], *via, locations[last]])))

    for i, (signal, (_, pos)) in enumerate(PULLS.items(), 1):
        rid = 710 + i
        passive("Resistor", rid, pos, f"RPU{i} /{signal}", Resistance="10 kΩ")
        connect(VCC, f"Resistor-{rid}-lPin", (-400, -280), (-400, pos[1]))
        target = f"Z80-1-CPORT0{signal}"
        if signal in ("WAIT", "BUSRQ"):
            x, y = locations[target]
            via_x = 82 if signal == "WAIT" else 96
            connect(f"Resistor-{rid}-rPin", target, (via_x, pos[1]), (via_x, y), (x+4, y))
        else:
            connect(f"Resistor-{rid}-rPin", target, (-68, pos[1]), (-68, locations[target][1]))

    # Por função: detecção de +5 V, temporização RC e saída de coletor aberto.
    passive("Resistor", 701, (116, -200), "Rt (modelo)", Resistance="10 kΩ")
    passive("Capacitor", 702, (160, -152), "Ct (modelo)", Capacitance="1 µF",
            Resistance="1e-06 Ω", InitVolt="0 V", ReaStep="0 ns", rotation="90")
    passive("Resistor", 703, (320, -244), "Pull-up /RESET", Resistance="10 kΩ")
    model.append(component("And Gate", 704, (248, -196), "POR funcional TL77xx",
                           Input_High_V="4.55 V", Input_Low_V="4.40 V",
                           Input_Imped="1e+09 Ω", Invert_Inputs="false", Num_Inputs="2 _Inputs",
                           Out_High_V="5 V", Out_Low_V="0 V", Out_Imped="40 Ω",
                           initHigh="false", Inverted="false", Open_Collector="true",
                           Tpd_ps="10 ns", Tr_ps="3 ns", Tf_ps="4 ns"))
    locations.update({"And Gate-704-in0": (232, -200), "And Gate-704-in1": (232, -192),
                      RESET: (264, -196)})
    passive("Resistor", 705, (160, -248), "R descarga (modelo)", Resistance="100 Ω")
    model.append(component("Push", 706, (224, -248), "RESET CPU", Norm_Close="false", Poles="1"))
    locations.update({"Push-706-pinP0": (208, -248), "Push-706-switch0pinN": (240, -248)})
    connect(VCC, "Resistor-701-lPin", (84, -280), (84, -200))
    connect("Resistor-701-rPin", CT, (160, -200))
    connect(CT, "And Gate-704-in0", (208, -168), (208, -200))
    connect(VCC, "And Gate-704-in1", (68, -280), (68, -184), (228, -184), (228, -192))
    connect(VCC, "Resistor-703-rPin", (352, -280), (352, -244))
    connect("Resistor-703-lPin", RESET, (288, -244), (288, -196))
    connect(CT, "Resistor-705-lPin", (144, -168))
    connect("Resistor-705-rPin", "Push-706-pinP0")
    connect("Push-706-switch0pinN", GND, (256, -248), (256, -304), (480, -304))
    connect("Capacitor-702-rPin", GND, (160, -124), (472, -124), (472, -296))
    connect(RESET, "Z80-1-CPORT0RESET", (280, -196), (280, -120), (112, -120), (112, 120))

    # Rede de desacoplamento. As alimentações lógicas internas são implícitas.
    for index in range(1, 14):
        x = -72 + (index - 1) * 88
        passive("Capacitor", 720 + index, (x, -396), f"C{index} 100 nF",
                Capacitance="100 nF", Resistance="1e-06 Ω", InitVolt="0 V",
                ReaStep="0 ns", rotation="90")
    # Trilhos com junções próprias, alinhados acima e abaixo dos capacitores.
    for suffix, y, supply, tail in (("lPin", -440, VCC, (16, -440)),
                                     ("rPin", -352, GND, (480, -352))):
        number = 790 if suffix == "lPin" else 810
        # Usamos Node nativos diretamente nesta régua. Cada derivação tem três fios.
        for index in range(1, 14):
            node = f"Node-{number + index}"
            x = -72 + (index - 1) * 88
            model.append(f'<item itemtype="Node" CircId="{node}" mainComp="false" Pos="{x},{y}" />')
            for port in range(3):
                locations[f"{node}-{port}"] = (x, y)
            connect(f"{node}-1", f"Capacitor-{720+index}-{suffix}")
            if index < 13:
                locations[f"Node-{number+index+1}-0"] = (x+88, y)
                connect(f"{node}-2", f"Node-{number+index+1}-0")
        connect(supply, f"Node-{number+1}-0", (tail[0], tail[1]+12),
                (-88, tail[1]+12), (-88, tail[1]))
    locations["Uno-69-GND2"] = (8, 476)
    connect("Uno-69-GND2", GND, (-176, 476), (-176, -316), (480, -316))


def make_variant(lines, frequency):
    models = []
    locations = {}
    wires = []
    original = read_wires(lines)
    require(len(original) == 162, "Referência de fios mudou")
    for wire in original:
        locations[wire.start] = wire.points[0]
        locations[wire.end] = wire.points[-1]
        if any(pin.startswith("Fixed Voltage-402-") or
               pin in {f"Z80-1-CPORT0{name}" for name in PULLS}
               for pin in (wire.start, wire.end)):
            # Os terminais conectados em série na origem ainda precisam do trilho.
            retained = ({wire.start, wire.end}
                        - {f"Z80-1-CPORT0{name}" for name in PULLS})
            for pin in retained:
                if pin.startswith(("Memory-", "74HC245-")):
                    wires.append(Wire(VCC, pin, orthogonal([(16, -280), *wire.points])))
            continue
        wires.append(wire)
    for i in (430, 431):
        old = f"74HC573-{i}"
        new = f"74HC373-{i}"
        for wire in wires:
            for field in ("start", "end"):
                pin = getattr(wire, field)
                if not pin.startswith(old + "-"):
                    continue
                position = 0 if field == "start" else -1
                logical = pin[len(old)+1:]
                converted = f"{new}-{logical if logical != 'IE' else 'LE'}"
                if logical == "!OE":
                    x, y = locations[pin]
                    at = (x-48, y+8)
                    other = wire.points[-1] if position == 0 else wire.points[0]
                    way = orthogonal([at, (at[0]-12, at[1]),
                                      (at[0]-12, y+48), (x+76, y+48), other])
                    wire.points = way if position == 0 else way[::-1]
                else:
                    at = locations[pin]
                locations[converted] = at
                setattr(wire, field, converted)

    for line in lines:
        data = dict(ATTR.findall(line))
        ident = data.get("CircId", "")
        if data.get("itemtype") == "Connector" or ident == "Fixed Voltage-402":
            continue
        if ident.startswith("74HC573-"):
            ref, duty = ("U6", "TX") if ident.endswith("430") else ("U7", "CTRL")
            line = attrs(line, CircId=ident.replace("74HC573", "74HC373"),
                         label=f"{ref} 74HC373N {duty}", Input_High_V="3.5 V", Input_Low_V="1.5 V")
        if ident.startswith(HCT):
            ref = data["label"].split()[0]
            chosen = ident.split("-")[0].replace("74HC", "74HCT")
            line = attrs(line, label=f"{ref} SN{chosen}N", Input_High_V="2 V", Input_Low_V="0.8 V")
        if ident in ("Memory-9", "Memory-27"):
            rom = ident == "Memory-9"
            line = attrs(line, label="U11 AT28C256 (ROM generica)" if rom else
                         "U12 KM62256 (SRAM generica)", Input_High_V="2.0 V" if rom else "2.2 V",
                         Input_Low_V="0.8 V", Tpd_ps="150 ns" if rom else "70 ns")
        if ident == "Z80-1":
            line = attrs(line, label="U10 Z0840006PSC (Z80 NMOS)")
        if ident == "Clock-2":
            line = attrs(line, Freq=frequency,
                         label=("SG-51P (clock ideal)" if frequency.startswith("1.") else
                                "Diagnostico 10 kHz (clock ideal)"))
        if "mainCompProps" in line:
            target = SKETCH.relative_to(ROOT).as_posix()
            line = attrs(line, Program=f"../../../{target}", Auto_Load="true")
        if ident == "SerialTerm-70":
            line = attrs(line, SerialMon="true")
        if line.strip() and line.strip() != "</circuit>":
            models.append(line)

    peripheral_network(models, wires, locations)
    for index, (pos, title) in enumerate((
        ((-112, -484), "ALIMENTACAO 5 V   |   C1-C12 por CI; C13 para o oscilador"),
        ((56, -328), "RESET FUNCIONAL   |   TL77xx a confirmar"),
        ((680, -328), "CLOCK   |   SG-51P fisico: 1,8432 MHz"),
        ((-320, -32), "CPU E PULL-UPS"),
        ((368, -152), "MEMORIAS   |   A0-A14 / D0-D7"),
        ((-8, 308), "ARDUINO E INTERFACE PARALELA"),
        ((-8, 640), "DECODIFICACAO   |   MEMORIA E E/S")
    ), 1):
        models.append(component("TextComponent", 850 + index, pos, f"Bloco {index}", Text=title,
                                Show_id="false", Margin="4 _px", Border="0 _px", Color="#e7eef8",
                                Opacity="1", Font="Arial", Font_Color="#142e53",
                                Font_Size="12 _px", Fixed_Width="false"))
    nodes, done = normalize_junctions(wires, locations)
    return "\n\n".join([*models, *nodes, *(w.render(4000+i) for i, w in enumerate(done)),
                        "</circuit>"]) + "\n"


def audit(document, original):
    wires = read_wires(document.splitlines())
    extracted = groups(wires)
    original_nets = {name: set(net["pins"]) for name, net in original.items()}
    for name, net in original_nets.items():
        expected = {p.replace("74HC573-", "74HC373-") for p in net}
        expected = {p.removesuffix("-IE")+"-LE" if p.endswith("-IE") else p for p in expected}
        if name == "RESET_N":
            expected.remove("Fixed Voltage-402-outnod")
            expected.add(RESET)
        if name == "VCC":
            expected -= {f"Z80-1-CPORT0{item}" for item in PULLS}
        if name == "HALT_N":
            require(not any(expected & group for group in extracted), "/HALT foi conectado")
            yield name, sorted(expected)
            continue
        found = [group for group in extracted if group & expected]
        require(len(found) == 1 and expected <= found[0], f"Rede dividida: {name}: {found}")
        group = found[0]
        core = {pin for pin in group if terminal_item(pin).startswith(
            ("Z80-", "Memory-", "74HC", "Uno-", "SerialTerm-", "Clock-"))}
        require(core <= expected | {"Uno-69-GND2"}, f"Terminais deslocados: {name}: {core-expected}")
        extracted.remove(group)
        yield name, sorted(group)
    for i, signal in enumerate(PULLS, 1):
        group = frozenset({f"Z80-1-CPORT0{signal}", f"Resistor-{710+i}-rPin"})
        require(group in extracted, f"Pull-up incorreto: {signal}")
        extracted.remove(group)
        yield f"{signal}_N", sorted(group)
    for name, anchor in (("RESET_CT", CT), ("RESET_BOTAO", "Push-706-pinP0")):
        found = [group for group in extracted if anchor in group]
        require(len(found) == 1, f"Rede auxiliar ausente: {name}")
        extracted.remove(found[0])
        yield name, sorted(found[0])
    require(not extracted, f"Redes físicas inesperadas: {extracted}")


def physical_table(nets):
    refs = {}
    lib_functions = {}
    report = json.loads((REV1 / "comparacao-netlist.json").read_text(encoding="utf-8"))
    netlist = ET.parse(REV1 / "Hiraishin-Z80-REV1.net.xml").getroot()
    for net in netlist.findall("./nets/net"):
        for item in net.findall("node"):
            lib_functions[item.get("ref"), item.get("pin")] = (
                item.get("pinfunction", ""), net.get("name").removeprefix("/"))
    for name, group in report["redes"].items():
        for item in group["traduzidos"]:
            refs[item["simulide"]] = tuple(item["kicad"].split("."))
    rows = {}
    for name, terminals in nets.items():
        for terminal in terminals:
            old = terminal.replace("74HC373-", "74HC573-")
            if old.endswith("-LE"):
                old = old[:-3] + "-IE"
            if old not in refs:
                continue
            ref, pin = refs[old]
            if ref.startswith("J"):
                continue
            function, previous = lib_functions.get((ref, pin), ("", ""))
            actual = int(pin)
            if ref in ("U6", "U7"):
                logical = terminal.rsplit("-", 1)[1]
                function = logical
                if logical.startswith("D"):
                    actual = D373[int(logical[1:])]
                if logical.startswith("Q"):
                    actual = Q373[int(logical[1:])]
            require(previous == name or (ref == "U10" and name.endswith("_N") and previous == "VCC"),
                    f"Rede não equivalente no KiCad: {terminal} {previous} {name}")
            rows[ref, actual] = (function or terminal.rsplit("-", 1)[1], name,
                                 terminal, f"{ref}.{pin}", previous)
    for ref, vcc, gnd in (("U1", 16, 8), ("U2", 14, 7), ("U3", 14, 7), ("U4", 14, 7),
                           ("U5", 14, 7), ("U6", 20, 10), ("U7", 20, 10), ("U8", 20, 10),
                           ("U9", 20, 10), ("U10", 11, 29), ("U11", 28, 14), ("U12", 28, 14)):
        for pin, rail in ((vcc, "VCC"), (gnd, "GND")):
            rows[ref, pin] = (rail, rail, "Alimentação implícita no modelo", f"{ref}.{pin}", rail)
    for bit in range(2, 8):
        rows["U7", Q373[bit]] = (f"Q{bit}", "NC", f"74HC373-431-Q{bit}",
                                f"U7.{19-bit}", "NC")
    for ref, pin, function in (("U1", 14, "/Y1"), ("U1", 13, "/Y2"), ("U1", 12, "/Y3"),
                                ("U1", 11, "/Y4"), ("U1", 10, "/Y5"), ("U1", 9, "/Y6"),
                                ("U1", 7, "/Y7"), ("U4", 11, "4Y"), ("U10", 18, "/HALT"),
                                ("U10", 23, "/BUSACK")):
        rows[ref, pin] = (function, "NC", "Sem fio", f"{ref}.{pin}", "NC")
    for pin, name, net, sim in ((1, "OE", "aberto ou 5 V", "Implícito sempre habilitado"),
                               (7, "GND", "GND", "Implícito"),
                               (8, "OUT", "CLK", CLOCK), (14, "VDD", "VCC", "Implícito")):
        rows["X1", pin] = (name, net, sim, "J2.1" if pin == 8 else "", "CLK" if pin == 8 else "")
    for pin, direction in ((15, "D0/RX"), (16, "D1/TX")):
        net = "UART_RX" if pin == 15 else "UART_TX"
        rows["A1", pin] = (direction, net, f"Uno-69-{pin-15}", f"A1.{pin}", "Serial interna")
    for pin in (6, 7):
        rows["A1", pin] = ("GND", "GND comum", "Comum no módulo", f"A1.{pin}", "GND")
    rows["A1", 29] = ("GND digital", "GND comum", "Uno-69-GND2", "A1.29", "NC")
    for pin, function in enumerate(("REF", "RESIN", "CT", "GND", "/RESET", "RESET", "SENSE", "VCC"), 1):
        rows["SUP1", pin] = (f"{function} (referência TL7705A)", "Variante e ligação a confirmar",
                             RESET if pin == 5 else "Sem equivalente dedicado", "", "")
    for index, signal in enumerate(PULLS, 1):
        for pin, net, end in ((1, "VCC", "lPin"), (2, f"{signal}_N", "rPin")):
            rows[f"RPU{index}", pin] = ("10 kΩ", net, f"Resistor-{710+index}-{end}", "", "")
    for index in range(1, 14):
        for pin, net, end in ((1, "VCC", "lPin"), (2, "GND", "rPin")):
            rows[f"C{index}", pin] = ("100 nF", net, f"Capacitor-{720+index}-{end}",
                                      f"C{index}.{pin}" if index <= 12 else "",
                                      net if index <= 12 else "")
    return rows


def check_models(data):
    for name in (*HCT, "74HC373"):
        package = data / "ICs" / name / f"{name}_LS.package"
        require(package.is_file() and package.with_name(f"{name}.sim1").is_file(),
                f"Modelo ausente: {name}")
    pack = data / "ICs/74HC373/74HC373_LS.package"
    logic = {p.get("id") for p in ET.parse(pack).getroot().findall("pin")}
    expected = {"LE", "!OE", *(f"{side}{bit}" for side in "DQ" for bit in range(8))}
    require(logic == expected, "Pins do modelo 74HC373 diferem da referência")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modelos", type=Path, required=True, help="Pasta data do SimulIDE")
    options = parser.parse_args()
    check_models(options.modelos)
    source = BASE.read_text(encoding="utf-8-sig").splitlines()
    original = json.loads(ORIGINAL_MAP.read_text(encoding="utf-8-sig"))
    before = groups(read_wires(source))
    require(before == {frozenset(net["pins"]) for net in original.values()
                       if len(net["pins"]) > 1}, "Referência .sim1 e JSON divergentes")
    results = {}
    OUT.mkdir(exist_ok=True)
    for suffix, frequency in (("", "1.8432 MHz"), ("-diagnostico", "10 kHz")):
        document = make_variant(source, frequency)
        nets = dict(audit(document, original))
        if results:
            require(nets == results, "As duas frequências precisam da mesma fiação")
        results = nets
        (OUT / f"{NAME}{suffix}.sim1").write_text(document, encoding="utf-8", newline="\n")
    (OUT / "hiraishin-mapeamento-fisico.json").write_text(
        json.dumps({"redes": results, "perfis_clock": ["1.8432 MHz", "10 kHz"],
                    "redes_logicas_origem": len(original),
                    "terminais_origem": sum(len(net["pins"]) for net in original.values())},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    with (OUT / "conexoes-fisicas.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("Componente", "Pino ou pad", "Função", "Rede física prevista",
                         "Terminal do SimulIDE", "Pino KiCad REV1", "Rede KiCad REV1"))
        rows = physical_table(results)
        for (ref, number), values in sorted(rows.items()):
            writer.writerow((ref, number, *values))
    print(f"{len(results)} redes extraídas; {len(rows)} linhas de pinagem; {len(before)} redes "
          "originais com fios comparadas.")


if __name__ == "__main__":
    main()
