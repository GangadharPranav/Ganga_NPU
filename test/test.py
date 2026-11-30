# SPDX-FileCopyrightText: © 2024 Tiny Tapeout
# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

MAC_EN  = 1 << 0
CLEAR   = 1 << 1
RELU_EN = 1 << 2
OUT_SEL = 1 << 3


def signed4(value: int) -> int:
    value &= 0xF
    return value - 16 if value & 0x8 else value


def pack_inputs(a: int, w: int) -> int:
    return ((a & 0xF) << 4) | (w & 0xF)


async def settle():
    await Timer(1, unit="ns")


async def tick(dut):
    await RisingEdge(dut.clk)
    await settle()


async def reset(dut):
    dut.rst_n.value = 0
    dut.ena.value = 0
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    await Timer(2, unit="ns")
    dut.rst_n.value = 1
    await Timer(1, unit="ns")
    dut.ena.value = 1
    await tick(dut)


async def set_controls(dut, *, mac=False, clear=False, relu=False,
                       high_byte=False):
    value = ((MAC_EN if mac else 0) |
             (CLEAR if clear else 0) |
             (RELU_EN if relu else 0) |
             (OUT_SEL if high_byte else 0))
    dut.uio_in.value = value
    await settle()


def output(dut) -> int:
    return int(dut.uo_out.value)


@cocotb.test()
async def mac_accumulates_signed_products(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await reset(dut)

    # 3*4 + 2*5 + (-4)*3 = 10
    for a, w in [(3, 4), (2, 5), (-4, 3)]:
        dut.ui_in.value = pack_inputs(a, w)
        await set_controls(dut, mac=True)
        await tick(dut)

    await set_controls(dut)
    assert output(dut) == 10


@cocotb.test()
async def mac_disabled_does_not_change_accumulator(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await reset(dut)

    dut.ui_in.value = pack_inputs(3, 4)
    await set_controls(dut, mac=True)
    await tick(dut)
    assert output(dut) == 12

    dut.ui_in.value = pack_inputs(7, 7)
    await set_controls(dut, mac=False)
    await tick(dut)
    assert output(dut) == 12


@cocotb.test()
async def clear_resets_accumulator(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await reset(dut)

    dut.ui_in.value = pack_inputs(3, 4)
    await set_controls(dut, mac=True)
    await tick(dut)
    assert output(dut) == 12

    await set_controls(dut, clear=True)
    await tick(dut)
    await set_controls(dut)
    assert output(dut) == 0


@cocotb.test()
async def ena_holds_state_but_reset_still_works(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await reset(dut)
    dut.ui_in.value = pack_inputs(2, 6)
    await set_controls(dut, mac=True)
    await tick(dut)
    assert output(dut) == 12

    dut.ena.value = 0
    await set_controls(dut, mac=True, clear=True)
    dut.ui_in.value = pack_inputs(7, 7)
    await tick(dut)
    assert output(dut) == 12
    dut.rst_n.value = 0
    await Timer(1, unit="ns")
    assert output(dut) == 0
    dut.rst_n.value = 1
    await Timer(1, unit="ns")

@cocotb.test()
async def relu_clamps_negative_values_only_when_enabled(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await reset(dut)
    dut.ui_in.value = pack_inputs(-3, 4)  # -12
    await set_controls(dut, mac=True)
    await tick(dut)
    await set_controls(dut, relu=False)
    assert output(dut) == ((-12) & 0xFF)
    await set_controls(dut, relu=True)
    assert output(dut) == 0

@cocotb.test()
async def all_signed_four_bit_products(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await reset(dut)

    for a_raw in range(16):
        for w_raw in range(16):
            a = signed4(a_raw)
            w = signed4(w_raw)
            dut.ui_in.value = pack_inputs(a, w)
            await set_controls(dut, clear=True)
            await tick(dut)

            await set_controls(dut, mac=True)
            await tick(dut)

            await set_controls(dut)
            expected = (a * w) & 0xFF
            assert output(dut) == expected, (
                f"signed product mismatch: {a} * {w}; "
                f"expected 0x{expected:02x}, got 0x{output(dut):02x}"
            )

@cocotb.test()
async def high_and_low_byte_selection(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await reset(dut)
    dut.ui_in.value = pack_inputs(7, 7)
    await set_controls(dut, mac=True)
    for _ in range(6):
        await tick(dut)

    await set_controls(dut, high_byte=False)
    assert output(dut) == (294 & 0xFF)

    await set_controls(dut, high_byte=True)
    assert output(dut) == ((294 >> 8) & 0xFF)

@cocotb.test()
async def accumulator_wraps_at_sixteen_bits(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await reset(dut)

    dut.ui_in.value = pack_inputs(-8, -8)
    await set_controls(dut, mac=True)
    for _ in range(512):
        await tick(dut)
    await set_controls(dut, high_byte=True, relu=False)
    assert output(dut) == 0x80
    await set_controls(dut, high_byte=False, relu=False)
    assert output(dut) == 0x00
    await set_controls(dut, high_byte=False, relu=True)
    assert output(dut) == 0x00
