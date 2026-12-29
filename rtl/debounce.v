// Counter-based debouncer.
//
// The input has to hold the same value for DEBOUNCE_CYCLES clocks before the
// output changes. A contact that bounces for a few milliseconds therefore looks
// like one clean transition, and the counter restarts on any change.

module debounce #(
    parameter integer DEBOUNCE_CYCLES = 200_000   // 2 ms at 100 MHz
) (
    input  wire clk,
    input  wire reset_n,
    input  wire level_in,
    output reg  level_out
);

    reg [31:0] count;

    always @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin
            count     <= 32'd0;
            level_out <= 1'b0;
        end else if (level_in != level_out) begin
            if (count == DEBOUNCE_CYCLES - 1) begin
                level_out <= level_in;
                count     <= 32'd0;
            end else begin
                count <= count + 32'd1;
            end
        end else begin
            count <= 32'd0;
        end
    end

endmodule
