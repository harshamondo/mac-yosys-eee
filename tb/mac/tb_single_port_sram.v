`timescale 1ns/1ps

module tb_single_port_sram;

    reg         clk = 0, en = 0, we = 0;
    reg  [7:0]  addr = 0;
    reg  [31:0] din  = 0;
    wire [31:0] dout;

    single_port_sram dut (.clk(clk), .en(en), .we(we), .addr(addr), .din(din), .dout(dout));

    always #5 clk = ~clk;

    initial begin
        $dumpfile("build/mac/tb_single_port_sram.vcd");
        $dumpvars(0, tb_single_port_sram);

        // Write 0xDEADBEEF to address 0x10
        @(negedge clk) en = 1; we = 1; addr = 8'h10; din = 32'hDEADBEEF;
        // Read it back
        @(negedge clk) we = 0;
        @(negedge clk) $display("read:              %h (expect deadbeef)", dout);
        // Write new data to the same address and read first returns the old data
        we = 1; din = 32'h12345678;
        @(negedge clk) $display("read during write: %h (expect deadbeef)", dout);
        // Read again to see if new data is there
        we = 0;
        @(negedge clk) $display("read after write:  %h (expect 12345678)", dout);

        $finish;
    end

endmodule
