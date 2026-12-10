from pathlib import Path
from pyosys import libyosys as ys

# Run a Yosys command. Its output, and the error if it fails, goes to build/harden_log.txt
def run(design, cmd):
    ys.run_pass(f"tee -q -o build/harden_log.txt {cmd}", design)

# Read the Verilog and turn always blocks into ffs
def load(files, top):
    Path("build").mkdir(exist_ok=True)
    design = ys.Design()
    includes = " ".join(f"-I {Path(f).parent}" for f in files)
    run(design, f"read_verilog -sv {includes} {' '.join(files)}")
    run(design, f"hierarchy -top {top}")
    run(design, "setattr -unset always_comb p:*")   # a latch in always_comb would stop Yosys
    run(design, "proc")
    run(design, "opt_dff")
    return design

# Module by its plain name ("mac" also finds "$paramod\mac\num=...")
def find_module(design, name):
    return next(m for m in design.selected_modules() if m.name.str().split("\\")[1] == name)

# Split a module into 1 bit gates and return {register name: [its flip-flops, bit 0 first]}
def to_gates(design, module):
    module.set_bool_attribute("\\harden", True)
    run(design, "simplemap A:harden")
    regs = {}
    for cell in module.selected_cells():
        if "DFF" in cell.type.str():
            q = cell.getPort("\\Q").as_bit()
            regs.setdefault(q.wire.name.str()[1:], {})[q.offset] = cell

    return {name: [bits[b] for b in sorted(bits)] for name, bits in sorted(regs.items())}

# Create a new 1-bit wire
def new_bit(module, name):
    return ys.SigSpec(module.addWire(f"\\{name}", 1)).as_bit()

# A bit as a signal, for connecting to a port
def sig(bit):
    return ys.SigSpec(bit, 1)

# New 1-bit gate or any type and returns output called name
def gate(module, kind, name, *inputs):
    out = new_bit(module, name)
    getattr(module, f"add{kind}Gate")(f"\\{name}_gate", *inputs, out)   # cells need their own name
    return out

# Draw everything named tag_* and what drives it to path.svg - for visualization
def graph(design, tag, path):
    run(design, f"show -format svg -viewer none -prefix {path} */{tag}_* %ci1")
