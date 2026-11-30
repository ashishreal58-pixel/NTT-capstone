import sys

COMP = {
    "0": "101010", "1": "111111", "-1": "111010", "D": "001100",
    "A": "110000", "!D": "001101", "!A": "110001", "-D": "001111",
    "-A": "110011", "D+1": "011111", "A+1": "110111", "D-1": "001110",
    "A-1": "110010", "D+A": "000010", "A+D": "000010",
    "D-A": "010011", "A-D": "000111",
    "D&A": "000000", "A&D": "000000", "D|A": "010101", "A|D": "010101",
}
JUMP = {"": "000", "JGT": "001", "JEQ": "010", "JGE": "011",
        "JLT": "100", "JNE": "101", "JLE": "110", "JMP": "111"}

SYMBOLS = {"SP": 0, "LCL": 1, "ARG": 2, "THIS": 3, "THAT": 4,
           "SCREEN": 16384, "KBD": 24576}
for i in range(16):
    SYMBOLS[f"R{i}"] = i


def clean(line):
    return line.split("//")[0].replace(" ", "").replace("\t", "").strip()


def dest_bits(d):
    if d == "":
        return "000"
    if any(c not in "ADM" for c in d) or len(set(d)) != len(d):
        return None
    return ("1" if "A" in d else "0") + ("1" if "D" in d else "0") + ("1" if "M" in d else "0")


def comp_bits(c):
    a = "0"
    if "M" in c:
        a = "1"
        c = c.replace("M", "A")
    if c not in COMP:
        return None
    return a + COMP[c]


def assemble(path):
    try:
        with open(path) as f:
            lines = f.read().splitlines()
    except OSError as e:
        print(f"Cannot open file: {e}")
        return

    # ---------- Pass 1: labels (K mod 3 = 2 -> warn on duplicate label) ----------
    labels = {}
    rom = 0
    for n, raw in enumerate(lines, 1):
        line = clean(raw)
        if not line:
            continue
        if line.startswith("(") and line.endswith(")"):
            name = line[1:-1]
            if name in labels:
                print(f"Warning: Line {n}: label ({name}) defined twice "
                      f"(first at ROM {labels[name]}); keeping the first one")
            else:
                labels[name] = rom
        else:
            rom += 1
    SYMBOLS.update(labels)

    # ---------- Pass 2: translate ----------
    out, errors, next_var = [], 0, 16
    for n, raw in enumerate(lines, 1):
        line = clean(raw)
        if not line or line.startswith("("):
            continue
        if line.startswith("@"):
            sym = line[1:]
            if sym.isdigit():
                val = int(sym)
            else:
                if sym not in SYMBOLS:
                    SYMBOLS[sym] = next_var
                    next_var += 1
                val = SYMBOLS[sym]
            out.append(format(val, "016b"))
        else:
            dest, rest = "", line
            if "=" in line:
                dest, rest = line.split("=", 1)
            comp, jump = rest, ""
            if ";" in rest:
                comp, jump = rest.split(";", 1)
            d, c = dest_bits(dest), comp_bits(comp)
            if d is None or c is None or jump not in JUMP:
                print(f"Line {n}: invalid instruction")
                errors += 1
                continue
            out.append("111" + c + d + JUMP[jump])

    if errors:
        print(f"{errors} error(s) found. No .hack file was written.")
        return
    outpath = path.rsplit(".", 1)[0] + ".hack"
    with open(outpath, "w") as f:
        f.write("\n".join(out) + "\n")
    print(f"Wrote {len(out)} instructions to {outpath}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python assembler.py File.asm")
    else:
        assemble(sys.argv[1])
