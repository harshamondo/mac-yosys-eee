
`include "constants.sv"
module rom(
input wire [9:0] addr,
output wire [15:0] dout);

always_comb begin
	case(addr)
		default: dout = 0;
			10'h000: dout = {`OPCODE_MVL, `R0, 8'h06};
			10'h001: dout = {`OPCODE_MVL, `R1, 8'h03};
			10'h002: dout = {`OPCODE_MV, `R2, `R0, 5'b0};
			10'h003: dout = {`OPCODE_ADD, `R2, `R1, 5'b0};
			10'h004: dout = {`OPCODE_OUT, `R2, 8'b0};
			10'h005: dout = {`OPCODE_MV, `R3, `R0, 5'b0};
			10'h006: dout = {`OPCODE_SUB, `R3, `R1, 5'b0};
			10'h007: dout = {`OPCODE_OUT, `R3, 8'b0};
			10'h008: dout = {`OPCODE_MV, `R4, `R0, 5'b0};
			10'h009: dout = {`OPCODE_AND, `R4, `R1, 5'b0};
			10'h00a: dout = {`OPCODE_OUT, `R4, 8'b0};
			10'h00b: dout = {`OPCODE_MV, `R5, `R0, 5'b0};
			10'h00c: dout = {`OPCODE_OR, `R5, `R1, 5'b0};
			10'h00d: dout = {`OPCODE_OUT, `R5, 8'b0};
			10'h00e: dout = {`OPCODE_MV, `R6, `R0, 5'b0};
			10'h00f: dout = {`OPCODE_XOR, `R6, `R1, 5'b0};
			10'h010: dout = {`OPCODE_OUT, `R6, 8'b0};
			10'h011: dout = {`OPCODE_MV, `R7, `R0, 5'b0};
			10'h012: dout = {`OPCODE_SHL, `R7, `R1, 5'b0};
			10'h013: dout = {`OPCODE_OUT, `R7, 8'b0};
			10'h014: dout = {`OPCODE_SHR, `R7, `R1, 5'b0};
			10'h015: dout = {`OPCODE_OUT, `R7, 8'b0};
			10'h016: dout = {`OPCODE_MVH, `R7, 8'h12};
			10'h017: dout = {`OPCODE_MVL, `R7, 8'h34};
			10'h018: dout = {`OPCODE_OUT, `R7, 8'b0};
			10'h019: dout = {`OPCODE_PUSH, `R7, 8'b0};
			10'h01a: dout = {`OPCODE_POP, `R2, 8'b0};
			10'h01b: dout = {`OPCODE_OUT, `R2, 8'b0};
			10'h01c: dout = {`OPCODE_CLR, `R3, 8'b0};
			10'h01d: dout = {`OPCODE_MVH, `R3, 8'h02};
			10'h01e: dout = {`OPCODE_STI, `R7, `R3, 5'b0};
			10'h01f: dout = {`OPCODE_LDI, `R4, `R3, 5'b0};
			10'h020: dout = {`OPCODE_OUT, `R4, 8'b0};
			10'h021: dout = {`OPCODE_CMP, `R0, `R1, 5'b0};
			10'h022: dout = {`OPCODE_JZ, 10'h024, 1'b0};
			10'h023: dout = {`OPCODE_OUT, `R0, 8'b0};
			10'h024: dout = {`OPCODE_JMP, 10'h024, 1'b0};
		endcase
	end
endmodule
