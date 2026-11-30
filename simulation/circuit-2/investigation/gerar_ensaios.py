"""Instrumenta cópias descartáveis do circuito, sem modificar os perfis físicos."""

import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.gerar_simulacao_fisica import OUT, SKETCH, component, read_wires, Wire

BUILD = ROOT / "build/investigacao"
PINS = ("TX", "RX", "REQ", "ACK", "MODE", "DRIVE", *(f"D{i}" for i in range(8)))
POSITIONS = {pin: (176, 968 + i * 8) for i, pin in enumerate(PINS)}


def bench_files():
    folder = BUILD / "data/HiraTrace"
    folder.mkdir(parents=True, exist_ok=True)
    package = '<packageB name="HiraTrace" pins="14" width="5" height="16" type="None">\n'
    for index, pin in enumerate(PINS):
        package += (f'<pin type="" xpos="48" ypos="{8 + index*8}" angle="0" '
                    f'length="8" id="{pin}" label="{pin}" />\n')
    package += '</packageB>\n'
    (folder / "HiraTrace.package").write_text(package, encoding="ascii")
    (folder / "HiraTrace.mcu").write_text(
        '<iou name="HiraTrace" core="scripted" script="trace.as">\n'
        '  <propertygroup name="Main"><property name="GapMs" type="uint" /></propertygroup>\n'
        '  <ioport name="PORTA" pins="TX,RX,REQ,ACK,MODE,DRIVE" />\n'
        '  <ioport name="PORTB" pins="D0,D1,D2,D3,D4,D5,D6,D7" />\n'
        '</iou>\n', encoding="ascii")
    records = (ROOT / "software/examples/adivinhacao.hex").read_text().splitlines()
    script = Path(__file__).with_name("trace.as").read_text(encoding="utf-8")
    script = script.replace("/* RECORDS */", ", ".join(f'"{line}"' for line in records))
    (folder / "trace.as").write_text(script, encoding="utf-8")


def build(name, suffix, gap):
    source = (OUT / f"hiraishin-integrado-cis-fisico{suffix}.sim1").read_text(encoding="utf-8")
    path = os.path.relpath(SKETCH, BUILD).replace(os.sep, "/")
    source = re.sub(r'(<mainCompProps [^\n]*Program=")[^"]+', rf'\g<1>{path}', source)
    wires = read_wires(source.splitlines())
    parts = [line for line in source.splitlines()
             if 'itemtype="Connector"' not in line and line.strip() != "</circuit>"]
    parts.append(component("MCU", 9850, (128, 960), "HiraTrace UART 9600", GapMs=gap)
                 .replace('CircId="MCU-9850"', 'CircId="HiraTrace-9850"'))

    def locate(pin):
        return next(wire for wire in wires if pin in (wire.start, wire.end))

    serial = locate("Uno-69-0")
    assert serial.start == "Uno-69-0" and serial.end == "SerialTerm-70-pin0"
    serial.end = "HiraTrace-9850-TX"
    a, b = serial.points[0]
    x, y = POSITIONS["TX"]
    serial.points = [(a, b), (-56, b), (-56, y), (x, y)]
    taps = dict(zip(PINS[1:], ("Uno-69-1", "Uno-69-10", "Uno-69-11", "Uno-69-12",
                              "Uno-69-13", *(f"Uno-69-{i}" for i in range(2, 10)))))
    for index, (channel, pin) in enumerate(taps.items(), 1):
        wire = locate(pin)
        forward = wire.start == pin
        route = wire.points if forward else wire.points[::-1]
        a, b = route[0]
        x = a - 4 if route[1][0] < a else a + 4
        y = b
        node = f"Node-{9860 + index}"
        parts.append(f'<item itemtype="Node" CircId="{node}" mainComp="false" Pos="{x},{y}" />')
        other = wire.end if forward else wire.start
        wire.start, wire.end = f"{node}-1", other
        wire.points = [(x, y), *route[1:]]
        wires.append(Wire(pin, f"{node}-0", [(a, b), (x, y)]))
        qx, qy = POSITIONS[channel]
        track = -56 - index * 8
        wires.append(Wire(f"{node}-2", f"HiraTrace-9850-{channel}",
                          [(x, y), (track, y), (track, qy), (qx, qy)]))
    (BUILD / f"{name}.sim1").write_text(
        "\n".join([*parts, *(wire.render(10000 + i) for i, wire in enumerate(wires)), "</circuit>\n"]),
        encoding="utf-8", newline="\n")


if __name__ == "__main__":
    bench_files()
    build("nominal-pronto", "", 0)
    build("nominal-pausa-900ms", "", 900)
    build("diagnostico-pronto", "-diagnostico", 0)
    build("diagnostico-pausa-900ms", "-diagnostico", 900)
