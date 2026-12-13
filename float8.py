"""Vole 8 bit kayan nokta (Brookshear): [1 bit işaret][3 bit üs, excess-4][4 bit mantis]
Değer = (-1)^s * 0.mmmm * 2^(e-4).  Normalize: mantisin ilk biti 1.  Sıfır = 00000000.
"""

SIGN_MASK = 0b10000000
EXP_MASK = 0b01110000
MANT_MASK = 0b00001111
MANT_TOP_BIT = 0b1000


def decode_float8(bits: int) -> float:
    bits &= 0xFF
    if (bits & 0x7F) == 0:
        return 0.0
    sign = (bits >> 7) & 1
    exponent = ((bits >> 4) & 0b111) - 4
    mantissa = bits & MANT_MASK
    value = (mantissa / 16) * (2 ** exponent)
    return -value if sign else value


def _pack_float8(sign: int, exp: int, mant: int) -> int:
    if mant == 0:
        return 0
    while mant > 0 and (mant & MANT_TOP_BIT) == 0:
        mant = (mant << 1) & MANT_MASK
        exp -= 1
        if mant == 0:
            return 0
    if exp > 3:
        raise OverflowError("FLOAT OVERFLOW")
    if exp < -4:
        return 0
    stored_exp = exp + 4
    return ((sign & 1) << 7) | ((stored_exp & 0b111) << 4) | (mant & MANT_MASK)


def add_float8(a: int, b: int) -> tuple[int, bool]:
    """Bit düzeyinde iki 8 bitlik Float8 sayıyı toplar -> (sonuç_bits, taşma_oldu_mu)."""
    a &= 0xFF
    b &= 0xFF

    sign_a = (a & SIGN_MASK) >> 7
    sign_b = (b & SIGN_MASK) >> 7
    exp_a = ((a & EXP_MASK) >> 4) - 4
    exp_b = ((b & EXP_MASK) >> 4) - 4
    mant_a = a & MANT_MASK
    mant_b = b & MANT_MASK

    if mant_a == 0 and mant_b == 0:
        return 0, False
    if mant_a == 0:
        return _pack_float8(sign_b, exp_b, mant_b), False
    if mant_b == 0:
        return _pack_float8(sign_a, exp_a, mant_a), False

    # Üssü küçük olanın mantisini üs farkı kadar sağa kaydır (kesilen bitler düşer)
    if exp_a > exp_b:
        diff = exp_a - exp_b
        mant_b >>= diff
        exp = exp_a
    elif exp_b > exp_a:
        diff = exp_b - exp_a
        mant_a >>= diff
        exp = exp_b
    else:
        exp = exp_a

    if sign_a == sign_b:
        sign = sign_a
        mant = mant_a + mant_b
        # Toplam 5 bite taşarsa sağa kaydırıp üssü 1 artır
        if mant > MANT_MASK:
            mant >>= 1
            exp += 1
    else:
        if mant_a >= mant_b:
            sign = sign_a
            mant = mant_a - mant_b
        else:
            sign = sign_b
            mant = mant_b - mant_a

    if mant == 0:
        return 0, False

    packed = _pack_float8(sign, exp, mant)
    return packed, False
