# Nios II button peripheral

A button input block for a Nios II system: the part between a mechanical switch and a register the processor can read. It removes the two things that make raw switches unpleasant to use, metastability and contact bounce, and it turns a press into a one-cycle pulse so software cannot miss it.

The background is the Digital System Design module, which covered Verilog, assembly and a Nios II soft-core on Altera SOPC, with input synchronisation for metastability. This repository takes that background and builds one complete peripheral around it: three small blocks, an Avalon-MM slave, and a model of the whole thing that can be driven cycle by cycle.

## The three blocks

| Block | File | What it removes |
| --- | --- | --- |
| Two-flop synchroniser | `rtl/sync2.v` | metastability: the first flop may go halfway, the second samples a settled value |
| Counter debouncer | `rtl/debounce.v` | contact bounce: the level must hold for a set number of clocks before it is believed |
| Edge detector | `rtl/edge_detect.v` | missed presses: a rising edge becomes a pulse that is latched until software reads it |

`rtl/avalon_buttons.v` wires four of those channels together behind an Avalon-MM slave, so the Nios II processor sees four 32-bit registers:

| Offset | Register | Meaning |
| --- | --- | --- |
| 0x0 | RAW | synchronised levels, still bouncing |
| 0x4 | LEVEL | debounced levels |
| 0x8 | EDGE | latched press pulses, cleared on read |
| 0xC | ENABLE | interrupt enable, one bit per button |

A read of EDGE clears what it returned and keeps a press that arrives in the same cycle, so a press is never lost between the hardware latching it and software collecting it.

## Why the processor should never see the pin

Two failure modes make this block worth having.

**Metastability.** A switch changes whenever it likes, including in the setup window of a clock edge. The first flop can then sit between 0 and 1 for longer than a clock period, and whatever reads it may read different values in different places. A second flop, given a full period to settle, turns that maybe into a clean bit. It costs one cycle and it is the difference between a design that works and one that fails once a week.

**Bounce.** A mechanical contact does not close once. It makes and breaks for a few milliseconds. Read straight into software, one press becomes a dozen. A counter that has to see the same level for 200,000 clocks (2 ms at 100 MHz) turns that into a single clean transition.

## Checking it

The behaviour is modelled cycle by cycle in Python and tested:

```bash
python3 -m unittest discover -s tests -v
```

13 tests cover the synchroniser's latency, the debouncer refusing a bouncing input and restarting its count on a change that does not hold, one pulse per rising edge, the register map, a bounce burst producing exactly one press, the read-clears-but-keeps-a-new-press rule, and the interrupt only firing for an enabled button.

The Verilog in `rtl/` is the hardware form of the same design. The Python model is what the tests drive; simulating the Verilog needs a simulator and a testbench, which is the next thing to add here.
