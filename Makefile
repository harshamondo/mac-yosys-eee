.PHONY: lint build sim wave synth

# Testbench to run
TB ?= mac_sram_top

# Check RTL
lint:
	verilator --lint-only -Wall --top-module mac_sram_top rtl/*/*.v

# Compile the design for sim
build:
	mkdir -p build
	iverilog -o build/sim.vvp -s tb_$(TB) rtl/*/*.v tb/*/tb_$(TB).v

# Run the simulation and gen waveforms
sim: build
	vvp build/sim.vvp

# Run the simulation then open the waves GTKWave (surfer also option)
wave: sim
	gtkwave build/tb_$(TB).vcd &

# Synthesise with Yosys
synth:
# Build folder for synth
	mkdir -p build
# Run Yosys with synth script
	yosys -l build/synth.log synth/mac/synth.ys