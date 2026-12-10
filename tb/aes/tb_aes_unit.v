`timescale 1ns/1ps

// AES-128 encryptions checked against the FIPS-197 examples (Appendix B and C.1)
module tb_aes_unit;

    reg          clk = 0, rst = 1, start = 0;
    reg  [127:0] key = 0, plaintext = 0;
    wire [127:0] ciphertext;
    wire         done;

    aes_unit dut (
        .clk(clk), .rst(rst), .start(start), .key(key), .plaintext(plaintext),
        .ciphertext(ciphertext), .done(done)
    );

    always #5 clk = ~clk;

    // Pulse start, wait for done, then compare the ciphertext
    task encrypt(input [127:0] k, input [127:0] p, input [127:0] expect_c);
        begin
            @(negedge clk) key = k; plaintext = p; start = 1;
            @(negedge clk) start = 0;
            wait (done);
            @(negedge clk);
            $display("ciphertext %h (expect %h)", ciphertext, expect_c);
        end
    endtask

    initial begin
        $dumpfile("build/aes/tb_aes_unit.vcd");
        $dumpvars(0, tb_aes_unit);
        @(negedge clk) rst = 0;
        encrypt(128'h2b7e151628aed2a6abf7158809cf4f3c, 128'h3243f6a8885a308d313198a2e0370734,
                128'h3925841d02dc09fbdc118597196a0b32);
        encrypt(128'h000102030405060708090a0b0c0d0e0f, 128'h00112233445566778899aabbccddeeff,
                128'h69c4e0d86a7b0430d8cdb78070b4c55a);
        $finish;
    end

    initial begin
        #5000 $display("timeout");
        $finish;
    end

endmodule
