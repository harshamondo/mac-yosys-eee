// Asynchronous reset flip-flop
(* techmap_celltype = "$adff" *)
module tmr_adff #(parameter WIDTH = 1, CLK_POLARITY = 1'b1, ARST_POLARITY = 1'b1, ARST_VALUE = 0)
  (input CLK, input ARST, input [WIDTH-1:0] D, output [WIDTH-1:0] Q);

  wire [WIDTH-1:0] a, b, c;

  // (* keep *) stops Yosys merging the identical copies back into one
  (* keep *) \$__TMR_ADFF #(.WIDTH(WIDTH), .CLK_POLARITY(CLK_POLARITY), .ARST_POLARITY(ARST_POLARITY), .ARST_VALUE(ARST_VALUE))
    _TECHMAP_REPLACE_.r0 (.CLK(CLK), .ARST(ARST), .D(D), .Q(a));
  (* keep *) \$__TMR_ADFF #(.WIDTH(WIDTH), .CLK_POLARITY(CLK_POLARITY), .ARST_POLARITY(ARST_POLARITY), .ARST_VALUE(ARST_VALUE))
    _TECHMAP_REPLACE_.r1 (.CLK(CLK), .ARST(ARST), .D(D), .Q(b));
  (* keep *) \$__TMR_ADFF #(.WIDTH(WIDTH), .CLK_POLARITY(CLK_POLARITY), .ARST_POLARITY(ARST_POLARITY), .ARST_VALUE(ARST_VALUE))
    _TECHMAP_REPLACE_.r2 (.CLK(CLK), .ARST(ARST), .D(D), .Q(c));

  assign Q = (a & b) | (a & c) | (b & c);
endmodule
