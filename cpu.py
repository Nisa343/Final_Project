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

import memory
import float8


class CPU:
    def __init__(self, start_pc=0x00, trace=False):
        self.registers = [0] * 16          
        self.pc = start_pc & 0xFF  
        self.current_pc = self.pc        
        self.ir = 0                       
        self.trace = trace
        self.step_count = 0
        self.trace_lines = []             
        self.outputs = []                 
        self.changed_memory = set()   

    def _to_signed8(self, val):
        
        val &= 0xFF
        return val - 256 if val >= 128 else val

    def disassemble(self, ir):
        """2 baytlık IR değerini okunabilir komut metnine çevirir."""
        opcode = (ir >> 12) & 0xF
        d1 = (ir >> 8) & 0xF
        d2 = (ir >> 4) & 0xF
        d3 = ir & 0xF
        xy = ir & 0xFF

        if opcode == 0x1:
            return f"LOAD R{d1:X} <- [{xy:02X}]"
        elif opcode == 0x2:
            return f"LOAD R{d1:X} <- {xy:02X}"
        elif opcode == 0x3:
            return f"STORE [{xy:02X}] <- R{d1:X}"
        elif opcode == 0x4:
            return f"MOVE R{d3:X} <- R{d2:X}"
        elif opcode == 0x5:
            return f"ADD R{d1:X} <- R{d2:X} + R{d3:X}"
        elif opcode == 0x6:
            return f"ADDF R{d1:X} <- R{d2:X} + R{d3:X}"
        elif opcode == 0x7:
            return f"OR R{d1:X} <- R{d2:X} | R{d3:X}"
        elif opcode == 0x8:
            return f"AND R{d1:X} <- R{d2:X} & R{d3:X}"
        elif opcode == 0x9:
            return f"XOR R{d1:X} <- R{d2:X} ^ R{d3:X}"
        elif opcode == 0xA:
            return f"ROTATE R{d1:X} >> {d3:X}"
        elif opcode == 0xB:
            return f"JUMP {xy:02X} if R{d1:X} == R0"
        elif opcode == 0xC:
            return "HALT"
        elif opcode == 0xD:
            return f"LOADI R{d1:X} <- [R{d3:X}]"
        elif opcode == 0xE:
            return f"STOREI [R{d3:X}] <- R{d1:X}"
        elif opcode == 0xF:
            return f"OUT R{d1:X} (mode {d3:X})"
        else:
            return "INVALID"

    def step(self):
        self.step_count += 1
        current_pc = self.pc
        self.current_pc = current_pc

        # 1. FETCH: PC ve PC+1 baytlarını bellekten oku ve IR'ye yaz
        high_byte = memory.read(current_pc) & 0xFF
        low_byte = memory.read((current_pc + 1) & 0xFF) & 0xFF
        self.ir = (high_byte << 8) | low_byte

        # 2. PC GÜNCELLEME: 2 artır ve 1 bayta maskele (FE -> 00 sarmalaması)
        self.pc = (current_pc + 2) & 0xFF

        # 3. DECODE: İşlem kodu ve işlenen basamaklarını ayıkla
        opcode = (self.ir >> 12) & 0xF
        d1 = (self.ir >> 8) & 0xF
        d2 = (self.ir >> 4) & 0xF
        d3 = self.ir & 0xF
        xy = self.ir & 0xFF

        asm_text = self.disassemble(self.ir)
        change_info = ""
        stop_reason = None

        
        if opcode == 0x1:
            # 1RXY: Bellek[XY] -> R (Rol A modülü üzerinden)
            memory.op_load_mem(self.registers, d1, xy)
            self.registers[d1] &= 0xFF
            change_info = f"R{d1:X}={self.registers[d1]:02X}"

        elif opcode == 0x2:
            # 2RXY: Sabit XY -> R (Rol A modülü üzerinden)
            memory.op_load_const(self.registers, d1, xy)
            self.registers[d1] &= 0xFF
            change_info = f"R{d1:X}={self.registers[d1]:02X}"

        elif opcode == 0x3:
            # 3RXY: R -> Bellek[XY] (Rol A modülü üzerinden)
            memory.op_store(self.registers, d1, xy)
            self.changed_memory.add(xy)
            change_info = f"[{xy:02X}]={self.registers[d1]:02X}"

        elif opcode == 0x4:
            # 40RS: R yazmacını S yazmacına kopyala (d2=R, d3=S)
            self.registers[d3] = self.registers[d2] & 0xFF
            change_info = f"R{d3:X}={self.registers[d3]:02X}"

        elif opcode == 0x5:
            # 5RST: S + T ikiye tümleyen toplamı -> R
            s_signed = self._to_signed8(self.registers[d2])
            t_signed = self._to_signed8(self.registers[d3])
            raw_sum = s_signed + t_signed
            result = (self.registers[d2] + self.registers[d3]) & 0xFF
            self.registers[d1] = result

            overflow = raw_sum < -128 or raw_sum > 127
            change_info = f"R{d1:X}={result:02X}" + (" (OVERFLOW)" if overflow else "")

        elif opcode == 0x6:
            # 6RST: S + T 8-bit kayan noktalı toplamı -> R (Rol C modülü)
            try:
                result = float8.add(self.registers[d2], self.registers[d3]) & 0xFF
                self.registers[d1] = result
                change_info = f"R{d1:X}={result:02X}"
            except OverflowError:
                self.pc = current_pc
                change_info = "FLOAT OVERFLOW"
                stop_reason = f"FLOAT OVERFLOW at PC={current_pc:02X}"

        elif opcode == 0x7:
            # 7RST: S OR T -> R
            self.registers[d1] = (self.registers[d2] | self.registers[d3]) & 0xFF
            change_info = f"R{d1:X}={self.registers[d1]:02X}"

        elif opcode == 0x8:
            # 8RST: S AND T -> R
            self.registers[d1] = (self.registers[d2] & self.registers[d3]) & 0xFF
            change_info = f"R{d1:X}={self.registers[d1]:02X}"

        elif opcode == 0x9:
            # 9RST: S XOR T -> R
            self.registers[d1] = (self.registers[d2] ^ self.registers[d3]) & 0xFF
            change_info = f"R{d1:X}={self.registers[d1]:02X}"

        elif opcode == 0xA:
            # AR0X: R yazmacını X kez 1 bit sağa döndür
            rot = d3 % 8
            val = self.registers[d1] & 0xFF
            self.registers[d1] = ((val >> rot) | (val << (8 - rot))) & 0xFF
            change_info = f"R{d1:X}={self.registers[d1]:02X}"

        elif opcode == 0xB:
            # BRXY: R == R0 ise XY adresine atla
            if self.registers[d1] == self.registers[0]:
                self.pc = xy
                change_info = f"PC={self.pc:02X}"
            else:
                change_info = "no jump"

        elif opcode == 0xC:
            # C000 (veya Cxxx): Programı durdur
            self.pc = current_pc
            change_info = "HALT"
            stop_reason = f"HALT at PC={current_pc:02X}"

        elif opcode == 0xD:
            # DR0S: Adresi S yazmacında olan hücredeki değeri R'ye yükle
            memory.op_load_ptr(self.registers, d1, d3)
            self.registers[d1] &= 0xFF
            change_info = f"R{d1:X}={self.registers[d1]:02X}"

        elif opcode == 0xE:
            # ER0S: R değerini adresi S yazmacında olan hücreye yaz
            target_addr = self.registers[d3] & 0xFF
            memory.op_store_ptr(self.registers, d1, d3)
            self.changed_memory.add(target_addr)
            change_info = f"[{target_addr:02X}]={self.registers[d1]:02X}"

        elif opcode == 0xF:
            # FR0X: R yazmacını X moduna göre yazdır
            out_str = memory.op_output(self.registers, d1, d3)
            self.outputs.append(str(out_str))
            change_info = f"OUT='{out_str}'"

        else:
            # Geçersiz işlem kodu (0xxx)
            self.pc = current_pc
            change_info = "INVALID"
            stop_reason = f"INVALID INSTRUCTION at PC={current_pc:02X}"

        if self.trace:
            self.trace_lines.append(
                f"{self.step_count}: PC={current_pc:02X} IR={self.ir:04X} {asm_text} | {change_info}"
            )

        return stop_reason

    def run(self, max_steps=1000):
        """Programı HALT, hata veya 1000. adım sınırına kadar çalıştırır."""
        while self.step_count < max_steps:
            try:
                stop_reason = self.step()
            except Exception:
                self.pc = self.current_pc
                return f"ERROR at PC={self.current_pc:02X}"
            if stop_reason is not None:
                return stop_reason

        return f"STEP LIMIT REACHED at PC={self.pc:02X}"
