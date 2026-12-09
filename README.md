# eee-project

MAC accelerator analysis and development

## Toolchain

OSS CAD Suite build **2026-11-28**: https://github.com/YosysHQ/oss-cad-suite-build/releases/tag/2026-11-28

## Setup

The CPU (rtl/cpu) is a git submodule of https://github.com/NateGraff/TurtleMCU (GPL-3.0)

    git submodule update --init

Needs these commands run
    pip install 'pyparsing<3'
    cd tb/cpu
    python3 ../../rtl/cpu/asm/turtleasm.py test.s

## Commands

    make lint      # Verilator lint
    make build     # compile the testbench
    make sim       # run the MAC + SRAM testbench (TB=single_port_sram for the SRAM one)
                   # DESIGN=cpu for the CPU testbench (also works with build and wave)
    make wave      # run then open the waveform in GTKWave
    make synth     # Yosys generic synthesis
    make synth_tmr # synthesis with TMR on MAC flip-flops

## AI Usage

    AI was used to help with the debugging process of these files.