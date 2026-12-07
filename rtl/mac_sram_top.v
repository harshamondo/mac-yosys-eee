`timescale 1ns/1ps

// MAC accelerator in front of the SRAM
module mac_sram_top #(
    parameter NUM        = 8,   // MAC lanes (8-bit x 8-bit each)
    parameter ADDR_WIDTH = 8
)(
    input  wire                  clk,
    input  wire                  rst_b,       // active-low reset

    // MAC
    input  wire                  start,
    input  wire [8*NUM-1:0]      din_a,
    input  wire [8*NUM-1:0]      din_b,
    input  wire [ADDR_WIDTH-1:0] wr_addr,     // hold until done
    output wire                  done,

    // Read port
    input  wire                  rd_en,
    input  wire [ADDR_WIDTH-1:0] rd_addr,
    output wire [31:0]           rd_data
);

    // Only the low 32 bits fit in an SRAM word so NUM = 8 is the largest
    wire [16*NUM-1:0] mac_dout;

    mac #(.num(NUM)) u_mac (
        .din_a(din_a),
        .din_b(din_b),
        .dout (mac_dout),
        .clk  (clk),
        .rst_b(rst_b),
        .start(start),
        .done (done)
    );

    single_port_sram #(
        .ADDR_WIDTH(ADDR_WIDTH),
        .DATA_WIDTH(32)
    ) u_sram (
        .clk (clk),
        .en  (done | rd_en),
        .we  (done),
        .addr(done ? wr_addr : rd_addr),
        .din (mac_dout[31:0]),
        .dout(rd_data)
    );

endmodule
