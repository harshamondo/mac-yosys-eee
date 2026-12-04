.PHONY: lint build sim wave

# Check RTL
lint:
	verilator --lint-only -Wall rtl/single_port_sram.v

# Compile the design for sim
build:
	mkdir -p build
	iverilog -o build/sim.vvp rtl/single_port_sram.v tb/tb_single_port_sram.v

# Run the simulation and gen waveforms
sim: build
	vvp build/sim.vvp

# Run the simulation then open the waves GTKWave (surfer also option)
wave: sim
	gtkwave build/tb_single_port_sram.vcd &
