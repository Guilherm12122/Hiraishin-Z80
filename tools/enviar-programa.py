#!/usr/bin/env python3
"""Envia LOAD e Intel HEX ao Hiraishin SO por uma tty Linux."""

import argparse
import os
from pathlib import Path
import select
import time

from intel_hex import read_records

def records(path):
    expected = 0xC000
    lines = []
    for address, data, line in read_records(path):
        if len(data) > 16 or address != expected or address + len(data) > 0xF000:
            raise ValueError("Faixa, continuidade ou tamanho de registro inválido")
        expected += len(data)
        lines.append(line)
    return [*lines, ":00000001FF"]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("porta", help="Porta serial conectada ao terminal do Hiraishin")
    parser.add_argument("hex", type=Path)
    parser.add_argument("--timeout", type=float, default=300)
    options = parser.parse_args()
    if os.name != "posix":
        parser.error("Este emissor usa termios. Use uma tty Linux.")
    import termios

    lines = records(options.hex)
    fd = os.open(options.porta, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    previous = None
    pending = bytearray()

    def write(data):
        while data:
            _, ready, _ = select.select([], [fd], [], options.timeout)
            if not ready:
                raise TimeoutError("Porta não aceita escrita")
            data = data[os.write(fd, data):]

    def until(token):
        end = time.monotonic() + options.timeout
        while token not in pending:
            left = end - time.monotonic()
            if left <= 0:
                raise TimeoutError(f"Sem resposta {token!r}")
            ready, _, _ = select.select([fd], [], [], left)
            if ready:
                block = os.read(fd, 4096)
                if not block:
                    raise ConnectionError("Porta fechada")
                pending.extend(block)
                print(block.decode("ascii", errors="replace"), end="", flush=True)
                if b"LOAD ERRO" in pending:
                    raise RuntimeError("SO rejeitou a carga")
        del pending[:pending.index(token) + len(token)]

    try:
        previous = termios.tcgetattr(fd)
        settings = termios.tcgetattr(fd)
        settings[:6] = [0, 0, termios.CLOCAL | termios.CREAD | termios.CS8,
                        0, termios.B9600, termios.B9600]
        settings[6][termios.VMIN] = settings[6][termios.VTIME] = 0
        termios.tcsetattr(fd, termios.TCSANOW, settings)
        print("Aguardando o prompt. Reinicie o Z80 se outro terminal já o consumiu.")
        until(b"H> ")
        write(b"LOAD\r")
        until(b"Espere +.\r\n")
        for line in lines[:-1]:
            write(line.encode("ascii") + b"\n")
            until(b"+")
        write(lines[-1].encode("ascii") + b"\n")
        until(b"LOAD OK")
        until(b"H> ")
        print("\nCarga concluída. Use RUN no terminal.")
    finally:
        try:
            if previous is not None:
                termios.tcsetattr(fd, termios.TCSANOW, previous)
        finally:
            os.close(fd)


if __name__ == "__main__":
    main()
