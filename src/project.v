`default_nettype none
module tt_um_gangas_npu (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);
    wire signed [3:0] activation = ui_in[7:4];
    wire signed [3:0] weight     = ui_in[3:0];
    wire mac_en  = uio_in[0];
    wire clear   = uio_in[1];
    wire relu_en = uio_in[2];
    wire out_sel = uio_in[3];
    wire signed [7:0]  product = activation * weight;
    wire signed [15:0] product_ext = {{8{product[7]}}, product};
    reg signed [15:0] accumulator;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            accumulator <= 16'sd0;
        end else if (ena) begin
            if (clear) begin
                accumulator <= 16'sd0;
            end else if (mac_en) begin
                // Intentional 16-bit two's-complement wraparound.
                accumulator <= accumulator + product_ext;
            end
        end
    end

    wire signed [15:0] activated_value =
        (relu_en && accumulator[15]) ? 16'sd0 : accumulator;

    assign uo_out  = out_sel ? activated_value[15:8]
                             : activated_value[7:0];

    assign uio_out = 8'b0;
    assign uio_oe  = 8'b0;
wire _unused = &{uio_in[7:4], 1'b0};
endmodule

`default_nettype wire
