"""
===============================================================================
 test_fc.py -- the cocotb test: golden run + fault-injection campaign + results
===============================================================================

This is the entry point cocotb runs (COCOTB_TEST_MODULES = test_fc in the
Makefile). It connects the other three files:

    workload.py         what to compute and the expected answer
    driver.py           how to run one transaction on the DUT
    fault_injection.py  which bits to flip, and how to label the outcome

Flow of fault_campaign():
  1. Golden run    : run once with no fault; it must match reference_output()
                     and finish in OUTPUT_CYCLE, otherwise the test fails.
  2. Target list   : read TARGET_REG / TARGET_BIT from the environment
                     (set via `make TARGET_REG=... TARGET_BIT=...`).
                     TARGET_REG=none stops here (used by `make waves`).
  3. Campaign      : for every selected bit and every injection cycle, reset,
                     run one full transaction with that fault, and classify it.
  4. Results       : write one row per trial to trials.csv, and per-bit plus
                     overall counts to summary.json.

SDC_AVF   = sdc / runs                (trials that silently corrupted the output)
TOTAL_AVF = (runs - masked) / runs    (every non-masked trial, incl. timeouts/protocol errors)
===============================================================================
"""

import csv
import json
import os
from collections import Counter
from pathlib import Path

import cocotb

from driver import run_transaction
from fault_injection import Fault, classify, get_register, selected_bits
from workload import ACTIVATIONS, INJECTION_CYCLES, OUTPUT_CYCLE, WEIGHTS, reference_output


@cocotb.test()
async def fault_campaign(dut):
    """Golden run, then inject every selected (register, bit, cycle) once."""

    # -------------------------------------------------------------------------
    # 1. Golden (fault-free) run: proves the design and testbench are correct
    # -------------------------------------------------------------------------
    expected = reference_output(WEIGHTS, ACTIVATIONS)
    golden = await run_transaction(dut, WEIGHTS, ACTIVATIONS)
    assert classify(golden, expected, OUTPUT_CYCLE) == "masked", golden
    dut._log.info("Golden output: %s at cycle %d", expected, OUTPUT_CYCLE)

    # -------------------------------------------------------------------------
    # 2. Which bits to inject (from `make TARGET_REG=... TARGET_BIT=...`)
    # -------------------------------------------------------------------------
    register_name = os.getenv("TARGET_REG", "output_q")
    if register_name == "none":
        return                                  # clean run only (make waves)
    bit_name = os.getenv("TARGET_BIT", "0")
    targets = list(selected_bits(register_name, bit_name))
    for name, _ in targets:
        get_register(dut, name)                 # fail early on a bad name

    results_dir = Path(os.getenv("RESULTS_DIR", "results"))
    results_dir.mkdir(parents=True, exist_ok=True)
    summaries = []                              # one summary dict per bit
    total_counts = Counter()                    # outcome counts over all bits
    fields = ["register", "bit", "cycle", "status", "before", "after", "frames", "unknown"]

    # -------------------------------------------------------------------------
    # 3. Campaign: one trial per (bit, cycle); each trial starts from reset
    # -------------------------------------------------------------------------
    with (results_dir / "trials.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for name, bit in targets:
            counts = Counter()                  # outcome counts for this bit
            for cycle in INJECTION_CYCLES:
                fault = Fault(name, bit, cycle)
                observed = await run_transaction(dut, WEIGHTS, ACTIVATIONS, fault)
                status = classify(observed, expected, OUTPUT_CYCLE)
                counts[status] += 1
                writer.writerow({
                    "register": name, "bit": bit, "cycle": cycle, "status": status,
                    **observed["injection"], "frames": json.dumps(observed["frames"]),
                    "unknown": observed["unknown"],
                })
            total_counts.update(counts)
            summary = summarize(name, bit, counts)
            summaries.append(summary)
            dut._log.info("%s[%d]: runs=%d failed=%d sdc=%d SDC_AVF=%.4f TOTAL_AVF=%.4f",
                          name, bit, summary["runs"], summary["failed"],
                          summary["sdc"], summary["avf_sdc"], summary["avf_total"])

    # -------------------------------------------------------------------------
    # 4. Overall summary -> summary.json
    # -------------------------------------------------------------------------
    total = summarize("selected_targets", None, total_counts)
    report = {
        "weights": WEIGHTS, "activations": ACTIVATIONS,
        "expected_output": expected, "output_cycle": OUTPUT_CYCLE,
        "injection_cycles": list(INJECTION_CYCLES),
        "injection_phase": "1 ns into the cycle, before output sampling and the rising edge that ends it",
        "bits_tested": len(targets), "bits": summaries, "overall": total,
    }
    (results_dir / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    dut._log.info("Total: runs=%d failed=%d sdc=%d SDC_AVF=%.4f TOTAL_AVF=%.4f; results in %s",
                  total["runs"], total["failed"], total["sdc"],
                  total["avf_sdc"], total["avf_total"], results_dir)


def summarize(register, bit, counts):
    """Turn outcome counts into a summary dict.

    runs             : number of trials (= number of injection cycles per bit)
    failed           : runs that were not masked (sdc + protocol_error + ...)
    avf_sdc          : sdc / runs, the measured SDC AVF
    avf_total        : failed / runs, SDC plus timing/protocol/unknown failures
    """
    runs = sum(counts.values())
    failed = runs - counts["masked"]
    return {
        "register": register, "bit": bit, "runs": runs, "failed": failed,
        **{status: counts[status] for status in
           ("masked", "sdc", "protocol_error", "timeout", "unknown")},
        "avf_sdc": counts["sdc"] / runs,
        "avf_total": failed / runs,
    }
