import float8


cells = [0]*256


def read(address):
    return cells[address]


def write(address, value):
    cells[address] = value % 256


def is_hex(text):
    for harf in text:
        if harf not in "0123456789ABCDEFabcdef":
            return False
    return True


def load_line(line):
    parca = line.split(";")[0]
    temiz = parca.strip()
    if temiz == "":
        return
    if ":" not in temiz:
        return f"missing ':' in '{temiz}'"
    ikili = temiz.split(":")
    if len(ikili) != 2:
        return f"too many ':' in '{temiz}'"
    adres = ikili[0].strip()
    deger = ikili[1].strip()
    if not is_hex(deger):
        return f"invalid hex value '{temiz}'"
    if len(deger) not in (2, 4):
        return f"invalid value length '{temiz}'"
    if len(adres) != 2 or not is_hex(adres):
        return f"invalid address '{temiz}'"
    adres_sayi = int(adres, 16)
    if adres_sayi == 255 and len(deger) == 4:
        return f"value does not fit in memory '{temiz}'"
    if len(deger) == 2:
        write(adres_sayi, int(deger, 16))
    elif len(deger) == 4:
        write(adres_sayi, int(deger[0:2], 16))
        write(adres_sayi + 1, int(deger[2:4], 16))


def load_file(path):
    errors = []
    try:
        with open(path, encoding="utf-8") as f:
            for number, line in enumerate(f, 1):
                error = load_line(line)
                if error is not None:
                    errors.append(f"Line {number}: {error}")
    except OSError:
        return [f"cannot open file '{path}'"]
    except UnicodeDecodeError:
        return [f"cannot read file '{path}'"]
    return errors


def snapshot():
    return cells.copy()


def changed(old):
    result = []
    for address in range(256):
        if cells[address] != old[address]:
            result.append(address)
    return result


def op_load_mem(registers, r, address):
    registers[r] = read(address)


def op_load_const(registers, r, value):
    registers[r] = value


def op_store(registers, r, address):
    write(address, registers[r])


def op_load_ptr(registers, r, s):
    registers[r] = read(registers[s])


def op_store_ptr(registers, r, s):
    write(registers[s], registers[r])


def format_output(value, mode):
    if mode == 0:
        return format(value, "02X")
    elif mode == 1:
        if value >= 128:
            return str(value-256)
        return str(value)
    elif mode == 2:
        return chr(value)
    elif mode == 3:
        return str(float8.decode_float8(value))
    else:
        raise ValueError("Invalid Value")


def op_output(registers, r, mode):
    return format_output(registers[r], mode)
