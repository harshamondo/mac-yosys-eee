from gate_helper_functions import gate, new_bit, sig

def tmr(mod, ff, tag):
    # 1 ff is now 3, will retag the ffs too
    q = ff.getPort("\\Q").as_bit()

    # rename the original ff to a new name, so we can add two more copies
    mod.rename(ff, f"\\{tag}_ff0")

    # Create two more copies of the flip-flop and connect their outputs to new bits
    replicas = [ff, mod.addCell(f"\\{tag}_ff1", ff), mod.addCell(f"\\{tag}_ff2", ff)]

    # Create new bits for the outputs of the replicas
    a, b, c = (new_bit(mod, f"{tag}_q{i}") for i in range(3))

    # Connect each replica to its output bit
    for replica, out in zip(replicas, (a, b, c)):
        replica.setPort("\\Q", sig(out))
        replica.set_bool_attribute("\\keep", True)   # stop Yosys merging the copies

    # Add 3-way voter with c as a tiebreaker
    x = gate(mod, "Xor", f"{tag}_ab_differ", a, b)
    mod.addMuxGate(f"\\{tag}_vote", a, c, x, q)
