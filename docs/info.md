<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works
It uses two signed 4-bit operands which are supplied through eight input pins.
The multiplier produces an 8-bit result.
The product is sign-extended to 16 bits before accumulation.
Each enabled clock cycle adds the product to the previous accumulated value.
Optional ReLU converts negative output values to zero.
An output selector allows the result to be read in two 8-bit sections.
## How to test
Pull rst_n low to reset the accumulator.
Release reset and enable the circuit.
Provide activation and weight values.
Enable MAC_EN and supply a clock pulse.
Disable MAC_EN before reading the result.
Use OUT_SEL to read both bytes.
Test RELU_EN with a negative accumulated value.
Use CLEAR to start a new calculation.
## External hardware
Nope none as fo till now 
