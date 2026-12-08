# eee-project

MAC accelerator analysis and development

## Toolchain

OSS CAD Suite build **2026-11-28**: https://github.com/YosysHQ/oss-cad-suite-build/releases/tag/2026-11-28

## Commands

    make lint      # Verilator lint
    make build     # compile the testbench
    make sim       # run the MAC + SRAM testbench (TB=single_port_sram for the SRAM one)
    make wave      # run then open the waveform in GTKWave
    make synth     # Yosys generic synthesis
    make synth_tmr # synthesis with TMR on MAC flip-flops

## AI Usage

    AI was used to help with the debugging process of these files.