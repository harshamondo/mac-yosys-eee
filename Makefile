.PHONY: lint build sim wave synth synth_tmr

# Design to simulate (mac or cpu) and its testbench
DESIGN ?= mac
TB_mac  = mac_sram_top
TB_cpu  = cpu
TB ?= $(TB_$(DESIGN))

ifeq ($(filter $(DESIGN),mac cpu),)
$(error DESIGN must be mac or cpu, not '$(DESIGN)')
endif

# MAC builds with iverilog
BUILD_mac = iverilog -o build/mac/sim.vvp -s tb_$(TB) rtl/mac/*.v tb/mac/tb_$(TB).v
RUN_mac   = vvp build/mac/sim.vvp

# TurtleMCU needs Verilator instead of iverilog
CPU_SRC   = $(filter-out %/constants.sv,$(wildcard rtl/cpu/src/*.sv)) tb/cpu/rom.sv tb/cpu/tb_cpu.v
BUILD_cpu = verilator --binary --timing --trace -Wno-fatal -Wno-WIDTH -Wno-LATCH -Wno-PROCASSWIRE -Wno-TIMESCALEMOD \
            -Irtl/cpu/src --top-module tb_cpu --Mdir build/cpu/obj -o sim $(CPU_SRC)
RUN_cpu   = build/cpu/obj/sim

# Check RTL
lint:
	verilator --lint-only -Wall --top-module mac_sram_top rtl/mac/*.v

# Compile the design for sim
build:
	mkdir -p build/$(DESIGN)
	$(BUILD_$(DESIGN))

# Run the simulation and gen waveforms
sim: build
	$(RUN_$(DESIGN))

# Run the simulation then open the waves GTKWave (surfer also option)
wave: sim
	gtkwave build/$(DESIGN)/tb_$(TB).vcd $(wildcard tb/$(DESIGN)/tb_$(TB).gtkw) &

# Synthesise with Yosys
synth:
# Build folder for synth
	mkdir -p build/mac
# Run Yosys with synth script
	yosys -l build/mac/synth.log synth/mac/synth.ys

# Synthesise with TMR on MAC flip-flops
synth_tmr:
	mkdir -p build/mac
	yosys -l build/mac/synth_tmr.log synth/mac/synth_tmr.ys
