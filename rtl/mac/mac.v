`timescale 1ns/1ps

module mac #(parameter num = 16'd8)(
	input  [ 8*num-1:0] din_a,
	input  [ 8*num-1:0] din_b,
	output [16*num-1:0] dout,

	input clk,
	input rst_b,

	input start,
	output reg done
);

//implement your code below
localparam
IDLE = 2'd0,
PROCESS = 2'd1,
DONE = 2'd2;

reg [4:0] process_counter;
reg [16*num-1:0] accumulate;
reg [1:0] current_state, next_state;

// generate the multiply operatiaaaaaaaaons
genvar i;
wire [15:0] mac_buf [0:num-1];

generate
    for(i=0; i<num; i=i+1) begin : gen_multiply 
        assign mac_buf[i] = (din_a[8*i +: 8] * din_b[8*i +: 8]);
    end
endgenerate

// generate the sum of the multiply operations
integer j;
reg [16*num-1:0] gen_sum;
always @* begin
    gen_sum = {16*num{1'b0}};
    for(j=0; j<num; j=j+1) begin : gen_add  
        gen_sum = gen_sum + {{(16*num-16){1'b0}}, mac_buf[j]};
    end
end

// State transition
always @* begin
    if(!rst_b) begin
        next_state = IDLE;
    end
    else begin
        case(current_state)
            IDLE: begin
                if(start) begin
                    next_state = PROCESS;
                end
                else begin
                    next_state = IDLE;
                end
            end
            PROCESS: begin
                if (process_counter == 5'd24) begin
                    next_state = DONE;
                end
                else begin
                    next_state = PROCESS;
                end
            end
            DONE: begin
                next_state = IDLE;
            end

            // default state here
            default: begin
                next_state = IDLE;
            end
        endcase
    end
end

// Operations
always @(posedge clk or negedge rst_b) begin
    if(!rst_b) begin
        current_state <= IDLE;
        accumulate <= {16*num{1'b0}};          
        done <= 1'b0;
        process_counter <= 5'd0;
    end
    else begin
        current_state <= next_state;
        done <= 1'b0; // default done signal

        case(current_state)
            IDLE: begin
                if(start) begin
                    // start a new accumulation window
                    accumulate <= {16*num{1'b0}};  
                    process_counter <= 5'd0;
                end
            end
            PROCESS: begin
                // perform MAC operation here
                accumulate <= accumulate + gen_sum;
                process_counter <= process_counter + num[4:0];
            end
            DONE: begin
                // finalize operations if needed
                done <= 1'b1;
            end
            default: begin
            end
        endcase
    end
end

assign dout = accumulate;

endmodule
