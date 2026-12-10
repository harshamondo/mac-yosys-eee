# Parity functions for handling register parity checking
# Should cover register cases, needs gate_helper_functions.py for gate, new_bit, sig

from pyosys import libyosys as ys
from gate_helper_functions import gate, new_bit, sig


# Add a parity ff and checker for one register
def parity(mod, ffs, tag):
    # Parity of the next value (D) and of the value held now (Q) in one $reduce_xor cell
    # each XORs all of the register's bits together into a single bit since that describes the parity of the register's bits
    d_bits, q_bits = ys.SigSpec(), ys.SigSpec()
    for ff in ffs:
        d_bits.append(ff.getPort("\\D"))
        q_bits.append(ff.getPort("\\Q"))
    d_par, q_par = new_bit(mod, f"{tag}_d_parity"), new_bit(mod, f"{tag}_q_parity")

    # Add the $reduce_xor cells to compute the parity of D and Q
    mod.addReduceXor(f"\\{tag}_d_parity_gate", d_bits, sig(d_par))
    mod.addReduceXor(f"\\{tag}_q_parity_gate", q_bits, sig(q_par))

    # Store the new parity only when the data's parity changes
    p = new_bit(mod, f"{tag}_parity")
    changes = gate(mod, "Xor", f"{tag}_parity_changes", d_par, q_par)
    p_next = gate(mod, "Mux", f"{tag}_parity_next", p, d_par, changes)

    # Parity ff copy, with D = p_next and Q = p to hold the parity of the register's bits
    pff = mod.addCell(f"\\{tag}_parity_ff", ffs[0])
    pff.setPort("\\D", sig(p_next))
    pff.setPort("\\Q", sig(p))

    # Check stored parity vs parity of what the register holds now and return the error bit
    return gate(mod, "Xor", f"{tag}_parity_err", p, q_par)


# Add a wire parity_error that is 1 when any of the error bits is 1
# drives nothing, just for the wavefrom
def error_signal(mod, errs):
    # One $reduce_or cell ORs all the error bits together onto the new wire
    errors = ys.SigSpec()
    for err in errs:
        errors.append(sig(err))
    out = mod.addWire("\\parity_error", 1)
    out.set_bool_attribute("\\keep", True)   # nothing reads it, so without keep Yosys deletes all the parity logic
    mod.addReduceOr("\\parity_any", errors, ys.SigSpec(out))
