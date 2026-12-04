"""Transferência da ROM física do Hiraishin (Python 3.11+)."""
import argparse
import hashlib
import re
import sys
import time
from pathlib import Path

import serial
from intelhex import IntelHex

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from intel_hex import read_image

SIZE = 32768


def carregar_rom(path):
    cells = read_image(Path(path))
    if max(cells) >= SIZE:
        raise ValueError("Endereço fora da AT28C256")
    # Mesmo preenchimento de tools/gerar_software.py e da memória do SimulIDE.
    image = IntelHex(cells)
    image.padding = 0
    return bytes(image.tobinarray(start=0, end=SIZE - 1))


def resposta(port):
    raw = port.read_until(b"\n", size=64)
    if not raw.endswith(b"\n"):
        raise TimeoutError("Resposta serial incompleta ou ausente")
    return raw.removesuffix(b"\n").removesuffix(b"\r").decode("ascii")


def enviar(port, cmd, expected="OK"):
    packet = (cmd + "\n").encode("ascii")
    if port.write(packet) != len(packet):
        raise OSError(f"Envio incompleto de {cmd}")
    reply = resposta(port)
    if not re.fullmatch(expected, reply):
        raise RuntimeError(f"{cmd}: resposta inesperada {reply!r}")
    return reply


def progresso(label, count):
    if count % 2048 == 0:
        print(f"{label}: {count}/{SIZE}", flush=True)


def ler_rom(port):
    data = bytearray()
    for addr in range(SIZE):
        data.append(int(enviar(port, f"R {addr:04X}", "[0-9A-Fa-f]{2}"), 16))
        progresso("Leitura", addr + 1)
    return bytes(data)


def salvar(data, prefix):
    path = Path(f"{prefix}-{time.time_ns()}.bin")
    with path.open("xb") as out:
        out.write(data)
    print(path.resolve(), hashlib.sha256(data).hexdigest())
    return path


def gravar(port, image, current, sdp):
    if len(image) != SIZE or len(current) != SIZE:
        raise ValueError("Tamanho de imagem inválido")
    written = 0
    try:
        enviar(port, "E")
        for addr, value in enumerate(image):
            if value != current[addr]:
                op = "P" if sdp else "W"
                enviar(port, f"{op} {addr:04X} {value:02X}")
                written += 1
            progresso("Programação", addr + 1)
    except BaseException as original:
        try:
            enviar(port, "I")
        except Exception as cleanup:
            original.add_note(f"Falha adicional ao desarmar: {cleanup}")
        raise
    enviar(port, "I")
    print(f"Bytes escritos: {written}")


def operar(port, image, mode, sdp=False):
    enviar(port, "I")
    if mode in ("backup", "write"):
        current = ler_rom(port)
        salvar(current, "eeprom-backup")
        if mode == "backup":
            return
        if input("Digite GRAVAR para autorizar a escrita: ") != "GRAVAR":
            print("Cancelado antes da habilitação da escrita.")
            return
        gravar(port, image, current, sdp)
    actual = ler_rom(port)
    salvar(actual, "rom-lida")
    errors = [i for i in range(SIZE) if actual[i] != image[i]]
    if errors:
        for i in errors[:20]:
            print(f"{i:04X}: esperado {image[i]:02X}, lido {actual[i]:02X}")
        raise ValueError(f"{len(errors)} divergências")
    print("Verificação integral OK: 32768/32768 bytes")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("alvos", nargs="+", metavar="PORTA/HEX")
    modes = parser.add_mutually_exclusive_group()
    for opt in ("dry-run", "backup-only", "verify-only"):
        modes.add_argument("--" + opt, action="store_true")
    parser.add_argument("--sdp", action="store_true", help="usa a sequência SDP em cada escrita")
    args = parser.parse_args(argv)
    expected = 1 if args.dry_run or args.backup_only else 2
    if len(args.alvos) != expected or (args.sdp and (args.dry_run or args.backup_only or args.verify_only)):
        parser.error("Use --dry-run HEX, --backup-only PORTA, ou PORTA HEX [--verify-only | --sdp]")
    image = None
    if not args.backup_only:
        image = carregar_rom(args.alvos[-1])
        print(f"{len(image)} bytes | SHA-256 {hashlib.sha256(image).hexdigest()} | início {image[:16].hex(' ')}")
    if args.dry_run:
        return
    with serial.Serial(args.alvos[0], 115200, timeout=5, write_timeout=3) as port:
        if resposta(port) != "READY":
            raise RuntimeError("O gravador não anunciou READY ao abrir a porta")
        mode = "backup" if args.backup_only else "verify" if args.verify_only else "write"
        operar(port, image, mode, args.sdp)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, EOFError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        for note in getattr(exc, "__notes__", ()):
            print(note, file=sys.stderr)
        sys.exit(1)
