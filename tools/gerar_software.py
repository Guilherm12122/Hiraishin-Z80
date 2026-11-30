"""Monta os programas Z80 com SjASMPlus e confere os HEX oficiais."""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess

if __package__:
    from .intel_hex import read_image, read_records, write_image
else:
    from intel_hex import read_image, read_records, write_image


ROOT = Path(__file__).resolve().parents[1]
CIRCUIT = ROOT / "simulation/circuit-2"
SIM = CIRCUIT / "physical/hiraishin-integrado-cis-fisico.sim1"
DIAGNOSTIC = SIM.with_name("hiraishin-integrado-cis-fisico-diagnostico.sim1")
ROM = CIRCUIT / "rom-completa.hex"
APP = ROOT / "software/examples/adivinhacao.hex"
SKETCH = ROOT / "firmware/arduino/ponte-bidirecional"
UNO = SKETCH / "ponte-bidirecional.ino.hex"
SO_LOAD = 0x4000
SO_EXEC = 0x8000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_simulation(path, frequency, rom):
    source = path.read_text(encoding="utf-8-sig")
    memory = re.search(r'<item [^\n]*CircId="Memory-9"[^\n]*\bMem="([^"]+)"', source)
    require(memory is not None, "A ROM embutida não foi encontrada.")
    cells = [int(cell or 0) for cell in memory[1].split(",")]
    require(len(cells) <= 0x8000 and all(0 <= cell <= 255 for cell in cells),
            "ROM embutida com tamanho ou byte inválido.")
    require(all(0 <= address < 0x8000 for address in rom), "Intel HEX fora da ROM.")
    require(all((cells[address] if address < len(cells) else 0) == rom.get(address, 0)
                for address in range(0x8000)), "ROM embutida difere de rom-completa.hex.")
    clock = re.search(r'<item [^\n]*CircId="Clock-2"[^\n]*\bFreq="([^"]+)"', source)
    require(clock is not None and clock[1] == frequency, f"Clock divergente: {path.name}.")
    avr = re.search(r'<mainCompProps [^>]+>', source)
    require(avr is not None, "Configuração do AVR não encontrada.")
    avr_props = dict(re.findall(r'(\w+)="([^"]*)"', avr[0]))
    program = Path(avr_props["Program"])
    require(not program.is_absolute() and (path.parent / program).resolve() == UNO.resolve(),
            "Caminho do AVR divergente.")
    require(avr_props["Frequency"] == "16 MHz", "Clock do AVR divergente.")
    terminal = re.search(r'<item [^\n]*CircId="SerialTerm-70"[^\n]*>', source)
    require(terminal is not None and all(
        setting in terminal[0] for setting in ('Baudrate="9600 _Bd"',
                                               'DataBits="8 _bits"', 'StopBits="1 _bits"')),
        "Parâmetros do terminal serial divergentes.")


def check_release():
    rom = read_image(ROM)
    for address in (0x421C, 0x4235, 0x4267, 0x4291):
        require(bytes(rom[index] for index in range(address - 2, address + 1)) == b"\x01\x00\x50",
                f"Timeout divergente em {address:04X}h.")
    require(rom[0x0112] + 256 * rom[0x0113] == sum(address >= SO_LOAD for address in rom),
            "SO_SIZE não bate com a ROM.")
    check_simulation(SIM, "1.8432 MHz", rom)
    check_simulation(DIAGNOSTIC, "10 kHz", rom)

    expected = 0xC000
    for address, data, _ in read_records(APP):
        require(address == expected and len(data) <= 16 and address + len(data) <= 0xF000,
                "Aplicação incompatível com a faixa, continuidade ou tamanho de registro do LOAD.")
        expected += len(data)
    uno = read_image(UNO)
    require(min(uno) == 0 and max(uno) < 0x7E00, "Imagem AVR fora da área de aplicação do Uno.")
    print(f"HEX válidos: ROM {len(rom)} bytes; aplicação {expected - 0xC000} bytes; "
          f"Arduino Uno {len(uno)} bytes. ROM embutida e caminho AVR conferidos.")


def assemble(tool, source, output):
    cmd = [tool, "--cleanonerror", f"--hex={output.as_posix()}", source.as_posix()]
    subprocess.run(cmd, cwd=ROOT, check=True)
    return read_image(output)


def compare_images(reference, actual):
    expected = read_image(reference)
    if expected != actual:
        changes = [address for address in sorted(expected.keys() | actual.keys())
                   if expected.get(address) != actual.get(address)]
        examples = ", ".join(f"{address:04X}h" for address in changes[:12])
        raise ValueError(f"{reference.name}: {len(changes)} diferenças, começando em {examples}")


def build_z80(tool):
    output = ROOT / "build/software"
    output.mkdir(parents=True, exist_ok=True)
    so = assemble(tool, ROOT / "software/os/so.asm", output / "so.hex")
    require(sorted(so) == list(range(SO_EXEC, SO_EXEC + len(so)))
            and len(so) <= 0x4000, "Layout inválido do SO.")
    boot_source = output / "boot-com-tamanho.asm"
    boot = ROOT / "software/bootloader/boot.asm"
    boot_source.write_text(f"SO_SIZE EQU {len(so)}\n" + boot.read_text(encoding="ascii"),
                           encoding="ascii")
    rom = assemble(tool, boot_source, output / "boot.hex")
    require(all(address < SO_LOAD for address in rom), "Boot sobrepõe a imagem do SO.")
    rom.update({address - SO_EXEC + SO_LOAD: value for address, value in so.items()})
    write_image(output / ROM.name, rom)
    compare_images(ROM, rom)

    app = assemble(tool, APP.with_suffix(".asm"), output / "adivinhacao-asm.hex")
    write_image(output / APP.name, app)
    compare_images(APP, app)
    for source in sorted((ROOT / "tests/diagnostics").glob("*.asm")):
        diagnostic = assemble(tool, source, output / f"{source.stem}.hex")
        compare_images(source.with_suffix(".hex"), diagnostic)
    print("ROM, aplicação e dois diagnósticos Z80 reproduzidos por endereço.")


def build_arduino(tool):
    output = ROOT / "build/arduino"
    output.mkdir(parents=True, exist_ok=True)
    subprocess.run([tool, "compile", "--fqbn", "arduino:avr:uno", "--output-dir",
                    str(output), str(SKETCH)], cwd=ROOT, check=True)
    compare_images(UNO, read_image(output / UNO.name))
    print("Firmware Arduino reproduzido por endereço.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verificar", action="store_true",
                        help="Confere os artefatos existentes sem montar.")
    parser.add_argument("--sjasmplus", default=os.environ.get("SJASMPLUS") or
                        shutil.which("sjasmplus"))
    parser.add_argument("--arduino-cli", help="Compila também o Uno com Arduino AVR 1.8.6.")
    options = parser.parse_args()
    check_release()
    if not options.verificar:
        if not options.sjasmplus:
            parser.error("Informe --sjasmplus ou use --verificar.")
        build_z80(options.sjasmplus)
    if options.arduino_cli:
        build_arduino(options.arduino_cli)


if __name__ == "__main__":
    main()
