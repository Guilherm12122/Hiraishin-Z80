"""Intel HEX de 16 bits, no subconjunto usado pelo Hiraishin."""

import re


def read_records(path):
    records = []
    eof = False
    for number, line in enumerate(path.read_text(encoding="ascii").splitlines(), 1):
        location = f"{path}:{number}"
        if eof or not re.fullmatch(r":(?:[0-9a-fA-F]{2}){5,}", line):
            raise ValueError(f"{location}: registro inválido")
        row = bytes.fromhex(line[1:])
        size, address, kind = row[0], int.from_bytes(row[1:3], "big"), row[3]
        if len(row) != size + 5 or sum(row) % 256:
            raise ValueError(f"{location}: tamanho ou checksum inválido")
        if kind == 0 and size and address + size <= 0x10000:
            records.append((address, row[4:-1], line.upper()))
        elif kind == 1 and size == address == 0:
            eof = True
        else:
            raise ValueError(f"{location}: tipo ou endereço incompatível")
    if not eof or not records:
        raise ValueError(f"{path}: EOF ausente ou imagem vazia")
    return records


def read_image(path):
    image = {}
    for start, data, _ in read_records(path):
        for address, value in enumerate(data, start):
            if address in image:
                raise ValueError(f"{path}: endereço duplicado {address:04X}h")
            image[address] = value
    return image


def write_image(path, image):
    def encode(address, kind, data):
        row = bytes((len(data),)) + address.to_bytes(2, "big") + bytes((kind,)) + data
        return ":" + (row + bytes((-sum(row) & 255,))).hex().upper()

    records = []
    start = last = None
    data = bytearray()
    for address in sorted(image):
        if data and (len(data) == 16 or address != last + 1):
            records.append(encode(start, 0, data))
            data.clear()
        if not data:
            start = address
        data.append(image[address])
        last = address
    if data:
        records.append(encode(start, 0, data))
    records.append(encode(0, 1, b""))
    path.write_text("\n".join(records) + "\n", encoding="ascii", newline="\n")
