import sys
import memory


def main():
    args = sys.argv[1:]
    if len(args) == 0:
        print("Kullanım: python vole.py program.txt [--trace] [--start XY]")
        return
    path = args[0]
    trace = "--trace" in args
    start = 0
    if "--start" in args:
        i = args.index("--start")
        if i + 1 >= len(args):
            print("--start için bir adres gerekli")
            return
        value = args[i + 1]
        if len(value) != 2 or not memory.is_hex(value):
            print("--start geçersiz: " + value)
            return
        start = int(value, 16)
    errors = memory.load_file(path)
    if len(errors) > 0:
        for e in errors:
            print(e)
        return
    print("Yüklendi, trace:", trace, "start:", start)


def format_output(value, mode):
    if mode == 0:
        return format(value, "02X")
    elif mode == 1:
        if value >= 128:
            return str(value-256)
        return str(value)
    elif mode == 2:
        return chr(value)


if __name__ == "__main__":
    main()
