"""A cycle-accurate model of the button peripheral, in Python.

The Verilog in rtl/ is the hardware; this is the same behaviour written so it
can be driven cycle by cycle and checked. Every block here mirrors one module:
Sync2 is sync2.v, Debounce is debounce.v, EdgeDetect is edge_detect.v, and
ButtonPeripheral is avalon_buttons.v.
"""

from __future__ import annotations

from dataclasses import dataclass, field


class Sync2:
    """Two-flop synchroniser: two cycles of latency, no metastability."""

    def __init__(self) -> None:
        self.meta = 0
        self.stable = 0

    def step(self, async_in: int) -> int:
        previous_meta = self.meta
        self.meta = async_in
        self.stable = previous_meta
        return self.stable


class Debounce:
    """Output follows the input only after it has held for `cycles` clocks."""

    def __init__(self, cycles: int = 8) -> None:
        if cycles < 1:
            raise ValueError("cycles must be at least 1")
        self.cycles = cycles
        self.count = 0
        self.level = 0

    def step(self, level_in: int) -> int:
        if level_in != self.level:
            if self.count == self.cycles - 1:
                self.level = level_in
                self.count = 0
            else:
                self.count += 1
        else:
            self.count = 0
        return self.level


class EdgeDetect:
    """A one-cycle pulse on each rising edge."""

    def __init__(self) -> None:
        self.previous = 0

    def step(self, level_in: int) -> int:
        pulse = 1 if (level_in and not self.previous) else 0
        self.previous = level_in
        return pulse


RAW, LEVEL, EDGE, ENABLE = 0, 1, 2, 3


@dataclass
class ButtonPeripheral:
    cycles: int = 8
    buttons: int = 0
    sync: list = field(default_factory=list)
    debounce: list = field(default_factory=list)
    edges: list = field(default_factory=list)
    edge_latched: int = 0
    enable: int = 0

    def __post_init__(self) -> None:
        self.sync = [Sync2() for _ in range(4)]
        self.debounce = [Debounce(self.cycles) for _ in range(4)]
        self.edges = [EdgeDetect() for _ in range(4)]

    def tick(self, buttons: int = 0) -> None:
        """One clock cycle with the given button levels (1 = pressed)."""
        self.buttons = buttons
        edge_bits = 0
        for i in range(4):
            level = (buttons >> i) & 1
            synced = self.sync[i].step(level)
            debounced = self.debounce[i].step(synced)
            edge_bits |= self.edges[i].step(debounced) << i
        self.edge_bits = edge_bits
        self.edge_latched = (self.edge_latched | edge_bits) & 0xF

    def read(self, address: int) -> int:
        if address == RAW:
            return sum(self.sync[i].stable << i for i in range(4))
        if address == LEVEL:
            return sum(self.debounce[i].level << i for i in range(4))
        if address == EDGE:
            value = self.edge_latched
            # a read clears what it returned, but a press arriving in this cycle survives
            self.edge_latched = getattr(self, "edge_bits", 0)
            return value
        return self.enable

    def write(self, address: int, value: int) -> None:
        if address == ENABLE:
            self.enable = value & 0xF

    @property
    def irq(self) -> int:
        return 1 if (self.edge_latched & self.enable) else 0
