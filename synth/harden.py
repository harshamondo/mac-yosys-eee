# Harden the MAC, the CPU or AES with pyosys - completely redid this module and integrated both the MAC and CPU hardening logic
#
#   pyosys/.venv/bin/python synth/harden.py mac|cpu|aes [none|tmr|parity]     (default none)
#
#   tmr     three flip-flops and a voter
#   parity  one parity bit and checker per register and sets a parity error
#   none    no change
#
# Writes to build/<design>, the netlist <design>_<mode>.v, a graph of one bit or register

import sys
from pathlib import Path
from gate_helper_functions import load, run, find_module, to_gates, graph
from tmr import tmr
from parity import parity, error_signal

# catch no inputs
name = sys.argv[1] if len(sys.argv) > 1 else None
mode = sys.argv[2] if len(sys.argv) > 2 else "none"

# catch invalid inputs
if name not in ("mac", "cpu", "aes"):
    raise ValueError(f"design must be valid, not {name!r}")
if mode not in ("none", "tmr", "parity"):
    raise ValueError(f"mode must be none, tmr or parity, not {mode!r}")

#Design section - load the appropriate design based on the name
# MAC: every flip-flop in module mac (accumulate, process_counter, current_state, done)
if name == "mac":
    design = load([str(p) for p in sorted(Path("rtl/mac").glob("*.v"))], "mac_sram_top")
    module = find_module(design, "mac")
    regs = to_gates(design, module)                    # {register name: its flip-flops}
    bit_graph, parity_graph = "accumulate", "current_state"

# CPU: registers r0-r7 in the register file rf (r0 = bits 0-15 of registers, r1 = 16-31, ...)
elif name == "cpu":
    files = [str(p) for p in sorted(Path("rtl/cpu/src").glob("*.sv"))] + ["tb/cpu/rom.sv"]
    design = load(files, "cpu")
    module = find_module(design, "rf")
    bits = to_gates(design, module)["registers"]       # 128 flip-flops
    regs = {f"r{r}": bits[16 * r:16 * r + 16] for r in range(8)}
    bit_graph, parity_graph = "r0", "r0"

# AES: the registers marked (* tmr *) in aes_unit.v (state, round_key, round, busy)
elif name == "aes":
    design = load([str(p) for p in sorted(Path("rtl/aes").glob("*.v"))], "aes_unit")
    module = find_module(design, "aes_unit")
    regs = {reg: ffs for reg, ffs in to_gates(design, module).items()
            if module.wire(f"\\{reg}").get_bool_attribute("\\tmr")}
    bit_graph, parity_graph = "state", "round"

# Mode section - harden the registers picked above then graph one bit (none, tmr) or register (parity)
out = f"build/{name}/{name}_{mode}"
if mode == "tmr":
    for reg, ffs in regs.items():
        for b, ff in enumerate(ffs):
            tmr(module, ff, f"{reg}_{b}")
    graph(design, f"{bit_graph}_0", f"build/{name}/tmr_{bit_graph}_0")
elif mode == "parity":
    error_signal(module, [parity(module, ffs, reg) for reg, ffs in regs.items()])
    graph(design, parity_graph, f"build/{name}/parity_{parity_graph}")
else:
    module.rename(regs[bit_graph][0], f"\\{bit_graph}_0_ff0")
    graph(design, f"{bit_graph}_0", f"build/{name}/none_{bit_graph}_0")

run(design, "opt_clean")
run(design, "check -assert")
run(design, f"write_verilog -noattr {out}.v")
print(f"wrote {out}.v")
