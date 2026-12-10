`timescale 1ns/1ps

module tb_cpu;

    reg         clk = 0, rst_n = 0;
    wire        input_ready, output_valid;
    wire [15:0] out_port;

    cpu dut (
        .clk(clk), .rst_n(rst_n),
        .in_port(16'h0), .input_valid(1'b0), .input_ready(input_ready),
        .out_port(out_port), .output_valid(output_valid)
    );

    always #5 clk = ~clk;

    // ---------------------------------------------------------------
    // Signals for the waveform: current instruction and registers
    // ---------------------------------------------------------------

    // Control unit state: 1 = LOAD_ROM (boot), 2 = FETCH, 3 = EXECUTE
    wire [2:0] state = dut.control_unit_i.state;

    reg  [9:0]  pc;          // address of the current instruction (matches rom.dis)
    reg  [15:0] instr;       // current instruction
    reg  [31:0] op = "rst";  // instruction name, shown as ASCII in GTKWave

    // Flat copy so this works on the RTL and on Yosys netlists
    wire [127:0] regs = dut.rf_i.registers;
    wire [15:0] r0 = regs[15:0];
    wire [15:0] r1 = regs[31:16];
    wire [15:0] r2 = regs[47:32];
    wire [15:0] r3 = regs[63:48];
    wire [15:0] r4 = regs[79:64];
    wire [15:0] r5 = regs[95:80];
    wire [15:0] r6 = regs[111:96];
    wire [15:0] r7 = regs[127:112];

    function [31:0] name(input [4:0] opcode);
        case (opcode)
            5'b00000: name = "nop";   5'b00001: name = "mv";    5'b00010: name = "mvh";   5'b00011: name = "mvl";
            5'b00100: name = "ld";    5'b00101: name = "st";    5'b00110: name = "in";    5'b00111: name = "out";
            5'b01000: name = "cmp";   5'b01001: name = "jmp";   5'b01010: name = "jc";    5'b01011: name = "jnc";
            5'b01100: name = "jz";    5'b01101: name = "jnz";   5'b01110: name = "call";  5'b01111: name = "ret";
            5'b10000: name = "push";  5'b10001: name = "pop";   5'b10010: name = "add";   5'b10011: name = "sub";
            5'b10100: name = "and";   5'b10101: name = "or";    5'b10110: name = "not";   5'b10111: name = "xor";
            5'b11000: name = "shr";   5'b11001: name = "shl";   5'b11010: name = "clr";   default:  name = "???";
        endcase
    endfunction

    // The instruction is on the RAM output in every EXECUTE cycle
    always @(negedge clk) begin
        if (state == 1) op = "boot";
        if (state == 3) begin
            pc    = dut.pc_dout;
            instr = dut.ram_dout;
            op    = name(instr[15:11]);
        end
    end

    // ---------------------------------------------------------------
    // Check each value the program outputs (see test.s)
    // ---------------------------------------------------------------

    reg [15:0] expected [0:10];
    integer n = 0;

    always @(posedge clk) begin
        if (output_valid) begin
            $display("pc %h  out %0d: %h (expect %h)", pc, n, out_port, expected[n]);
            n = n + 1;
            if (n == 11) $finish;
        end
    end

    initial begin
        expected[0]  = 16'h0009;  // 6 + 3
        expected[1]  = 16'h0003;  // 6 - 3
        expected[2]  = 16'h0002;  // 6 & 3
        expected[3]  = 16'h0007;  // 6 | 3
        expected[4]  = 16'h0005;  // 6 ^ 3
        expected[5]  = 16'h0030;  // 6 << 3
        expected[6]  = 16'h0006;  // 0x30 >> 3
        expected[7]  = 16'h1234;  // mvh + mvl
        expected[8]  = 16'h1234;  // push then pop
        expected[9]  = 16'h1234;  // store then load from RAM
        expected[10] = 16'h0006;  // jz not taken

        // CPU copies the ROM into RAM after reset (1024 clocks) then runs
        @(negedge clk) rst_n = 1;

        // Only record the waveform once the program starts
        wait (state == 2);
        $dumpfile("build/cpu/tb_cpu.vcd");
        $dumpvars(0, tb_cpu);

        // Stop if the program never finishes
        repeat (3000) @(negedge clk);
        $display("timeout: only %0d outputs", n);
        $finish;
    end

endmodule
