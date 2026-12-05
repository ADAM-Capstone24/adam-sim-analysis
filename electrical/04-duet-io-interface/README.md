# 04: Duet I/O interface

**Domain:** electrical
**Tool(s):** ngspice 47, Python 3.13
**Owner:** [@Mthanson1](https://github.com/Mthanson1)
**Status:** in progress

## Goal
Check the signals between the calibration board and the Duet (schematic sheets 6 and 8).

1. **Z_CONTACT / OUT0 open drain (sim 6):** MCU → 2N7002 → R18/R19 (8.2 kΩ, 0805) → cable → Duet
   non-opto input (27k pull-up, then 10k series into the pin). The 4.7k opto input is also run, for information.
   - V_low **≤ V_IL (0.9 V)** with the worst-case FET
   - release to V_IH **≤ 100 µs** (10 % of a 1 ms budget)
   - fault power with 24 V and 28.8 V on the connector and the FET on
2. **UART TX (sim 7):** MCU pin (~40 Ω) → D17 BAV199 clamp node → R40 (680 Ω) → cable → Duet
   4.7k / 10k.
   - V_low **≤ V_IL**
   - 10–90 % edges **≤ 5 % of a bit** at 115200 baud (434 ns)
   - the largest cable capacitance that meets the edge limit

## Setup
- Model files:
  - [`model/duet_input.inc`](model/duet_input.inc): the Duet input network as drawn on
    sheet 6. The pull-up is on the connector node, consistent with the sheet's
    V_LOW = 3.3·R_SERIES/(4.7k + R_SERIES) note.
  - [`model/open_drain.cir`](model/open_drain.cir) and
    [`model/open_drain_fault.cir`](model/open_drain_fault.cir): each contains a typical and a
    worst-case FET.
  - [`model/uart_tx.cir`](model/uart_tx.cir).
- 2N7002, two variants:
  - **typical:** onsemi's BSIM3 vendor model
    ([`2n7002_onsemi.lib`](../../shared/spice_models/2n7002_onsemi.lib)). It gives 1.8 Ω at
    V_GS = 5 V and 3.8 Ω at the MCU's 3.3 V.
  - **worst case:** a Level 1 fit to the datasheet limits
    ([`nmos_2n7002.lib`](../../shared/spice_models/nmos_2n7002.lib)). It uses V_th 2.5 V and
    7.5 Ω at V_GS = 5 V, which is about 23 Ω at 3.3 V. Vendor models describe a typical part,
    so the worst case has to be fitted.
- BAV199: Nexperia's model.
- Criteria: [`inputs/criteria.csv`](inputs/criteria.csv).

## Assumptions
- Cable capacitance is 100 pF–1 nF, roughly 1–10 m. The Duet input pin is 10 pF.
- The MCU pin is an ideal 3.3 V source behind 40 Ω.
- The worst-case Level 1 FET fit is good enough for R_DS(on) and saturation current. Its
  capacitances are fixed at the datasheet's 25 V values.

## How to reproduce
```powershell
python electrical/04-duet-io-interface/scripts/run_sims.py   # ~6 s
```

## Results
![](results/figures/open_drain.png)

R18/R19 were 470 Ω (0603). With the worst-case FET, a 24 V fault overloaded both the resistor
(180 mW) and the FET (290 mW): the FET saturated near 20 mA and nothing guaranteed which part
failed first. They are now **8.2 kΩ, 0805 (125 mW)**, and Z_CONTACT/OUT0 must go to a Duet
**non-opto input (27k pull-up)**. The fault current drops to 3.5 mA, so the resistor survives a
28.8 V fault and the FET stays far below its rating.

| Open drain, worst-case FET | 27k, 100 pF | 27k, 1 nF | 4.7k opto (not allowed) | Limit |
|---|---|---|---|---|
| V_low at Duet pin | 0.77 V | 0.77 V | 2.1 V | ≤ 0.9 V **PASS** (27k) |
| Fall to V_IL | 2.2 µs | 19.1 µs | never | info |
| Rise to V_IH | 3.7 µs | 28.8 µs | 0.4 / 1.6 µs | ≤ 100 µs **PASS** |

Asserting Z_CONTACT adds up to about 19 µs (1 nF cable) to the contact latency from study 03.
With the opto input, 8.2k in series against 4.7k never pulls the pin below V_IL.

| Open-drain fault, FET on (24 V / 28.8 V) | Typical FET (onsemi model) | Worst-case FET (fit) | Rating |
|---|---|---|---|
| Current | 2.93 / 3.51 mA | 2.92 / 3.50 mA | n/a |
| R18 power (0805) | 70 / 101 mW | 70 / 101 mW | 125 mW **PASS** |
| 2N7002 power | 0.03 / 0.04 mW | 0.21 / 0.30 mW | 225 mW **PASS** |

![](results/figures/uart_tx.png)

| UART TX | Result | Limit | |
|---|---|---|---|
| V_low at Duet pin | 0.44 V | ≤ 0.9 V | **PASS** |
| Slowest edge at 100 pF | 290 ns | ≤ 434 ns | **PASS** |
| Slowest edge at 220 / 470 / 1000 pF | 415 / 720 / 1420 ns | n/a | info |
| Largest cable C for 5 % edges | 236 pF | n/a | info |

The edge time is set by (40 Ω + 680 Ω) ‖ 4.7k ≈ 625 Ω driving the cable. At 115200 baud the
5 % criterion allows about 230 pF, roughly 2 m of typical cable. A UART samples mid-bit, so
even the 1 nF case (16 % of a bit) would most likely still work. It just has less timing
margin.

## Conclusions
- **R18 = R19 = 8.2 kΩ, 0805, 1 %, and Z_CONTACT/OUT0 wired to a Duet non-opto input only.**
  The open drain meets V_IL and the release time with any cable up to 1 nF.
- With 8.2k, neither part fails in a 24 V or 28.8 V fault, whatever the FET's threshold
  (R18 at 81 % of its 0805 rating at 28.8 V). The "resistor fails first" note on sheet 6 no
  longer applies, so update it.
- An opto input (4.7k) would not reach V_IL with 8.2k. Label the connector or the Duet config
  so these signals don't get moved to an opto input.
- UART TX meets 5 % edges up to about 230 pF of cable. Keep the Duet cable under about 2 m, or
  lower R40 if longer cables are needed. Lowering R40 raises the fault current, so recheck
  study 02 if you do.
