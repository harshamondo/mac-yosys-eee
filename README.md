# eee-project

MAC accelerator analysis and development

## Toolchain

OSS CAD Suite build **2026-11-28**: https://github.com/YosysHQ/oss-cad-suite-build/releases/tag/2026-11-28

## Setup

The CPU (rtl/cpu) is a git submodule of https://github.com/NateGraff/TurtleMCU (GPL-3.0)

    git submodule update --init

Needs these commands to run, based on the submodule instructions
    pip install 'pyparsing<3'
    cd tb/cpu
    python3 ../../rtl/cpu/asm/turtleasm.py test.s

## Commands

    make lint      # Verilator lint
    make build     # compile the testbench
    make sim       # run the MAC + SRAM testbench (TB=single_port_sram for the SRAM one)
                   # DESIGN=cpu or DESIGN=aes for the CPU or AES testbench (also works with build and wave)
                   # HARDEN=none, tmr or parity runs it on a netlist hardened with pyosys
                   # (MAC: every flip-flop, CPU: registers r0-r7, AES: registers marked (* tmr *))
    make wave      # run then open the waveform in GTKWave
    make test      # run MAC, CPU and AES as RTL and with none, tmr and parity, print pass or FAIL
    make graph     # draw one register bit and open it in xdot (HARDEN=tmr or parity for hardened or none for neither)
    make synth     # Yosys generic synthesis of the MAC
    make synth_tmr # MAC synthesis with TMR from a plain Yosys script (synth/mac/tmr_map.v)

## Hardening with pyosys

The scripts run with the venv in pyosys/ (`make` does this for you):

    pyosys/.venv/bin/python synth/harden.py cpu tmr         # or none, parity
    pyosys/.venv/bin/python synth/harden.py mac parity      # MAC TMR can also come from a .ys script (make synth_tmr)

- synth/tmr.py: TMR, 3 modules with a voter at the end
- synth/parity.py: one parity bit and checker per register and sets a parity error 
- synth/gate_helper_functions.py: helpers
- synth/harden.py: what gets hardened in each design (MAC, CPU and AES sections)

Each run writes the netlist and a graph of one hardened bit or register to build/<design>/,
`make graph DESIGN=cpu` opens r0 bit 0 unhardened and you can add HARDEN=tmr or HARDEN=parity to compare each design layout

## Testing

Test benches are provided for each module in order to verify the Yosys funcitonality. After pyosys scripts are run, the test benches provide and before
and after framework to determine if the functionality was maintained.

`make test` runs all of them

    mac  rtl     pass
    mac  none    pass
    ...
    aes  parity  pass

A run passes when every "X (expect Y)" line from its respective testbench. It takes a few minutes

## AI Usage

    AI was used to help with the debugging process of these files. It was used to parse files and understand designs imported. It was used to write some comments.