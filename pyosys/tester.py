from pathlib import Path
from pyosys import libyosys as ys

print("Is it printing?")

# Path("counter.v").write_text("""
# module counter(input clk, input rst, output reg [3:0] q);
#   always @(posedge clk)
#     if (rst) q <= 4'd0;
#     else     q <= q + 4'd1;
# endmodule
# """)

# 2. Run passes
design = ys.Design()
ys.run_pass("read_verilog counter.v", design)
ys.run_pass("hierarchy -top counter", design)
ys.run_pass("synth -top counter", design)
ys.run_pass("stat", design)

# 3. Walk the netlist
top = design.top_module()
print("Top module:", top.name.str())

ff_count = 0
for cell in top.selected_cells():
    t = cell.type.str()
    if "dff" in t.lower():
        ff_count += 1
        print("  FF:", cell.name.str(), t)
print("Flip-flops:", ff_count)

# 4. Write outputs
ys.run_pass("write_verilog -noattr counter_synth.v", design)
ys.run_pass("write_json counter.json", design)
assert ff_count == 4, f"expected 4 flops, got {ff_count}"
print("pyosys OK")

