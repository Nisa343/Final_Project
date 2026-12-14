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

import memory #13.12.2026
import float8 #sudenaz.caliskan@istun.edu.tr



OUT_MODE_NAMES = {0: "hex", 1: "signed", 2: "char", 3: "float"}

TRACE_HEADER = f"  {'STEP':>4} {'PC':<2} {'IR':<4}  {'INSTRUCTION':<22} EFFECT"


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
        self.stop_reason = None

    def _to_signed8(self, val):
        val &= 0xFF
        return val - 256 if val >= 128 else val
        
    def _format_output(self, val, mode):
        if mode == 0:
            return f"{val:02X}"
        if mode == 1:
            return str(self._to_signed8(val))
        if mode == 2:
            return chr(val)
        if mode == 3:
            return str(float8.decode_float8(val))
        raise ValueError(f"geçersiz çıktı modu: {mode}")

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
            # Videodaki biçim: "OUT R2 as signed"
            mode = OUT_MODE_NAMES.get(d3, f"mode {d3:X}")
            return f"OUT R{d1:X} as {mode}"
        else:
            return "INVALID"

    def step(self):
        self.step_count += 1
        current_pc = self.pc
        self.current_pc = current_pc
        asm_text = "INVALID"
        change_info = ""
        stop_reason = None

        try:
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

            # 4. EXECUTE
            if opcode == 0x1:
                # 1RXY: Bellek[XY] -> R (Rol A modülü üzerinden)
                self.registers[d1] = memory.read(xy)
                self.registers[d1] &= 0xFF
                change_info = f"R{d1:X}={self.registers[d1]:02X}"

            elif opcode == 0x2:
                # 2RXY: Sabit XY -> R (Rol A modülü üzerinden)
                self.registers[d1] = xy
                self.registers[d1] &= 0xFF
                change_info = f"R{d1:X}={self.registers[d1]:02X}"

            elif opcode == 0x3:
                # 3RXY: R -> Bellek[XY] (Rol A modülü üzerinden)
                memory.write(xy, self.registers[d1])
                self.changed_memory.add(xy)
                change_info = f"[{xy:02X}]={self.registers[d1] & 0xFF:02X}"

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
                    result = float8.add_float8(self.registers[d2], self.registers[d3])[0] & 0xFF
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
                # C000 (veya Cxxx): Programı durdur. EFFECT sütunu boş kalır.
                self.pc = current_pc
                change_info = ""
                stop_reason = f"HALT at PC={current_pc:02X}"

            elif opcode == 0xD:
                # DR0S: Adresi S yazmacında olan hücredeki değeri R'ye yükle
                self.registers[d1] = memory.read(self.registers[d3])
                self.registers[d1] &= 0xFF
                change_info = f"R{d1:X}={self.registers[d1]:02X}"

            elif opcode == 0xE:
                # ER0S: R değerini adresi S yazmacında olan hücreye yaz
                target_addr = self.registers[d3] & 0xFF
                memory.write(target_addr, self.registers[d1])
                self.changed_memory.add(target_addr)
                change_info = f"[{target_addr:02X}]={self.registers[d1] & 0xFF:02X}"

            elif opcode == 0xF:
                # FR0X: R yazmacını X moduna göre yazdır
                out_str = self._format_output(self.registers[d1], d3)
                self.outputs.append(out_str)
                change_info = f"output: {out_str}"

            else:
                # Geçersiz işlem kodu (0xxx)
                self.pc = current_pc
                change_info = "INVALID"
                stop_reason = f"INVALID INSTRUCTION at PC={current_pc:02X}"

        except Exception:
            # Hiçbir hata simülatörü çökertmesin; adım izde yine görünür
            self.pc = current_pc
            change_info = "ERROR"
            stop_reason = f"ERROR at PC={current_pc:02X}"

        if self.trace:
            row = f"  {self.step_count:>4} {current_pc:02X} {self.ir:04X}  {asm_text:<22} {change_info}"
            self.trace_lines.append(row.rstrip())

        return stop_reason

    def run(self, max_steps=1000):
        reason = None
        while self.step_count < max_steps:
            reason = self.step()
            if reason is not None:
                break
        if reason is None:
            reason = f"STEP LIMIT REACHED at PC={self.pc:02X}"

        self.stop_reason = f"{reason} after {self.step_count} steps"
        return self.stop_reason

   

    def final_state_lines(self):
        """FINAL STATE altındaki 4 satır: durma nedeni, 16 yazmaç, değişen bellek."""
        regs = [f"R{i:X}={self.registers[i] & 0xFF:02X}" for i in range(16)]
        if self.changed_memory:
            cells = " ".join(
                f"[{addr:02X}]={memory.read(addr) & 0xFF:02X}"
                for addr in sorted(self.changed_memory)
            )
        else:
            cells = "none"
        return [
            f"  {self.stop_reason}",
            "  " + " ".join(regs[:8]),
            "  " + " ".join(regs[8:]),
            f"  Changed memory: {cells}",
        ]

    def report(self):
        """OUTPUT, (--trace varsa) TRACE ve FINAL STATE bölümlerini tek metin olarak döndürür."""
        lines = ["OUTPUT:"]
        lines += [f"  {out}" for out in self.outputs]
        if self.trace:
            lines.append("TRACE:")
            lines.append(TRACE_HEADER)
            lines += self.trace_lines
        lines.append("FINAL STATE:")
        lines += self.final_state_lines()
        return "\n".join(lines)


