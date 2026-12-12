import memory


def format_output(value, mode):
    if mode == 0:
        return format(value, "02X")
    elif mode == 1:
        if value >= 128:
            return str(value-256)
        return str(value)
    elif mode == 2:
        return chr(value)


def op_load_mem(registers, r, address):
    registers[r] = memory.read(address)


def op_load_const(registers, r, value):
    registers[r] = value


def op_store(registers, r, address):
    memory.write(registers[r], address)


def op_load_ptr(registers, r, s):
    registers[r] = memory.read(registers[s])


def op_store_ptr(registers, r, s):
    memory.write(registers[s], registers[r])


def op_output(registers, r, mode):
    return format_output(registers[r], mode)
