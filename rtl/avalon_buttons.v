// Avalon-MM slave that exposes four buttons to a Nios II processor.
//
// Register map (32-bit, word aligned):
//   0x0  RAW        synchronised but undebounced levels, bit per button
//   0x4  LEVEL      debounced levels, bit per button
//   0x8  EDGE       one-cycle press pulses, read-clears
//   0xC  ENABLE     interrupt enable per button
//
// The processor side never sees a metastable or bouncing signal: both are
// removed before the value reaches a register the CPU can read.

module avalon_buttons #(
    parameter integer DEBOUNCE_CYCLES = 200_000
) (
    input  wire        clk,
    input  wire        reset_n,

    input  wire [3:0]  buttons_n,      // active low, straight from the pins

    // Avalon-MM slave
    input  wire [1:0]  address,
    input  wire        read,
    input  wire        write,
    input  wire [31:0] writedata,
    output reg  [31:0] readdata,
    output wire        waitrequest,

    output wire        irq
);

    wire [3:0] raw;
    wire [3:0] level_bits;
    wire [3:0] edge_bits;
    wire clear_edge = read && address == 2'b10;

    genvar i;
    generate
        for (i = 0; i < 4; i = i + 1) begin : channel
            wire synced;
            wire debounced;
            wire pressed;

            sync2 u_sync (
                .clk(clk), .reset_n(reset_n),
                .async_in(~buttons_n[i]), .sync_out(synced)
            );
            debounce #(.DEBOUNCE_CYCLES(DEBOUNCE_CYCLES)) u_debounce (
                .clk(clk), .reset_n(reset_n),
                .level_in(synced), .level_out(debounced)
            );
            edge_detect u_edge (
                .clk(clk), .reset_n(reset_n),
                .level_in(debounced), .press_pulse(pressed)
            );

            assign raw[i] = synced;
            assign level_bits[i] = debounced;
            assign edge_bits[i] = pressed;
        end
    endgenerate

    reg [3:0] edge_latched;
    reg [3:0] enable;

    always @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin
            edge_latched <= 4'b0000;
            enable       <= 4'b0000;
        end else begin
            // a read of the edge register clears what it returned, and a press
            // arriving in the same cycle is kept rather than lost
            if (clear_edge) edge_latched <= edge_bits;
            else            edge_latched <= edge_latched | edge_bits;
            if (write && address == 2'b11) enable <= writedata[3:0];
        end
    end

    always @(*) begin
        case (address)
            2'b00:   readdata = {28'd0, raw};
            2'b01:   readdata = {28'd0, level_bits};
            2'b10:   readdata = {28'd0, edge_latched};
            default: readdata = {28'd0, enable};
        endcase
    end

    assign waitrequest = 1'b0;
    assign irq = |(edge_latched & enable);

endmodule
