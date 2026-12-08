`timescale 1ns/1ps

module tb_mac_sram_top;

    reg         clk = 0, rst_b = 0, start = 0, rd_en = 0;
    reg  [63:0] din_a = 0, din_b = 0;
    reg  [7:0]  wr_addr = 0, rd_addr = 0;
    wire        done;
    wire [31:0] rd_data;

    mac_sram_top dut (
        .clk(clk), .rst_b(rst_b),
        .start(start), .din_a(din_a), .din_b(din_b), .wr_addr(wr_addr), .done(done),
        .rd_en(rd_en), .rd_addr(rd_addr), .rd_data(rd_data)
    );

    always #5 clk = ~clk;

    // Start the MAC and wait until the result has been written to SRAM
    task run_mac(input [63:0] a, input [63:0] b, input [7:0] addr);
        begin
            @(negedge clk) din_a = a; din_b = b; wr_addr = addr; start = 1;

            @(negedge clk) start = 0;

            @(posedge done);

            @(negedge clk);   // SRAM write happens on the next rising edge

            @(negedge clk);
        end
    endtask

    initial begin
        $dumpfile("build/mac/tb_mac_sram_top.vcd");
        $dumpvars(0, tb_mac_sram_top);

        @(negedge clk) rst_b = 1;

        // a = 1,2,..8, b = 2 so 4 x 2 x (1+2+...+8) ~ 288
        // last addr is the SRAM address to write the result to
        run_mac({8'd8, 8'd7, 8'd6, 8'd5, 8'd4, 8'd3, 8'd2, 8'd1}, {8{8'd2}}, 8'd0);
        // max inputs: 4 x 8 x 255 x 255 ~ 2080800
        run_mac({8{8'd255}}, {8{8'd255}}, 8'd1);

        // Read both results back from the SRAM
        @(negedge clk) rd_en = 1; rd_addr = 0;
        @(negedge clk) $display("addr 0: %0d (expect 288)", rd_data);

        // Read the second result
        rd_addr = 1;
        @(negedge clk) $display("addr 1: %0d (expect 2080800)", rd_data);

        // cleanup
        rd_en = 0;

        $finish;
    end

endmodule
