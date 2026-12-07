"""
===============================================================================
 fault_injection.py -- WHERE faults go, HOW a bit is flipped, WHAT the outcome is
===============================================================================

Statistical fault injection (SFI) models a single-event upset (SEU): one
stored bit in one register flips for one moment. We then let the design keep
running and check whether the flip is visible at the outputs.

This file holds:
  * REGISTER_WIDTHS : every register (flip-flop) that may be targeted.
  * Fault           : one experiment = (register, bit, cycle).
  * get_register()  : find a register inside the DUT by name.
  * selected_bits() : expand TARGET_REG / TARGET_BIT into a list of bits.
  * flip_bit()      : actually flip the bit in the running simulation.
  * classify()      : label the outcome masked / sdc / protocol_error /
                      timeout / unknown.

Only registers (_q signals) are targets. Combinational signals such as `dot`
and `relu6` are recomputed every cycle, so an SEU there would not persist.
===============================================================================
"""

from dataclasses import dataclass

from cocotb.handle import Deposit
from cocotb.triggers import Timer


# -----------------------------------------------------------------------------
# Injection targets: register name (inside fc_layer) -> width in bits
# -----------------------------------------------------------------------------
REGISTER_WIDTHS = {
    # Control
    "state_q": 2,           # FSM state: Load=0, Idle=1, Compute=2
    "count_q": 2,           # row index during Load and Compute
    # Datapath
    "weight_q": 128,        # 4 rows x 4 cols x 8 bits; [r][c] = bits 32r+8c ..
    "activation_q": 32,     # 4 x 8 bits; element j = bits 8j .. 8j+7
    "output_q": 32,         # 4 x 8 bits; output i = bits 8i .. 8i+7
    "output_valid_q": 1,    # drives output_valid_o
}


@dataclass(frozen=True)
class Fault:
    """One fault-injection experiment: flip `bit` of `register` in `cycle`."""
    register: str
    bit: int
    cycle: int


# -----------------------------------------------------------------------------
# Target selection
# -----------------------------------------------------------------------------
def get_register(dut, name):
    """Return the cocotb handle for `name`, e.g. "weight_q" -> dut.weight_q.

    Dotted names ("sub.reg") also work if the design ever has hierarchy.
    """
    handle = dut
    for part in name.split("."):
        handle = getattr(handle, part)
    return handle


def selected_bits(register_name, bit_name):
    """Yield (register, bit) pairs for the campaign.

    register_name : a key of REGISTER_WIDTHS, or "all"
    bit_name      : a bit index as a string, or "all"
    Example: ("output_q", "all") yields ("output_q", 0) .. ("output_q", 31).
    """
    names = list(REGISTER_WIDTHS) if register_name == "all" else [register_name]
    for name in names:
        if name not in REGISTER_WIDTHS:
            raise ValueError(f"Unknown register: {name}. See REGISTER_WIDTHS.")
        width = REGISTER_WIDTHS[name]
        bits = range(width) if bit_name == "all" else [int(bit_name)]
        for bit in bits:
            if not 0 <= bit < width:
                raise ValueError(f"{name}: bit must be between 0 and {width - 1}")
            yield name, bit


# -----------------------------------------------------------------------------
# The bit flip (the "SEU")
# -----------------------------------------------------------------------------
async def flip_bit(dut, fault):
    """Flip one bit of a register in the running simulation.

    Steps: read the current value, XOR it with (1 << bit), and write it back
    with Deposit. Deposit sets the value once; the RTL can overwrite it at the
    next clock edge, just like a real upset. (Force would hold it forever.)
    Then read it back to confirm the flip happened.

    Returns {"before": old_value, "after": new_value}; these go into trials.csv.
    """
    register = get_register(dut, fault.register)
    # Enum registers (state_q) have no len() in cocotb; their value is a plain int.
    if hasattr(register, "__len__") and len(register) != REGISTER_WIDTHS[fault.register]:
        raise RuntimeError(f"Unexpected register width: {fault.register}")
    before = int(register.value)
    after = before ^ (1 << fault.bit)
    register.value = Deposit(after)
    await Timer(1, unit="ps")            # let the simulator apply the write
    if int(register.value) != after:
        raise RuntimeError(f"Injection did not take effect: {fault}")
    return {"before": before, "after": after}


# -----------------------------------------------------------------------------
# Outcome classification
# -----------------------------------------------------------------------------
def classify(observation, expected, expected_cycle):
    """Label one trial from what driver.run_transaction() observed.

    Checked in this order (first match wins):
      unknown        : outputs contained X/Z
      timeout        : output_valid_o never went high
      protocol_error : valid came in the wrong cycle, or more than once
      sdc            : valid once, on time, but the outputs are wrong
                       (Silent Data Corruption, the case AVF counts)
      masked         : valid once, on time, with correct outputs (no effect)
    """
    if observation["unknown"]:
        return "unknown"
    frames = observation["frames"]
    if not frames:
        return "timeout"
    if len(frames) != 1 or frames[0]["cycle"] != expected_cycle:
        return "protocol_error"
    return "masked" if tuple(frames[0]["outputs"]) == tuple(expected) else "sdc"
