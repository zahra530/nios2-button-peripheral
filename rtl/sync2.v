// Two-flop synchroniser for a single asynchronous input.
//
// The first flop can go metastable when the input changes close to the clock
// edge. Its output is not used: it is given a whole clock period to settle
// before the second flop samples it. That is what turns a maybe into a clean
// 0 or 1 at the cost of one cycle of latency.

module sync2 (
    input  wire clk,
    input  wire reset_n,
    input  wire async_in,
    output wire sync_out
);

    reg meta;
    reg stable;

    always @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin
            meta   <= 1'b0;
            stable <= 1'b0;
        end else begin
            meta   <= async_in;
            stable <= meta;
        end
    end

    assign sync_out = stable;

endmodule
