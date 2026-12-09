from pathlib import Path
from pyosys import libyosys as ys


def main():
    print("Is it printing?")

    Path("counter.v").write_text("""
    module counter(input clk, input rst, output reg [2:0] q);
      always @(posedge clk)
        if (rst) q <= 4'd0;
        else     q <= q + 4'd1;
    endmodule
    """)

    design = ys.Design()
    run(design, "read_verilog counter.v", show=False)
    run(design, "hierarchy -top counter", show=False)
    run(design, "synth -top counter", show=False)
    top = design.top_module()

    print("Flops:")
    list_flops(top)

    # --- BEFORE ---------------------------------------------------------------
    run(design, "show -format dot -prefix before -viewer none counter", show=False) #Saves .dot
    
    ### CHANGE THIS to change which DFF gets TMR #######################
    ### Currently does all
    flops = [c for c in top.selected_cells() if is_ff(c)]   
    for ff in flops:
        tmr(top, ff)
    ####################################################################

    ys.run_pass("opt_clean", design)
    ys.run_pass("check", design)

    # --- AFTER ----------------------------------------------------------------
    run(design, "show -format dot -prefix after -viewer none counter", show=False) #Saves.dot
    ys.run_pass("write_verilog -noattr tmr_one.v", design)


def q_label(ff):
    """Return (wire_name, label) for a 1-bit flop, e.g. ('q', 'q[2]')."""
    bit = ff.getPort(("\Q")).as_bit()
    w = bit.wire
    if w is None:
        return None, None
    name = w.name.str().lstrip("\\")
    label = name if w.width == 1 else f"{name}[{bit.offset}]"
    return name, label

def list_flops(mod):
    """Print every flop with its register label so you can write patterns."""
    for ff in mod.selected_cells():
        if is_ff(ff):
            print("  ", q_label(ff)[1], "<-", ff.type.str())

def run(design, cmd, show=False):
    """Run a Yosys command with its output going only to _log.txt."""
    try:
        ys.run_pass(f"tee -q -o _log.txt {cmd}", design)
    except Exception:
        print(Path("_log.txt").read_text())   # show the log if the pass failed
        raise
    if show:
        print(Path("_log.txt").read_text())

def is_ff(cell):
    """True for gate-level flip-flop cells ($_DFF_P_, $_DFFE_PP_, ...)."""
    t = cell.type.str()
    return t.startswith("$_") and "DFF" in t

def count_ffs(mod):
    return sum(1 for c in mod.selected_cells() if is_ff(c))

def sanitize(text):
    return "".join(ch if (ch.isalnum() or ch == "_") else "_" for ch in text)

def add_voter(mod,tag,outputs:list,out):
    x = ys.SigSpec(mod.addWire((f"${tag}_x"),1)).as_bit()
    a, b, c = [ys.SigSpec(w).as_bit() for w in outputs]

    xor = mod.addXorGate(f"\\{tag}_xor", a, b, x)
    mux = mod.addMuxGate(f"\\{tag}_mux", a, c, x, out.as_bit())
    xor.set_bool_attribute(("\\keep"),True)
    mux.set_bool_attribute(("\\keep"),True)

def tmr(mod,ff):

    q = ff.getPort(("\\Q"))
    n = ff.name.str().split("$")[-1]        # "$auto$ff.cc:337:slice$12" -> "12"
    base = f"${n}" 
    tag = "tmr_" + sanitize(ff.name.str())

    #create replica outputs
    wires = []
    for i in range(0,3):
        wires.append(mod.addWire((f"${tag}_ff{i}"),1))

    replicas = [ff]
    for i in range(1,3):
        replicas.append(mod.addCell((f"\\{base}_{i}"),ff))

    for i in range(0,3):
        replicas[i].setPort(("\\Q"),ys.SigSpec(wires[i])) #Sets output wire for each TMR DFF
        replicas[i].set_bool_attribute(("\\keep"),True)

    add_voter(mod,base,wires,q) # creates the votes and makes its output q


if __name__ == "__main__":
    main()


