// One-cycle pulse on a rising edge of the debounced level.
//
// The pulse is what software wants: "this button was just pressed", rather than
// "this button is held down". Reading a level in software misses presses that
// happen between reads; latching the edge in hardware does not.

module edge_detect (
    input  wire clk,
    input  wire reset_n,
    input  wire level_in,
    output wire press_pulse
);

    reg previous;

    always @(posedge clk or negedge reset_n) begin
        if (!reset_n) previous <= 1'b0;
        else          previous <= level_in;
    end

    assign press_pulse = level_in & ~previous;

endmodule
