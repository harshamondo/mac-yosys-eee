.PHONY: lint build sim wave synth synth_tmr

# Testbench to run
TB ?= mac_sram_top

# Check RTL
lint:
	verilator --lint-only -Wall --top-module mac_sram_top rtl/*/*.v

# Compile the design for sim
build:
	mkdir -p build/mac
	iverilog -o build/mac/sim.vvp -s tb_$(TB) rtl/*/*.v tb/*/tb_$(TB).v

# Run the simulation and gen waveforms
sim: build
	vvp build/mac/sim.vvp

# Run the simulation then open the waves GTKWave (surfer also option)
wave: sim
	gtkwave build/mac/tb_$(TB).vcd &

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
