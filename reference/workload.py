"""
===============================================================================
 workload.py -- WHAT the design computes (inputs, timing constants, golden model)
===============================================================================

This is the only file you need to edit to try a different workload.

It holds:
  * WEIGHTS / ACTIVATIONS : the 4x4 matrix and 4-element vector fed to the DUT.
  * Timing constants      : which cycle the output must appear in, which cycles
                            are fault-injection candidates, and how long to keep
                            watching after the output.
  * pack_bytes()          : turns 4 signed numbers into the 32-bit bus value
                            the RTL expects.
  * reference_output()    : a pure-Python model of the layer. The testbench
                            compares the RTL against it ("golden" result).

The layer computes, for each output neuron i:
    output[i] = relu6( sum_j WEIGHTS[i][j] * ACTIVATIONS[j] )
with relu6(x) = min(max(x, 0), 6).
===============================================================================
"""

import os

# -----------------------------------------------------------------------------
# Workload (signed 8-bit values: -128 .. 127)
# -----------------------------------------------------------------------------
# WEIGHTS[row][col]: row i produces output neuron i.
# Select a workload with `make WORKLOAD=one` (default) or `make WORKLOAD=two`.
WORKLOADS = {
    "one": (
        [[4, 5, -2, 11], [-9, 6, 4, -5], [20, -3, 4, 10], [-6, -10, 1, -2]],
        [3, -2, 5, 1],
    ),
    "two": (
        [[4, 5, -2, 11], [-9, 6, -4, -5], [20, -3, 4, 10], [-3, -10, 2, -2]],
        [3, 0, 5, 0],
    ),
}
WORKLOAD = os.getenv("WORKLOAD", "one")
if WORKLOAD not in WORKLOADS:
    raise ValueError(f"WORKLOAD must be one of {sorted(WORKLOADS)}, got {WORKLOAD!r}")
WEIGHTS, ACTIVATIONS = WORKLOADS[WORKLOAD]

# -----------------------------------------------------------------------------
# Timing constants (cycle k = clock period that ends with rising edge k)
# -----------------------------------------------------------------------------
# Cycles 1-4 Load, 5 Idle/capture, 6-9 Compute, 10 output valid (hold).
OUTPUT_CYCLE = 10                              # output_valid_o must be high here
INJECTION_CYCLES = range(1, OUTPUT_CYCLE + 1)  # one fault per trial, in cycle 1..10
EXTRA_CYCLES = 4                               # cycles 11-14: watch for late/extra valid


def pack_bytes(values):
    """Pack 4 signed 8-bit ints into one 32-bit bus word.

    Element 0 goes in bits [7:0], element 1 in [15:8], and so on, which matches
    weight_i / activation_i in the RTL. Negative numbers are stored as 8-bit
    two's complement (value & 0xFF), e.g. -2 -> 0xFE.
    """
    if len(values) != 4 or any(not -128 <= value <= 127 for value in values):
        raise ValueError("Provide exactly four signed 8-bit integers")
    return sum((value & 0xFF) << (8 * index) for index, value in enumerate(values))


def reference_output(weights, activations):
    """Golden model: return the 4 expected outputs as a tuple.

    For each weight row: dot product with the activations, then ReLU6.
    The pack_bytes() calls are only there to validate the input ranges.
    """
    if len(weights) != 4:
        raise ValueError("Provide four weight rows")
    pack_bytes(activations)
    for row in weights:
        pack_bytes(row)
    return tuple(max(0, min(6, sum(w * a for w, a in zip(row, activations))))
                 for row in weights)
