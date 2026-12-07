"""
===============================================================================
 driver.py -- HOW the DUT is driven (clock, reset, one full transaction)
===============================================================================

This file plays the role of the "outside world" around fc_layer: it toggles
the clock, applies reset, drives the input buses, and records what appears on
the outputs. It knows nothing about AVF statistics; it just runs one
transaction and reports what it saw.

Call chain for one transaction (run_transaction):

    reset()                         2 clocks with rst_ni = 0 (not counted)
    load_weights()     cycles 1-4   weight_valid_i = 1, one row per cycle
    send_activations() cycle  5     activation_valid_i = 1
    step(6 .. 14)      cycles 6-14  compute (6-9), output (10), watch (11-14)

Every cycle goes through step() -> clock_cycle(). If a fault is scheduled for
that cycle, clock_cycle() flips the bit before the rising edge.

Timing inside one 10 ns clock_cycle():

    t = 0 ns   cycle starts (clk is low, inputs already driven)
    t = 1 ns   inject the fault (if any) via fault_injection.flip_bit()
    t = 2 ns   sample output_valid_o / output_o
    t = 5 ns   clk rises  -> rising edge k ends cycle k (registers update)
    t = 10 ns  clk falls  -> return; caller may change inputs for next cycle
===============================================================================
"""

from cocotb.triggers import Timer

from fault_injection import flip_bit
from workload import EXTRA_CYCLES, OUTPUT_CYCLE, pack_bytes


# -----------------------------------------------------------------------------
# One clock cycle
# -----------------------------------------------------------------------------
async def clock_cycle(dut, fault=None):
    """One clock period, ending with its rising edge: inject, sample, then clock.

    Returns (valid, outputs, unknown, injection):
      valid     : value of output_valid_o in this cycle (0/1, None if X/Z)
      outputs   : tuple of the 4 output bytes if valid, else None
      unknown   : True if valid/outputs contained X or Z
      injection : {"before", "after"} register values if a fault was injected
    """
    await Timer(1, unit="ns")
    injection = await flip_bit(dut, fault) if fault else None
    # Wait so we sample at the same time (t = 2 ns) with or without a fault
    # (flip_bit itself takes 1 ps).
    await Timer(999 if fault else 1000, unit="ps")
    try:
        valid = int(dut.output_valid_o.value)
        word = int(dut.output_o.value) if valid else None
        # Unpack output_o[3:0][7:0] into 4 bytes: output i = bits [8i+7:8i].
        outputs = tuple((word >> (8 * i)) & 0xFF for i in range(4)) if valid else None
        unknown = False
    except ValueError:
        # int() raises ValueError if the signal contains X or Z.
        valid, outputs, unknown = None, None, True
    await Timer(3, unit="ns")
    dut.clk_ci.value = 1          # rising edge: this ends the cycle
    await Timer(5, unit="ns")
    dut.clk_ci.value = 0
    return valid, outputs, unknown, injection


# -----------------------------------------------------------------------------
# Reset
# -----------------------------------------------------------------------------
async def reset(dut):
    """Hold rst_ni low for 2 clocks with all inputs at 0, then release it.

    While rst_ni = 0 every register in fc_layer is 0 (asynchronous reset).
    These clocks are not counted as cycles and are never injection targets.
    """
    dut.clk_ci.value = 0
    dut.rst_ni.value = 0
    dut.weight_valid_i.value = 0
    dut.weight_i.value = 0
    dut.activation_valid_i.value = 0
    dut.activation_i.value = 0
    await Timer(2, unit="ns")
    await clock_cycle(dut)
    await clock_cycle(dut)
    dut.rst_ni.value = 1
    await Timer(1, unit="ns")


# -----------------------------------------------------------------------------
# Input phases
# -----------------------------------------------------------------------------
async def load_weights(dut, weights, step):
    """Cycles 1-4: present one weight row per cycle with weight_valid_i = 1.

    The RTL writes row k into weight_q[count_q] on rising edge k+1.
    """
    dut.weight_valid_i.value = 1
    for cycle, row in enumerate(weights, start=1):
        dut.weight_i.value = pack_bytes(row)
        await step(cycle)
    dut.weight_valid_i.value = 0


async def send_activations(dut, activations, step):
    """Cycle 5: present the activation vector with activation_valid_i = 1.

    The FSM is in Idle and captures it into activation_q on rising edge 5.
    """
    dut.activation_i.value = pack_bytes(activations)
    dut.activation_valid_i.value = 1
    await step(5)
    dut.activation_valid_i.value = 0


# -----------------------------------------------------------------------------
# One complete transaction
# -----------------------------------------------------------------------------
async def run_transaction(dut, weights, activations, fault=None):
    """Reset, then run cycles 1..14 once. Inject `fault` if one is given.

    Returns an observation dict that fault_injection.classify() understands:
      "frames"    : list of {"cycle", "outputs"} for every cycle where
                    output_valid_o was 1 (golden run: exactly one, in cycle 10)
      "unknown"   : True if any sampled output was X/Z
      "injection" : {"before", "after"} values of the flipped register
    """
    await reset(dut)
    observation = {"frames": [], "unknown": False, "injection": None}

    async def step(cycle):
        """Run one numbered cycle, inject if this is the fault's cycle, and log outputs."""
        active_fault = fault if fault and fault.cycle == cycle else None
        valid, outputs, unknown, injection = await clock_cycle(dut, active_fault)
        observation["unknown"] |= unknown
        if injection is not None:
            observation["injection"] = injection
        if valid:
            observation["frames"].append({"cycle": cycle, "outputs": outputs})

    await load_weights(dut, weights, step)                       # cycles 1-4
    await send_activations(dut, activations, step)               # cycle 5
    for cycle in range(6, OUTPUT_CYCLE + EXTRA_CYCLES + 1):      # cycles 6-14
        await step(cycle)
    if fault and observation["injection"] is None:
        raise RuntimeError(f"Fault cycle was never reached: {fault}")
    return observation
