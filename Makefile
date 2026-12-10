# I love Makefiles

.PHONY: lint build sim wave graph test synth synth_tmr

# Design to simulate
DESIGN ?= mac
TB_mac  = mac_sram_top
TB_cpu  = cpu
TB_aes  = aes_unit

TB ?= $(TB_$(DESIGN))

ifeq ($(filter $(DESIGN),mac cpu aes),)
$(error DESIGN must be mac, cpu or aes, not '$(DESIGN)')
endif

# MAC builds with iverilog
BUILD_mac = iverilog -o build/mac/sim.vvp -s tb_$(TB) rtl/mac/*.v tb/mac/tb_$(TB).v
RUN_mac   = vvp build/mac/sim.vvp

# TurtleMCU needs Verilator instead of iverilog
CPU_SRC   = $(filter-out %/constants.sv,$(wildcard rtl/cpu/src/*.sv)) tb/cpu/rom.sv tb/cpu/tb_cpu.v
BUILD_cpu = verilator --binary --timing --trace -Wno-fatal -Wno-WIDTH -Wno-LATCH -Wno-PROCASSWIRE -Wno-TIMESCALEMOD \
            -Irtl/cpu/src --top-module tb_cpu --Mdir build/cpu/obj -o sim $(CPU_SRC)
RUN_cpu   = build/cpu/obj/sim

# AES builds with iverilog
BUILD_aes = iverilog -o build/aes/sim.vvp -s tb_$(TB) rtl/aes/*.v tb/aes/tb_$(TB).v
RUN_aes   = vvp build/aes/sim.vvp

# Python virtual environment for pyosys
PYOSYS ?= pyosys/.venv/bin/python

# HARDEN=none, tmr or parity simulates a netlist from synth/harden.py
# MAC: every flip-flop, CPU: registers r0-r7, AES: registers marked (* tmr *) - runs with the venv in pyosys
ifneq ($(HARDEN),)
NETLIST   = build/$(DESIGN)/$(DESIGN)_$(HARDEN).v
BUILD_mac = iverilog -o build/mac/sim.vvp -s tb_$(TB) $(NETLIST) tb/mac/tb_$(TB).v
CPU_SRC   = $(NETLIST) tb/cpu/tb_cpu.v
BUILD_aes = iverilog -o build/aes/sim.vvp -s tb_$(TB) $(NETLIST) tb/aes/tb_$(TB).v
BUILD_$(DESIGN) := $(PYOSYS) synth/harden.py $(DESIGN) $(HARDEN) && $(BUILD_$(DESIGN))
endif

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

# Added graph target so we can generate a visualization of the design. Truthfully tired of writing the commands...
# HARDEN=none (default), tmr or parity.
XDOT ?= xdot
graph: HARDEN ?= none
graph:
# Regex force HARDEN to be none, tmr or parity otherwise we get a lot of dot files...
	$(if $(filter none tmr parity,$(HARDEN)),,$(error graph needs HARDEN=none, tmr or parity))
	mkdir -p build/$(DESIGN)
	rm -f build/$(DESIGN)/$(HARDEN)_*.dot build/$(DESIGN)/$(HARDEN)_*.svg
	$(PYOSYS) synth/harden.py $(DESIGN) $(HARDEN)
	$(XDOT) build/$(DESIGN)/$(HARDEN)_*.dot &

# Run every design as RTL and with none, tmr and parity, then print pass or FAIL for each.
# A run passes when every "X (expect Y)" line from its testbench has X equal to Y.
test:
	@fail=0; for d in mac cpu aes; do for h in rtl none tmr parity; do \
		if [ $$h = rtl ]; then opt="HARDEN="; else opt="HARDEN=$$h"; fi; \
		result=$$($(MAKE) -s --no-print-directory sim DESIGN=$$d $$opt 2>&1 | \
			awk '/\(expect /{n++; e=$$NF; sub(/\)/,"",e); if ($$(NF-2) != e) bad=1} /timeout/{bad=1} \
			     END{print (n && !bad) ? "pass" : "FAIL"}'); \
		printf "%-4s %-7s %s\n" $$d $$h $$result; \
		[ $$result = pass ] || fail=1; \
	done; done; exit $$fail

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
