from pathlib import Path
import subprocess
import sys


from float8 import add_float8

MANUAL_BIT_TESTS = [
    ("2.5 + 0.125 = 2.5 (kesme)", 0b01101010, 0b00101000, 0b01101010, None),
    ("farklı işaret negatif sonuç (-2.5 + 1.0 = -1.5)", 0b11101010, 0b01011000, 0b11011100, None),
    ("x + (-x) = 0", 0b01101010, 0b11101010, 0b00000000, None),
    ("overflow -> FLOAT OVERFLOW", 0b01111111, 0b01111000, None, "FLOAT OVERFLOW"),
    ("underflow -> 0", 0b00001001, 0b10001000, 0b00000000, None),
    ("0.5 + 1.0 = 1.5 (örnek 2)", 0b01001000, 0b01011000, 0b01011100, None),
    ("değişme: 0.125 + 2.5", 0b00101000, 0b01101010, 0b01101010, None),
    ("0 + x = x", 0b00000000, 0b01101010, 0b01101010, None),
    ("x + 0 = x", 0b01101010, 0b00000000, 0b01101010, None),
    ("0 + 0 = 0", 0b00000000, 0b00000000, 0b00000000, None),
    ("-0 + 0 = 0", 0b10000000, 0b00000000, 0b00000000, None),
    ("negatif + negatif (-0.5 + -1.0)", 0b11001000, 0b11011000, 0b11011100, None),
    ("mantis taşması 1.0 + 1.0 = 2.0", 0b01011000, 0b01011000, 0b01101000, None),
    ("4.0 + 2.0 = 6.0", 0b01111000, 0b01101000, 0b01111100, None),
    ("1.0 + (-2.5) = -1.5 (b büyük)", 0b01011000, 0b11101010, 0b11011100, None),
    ("1.5 - 1.0 = 0.5 (normalize)", 0b01011100, 0b11011000, 0b01001000, None),
    ("4.0 + 4.0 -> overflow", 0b01111000, 0b01111000, None, "FLOAT OVERFLOW"),
    ("-7.5 + -7.5 -> overflow", 0b11111111, 0b11111111, None, "FLOAT OVERFLOW"),
]


def run_bit_tests() -> tuple[int, int]:
    passed = 0
    for name, a, b, exp_bits, exp_err in MANUAL_BIT_TESTS:
        try:
            got, _ = add_float8(a, b)
            if exp_err is None and got == exp_bits:
                passed += 1
                print(f"[OK]   {name}: {got:08b}")
            else:
                print(f"[FAIL] {name}: got={got:08b} (exp={exp_bits}, err={exp_err})")
        except OverflowError as exc:
            if exp_err and exp_err in str(exc):
                passed += 1
                print(f"[OK]   {name}: {exc}")
            else:
                print(f"[FAIL] {name}: unexpected error {exc}")
    return passed, len(MANUAL_BIT_TESTS)


def run_vole_programs(tests_dir: Path = Path("tests"), vole_cli: Path = Path("vole.py")) -> tuple[int, int]:
    if not vole_cli.exists() or not tests_dir.exists():
        print("[INFO] vole.py veya tests/ dizini henüz mevcut değil; Vole dosya testleri atlandı.")
        return 0, 0

    passed = total = 0
    for prog in sorted(tests_dir.glob("*.txt")):
        exp_file = prog.with_suffix(".expected")
        if not exp_file.exists():
            continue
        total += 1
        expected = exp_file.read_text(encoding="utf-8").strip()

        args_file = prog.with_suffix(".args")
        extra = args_file.read_text(encoding="utf-8").split() if args_file.exists() else []

        proc = subprocess.run(
            [sys.executable, str(vole_cli), str(prog), *extra],
            capture_output=True,
            text=True,
            check=False,
        )
        actual = (proc.stdout + ("\n" + proc.stderr if proc.stderr else "")).strip()
        if actual == expected:
            passed += 1
            print(f"[OK]   {prog.name}")
        else:
            print(f"[FAIL] {prog.name}\n  beklenen: {expected!r}\n  gelen   : {actual!r}")
    return passed, total


def main() -> int:
    p1, t1 = run_bit_tests()
    p2, t2 = run_vole_programs()
    print(f"\nToplam geçen: {p1 + p2}/{t1 + t2}")
    return 0 if (p1 + p2) == (t1 + t2) else 1


if __name__ == "__main__":
    raise SystemExit(main())
