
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
        return "iki nokta yok"
    ikili = temiz.split(":")
    if len(ikili) != 2:
        return "birden fazla iki nokta"
    adres = ikili[0].strip()
    deger = ikili[1].strip()
    if len(deger) not in (2, 4) or not is_hex(deger):
        return "değer geçersiz"
    if len(adres) != 2 or not is_hex(adres):
        return "adres geçersiz"
    adres_sayi = int(adres, 16)
    if adres_sayi == 255 and len(deger) == 4:
        return "değer belleğe sığmıyor"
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
                    errors.append(f"Satır {number}: {error}")
    except OSError:
        return ["Dosya açılamadı: " + path]
    except UnicodeDecodeError:
        return ["Dosya okunamadı: " + path]
    return errors


def snapshot():
    return cells.copy()


def changed(old):
    result = []
    for address in range(256):
        if cells[address] != old[address]:
            result.append(address)
    return result
