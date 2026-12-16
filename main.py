from float8 import add_float8, decode_float8


def main() -> int:
    print("===== VOLE FLOAT8 ADDITION =====")
    a = int(input("Enter first number (8 bit binary): "), 2)
    b = int(input("Enter second number (8 bit binary): "), 2)
    try:
        result, _ = add_float8(a, b)
    except OverflowError as exc:
        print(f"ERROR: {exc}")
        return 1

    print("\n--- RESULTS ---")
    print("First  (bits):", format(a, "08b"), "->", decode_float8(a))
    print("Second (bits):", format(b, "08b"), "->", decode_float8(b))
    print("Result (bits):", format(result, "08b"), "->", decode_float8(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
