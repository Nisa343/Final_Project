import sys
import memory
import cpu


def print_final_state(message, registers, old):
    print("FINAL STATE:")
    print("  " + message)
    for start in (0, 8):
        parts = []
        for i in range(start, start + 8):
            parts.append(f"R{i:X}={registers[i]:02X}")
        print("  " + " ".join(parts))
    addresses = memory.changed(old)
    if len(addresses) == 0:
        print("  Changed memory: none")
    else:
        items = []
        for a in addresses:
            items.append(f"[{a:02X}]={memory.read(a):02X}")
        print("  Changed memory: " + " ".join(items))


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
        print("LOAD ERRORS:")
        for e in errors:
            print("  " + e)
        print(f"{len(errors)} error(s) found. Program not run.")
        return
    old = memory.snapshot()
    machine = cpu.CPU(start, trace)
    reason = machine.run()
    print("OUTPUT:")
    for line in machine.outputs:
        print("  " + line)
    if trace:
        print("TRACE:")
        print("  STEP PC IR    INSTRUCTION            EFFECT")
        for line in machine.trace_lines:
            print(line)
    message = reason
    print_final_state(message, machine.registers, old)


if __name__ == "__main__":
    main()
