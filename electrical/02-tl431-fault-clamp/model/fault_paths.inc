* Every clamped input shorted to node `fault` (+24 V onto the connector pins), each through its
* series resistance into a BAV199 (SOT-23 series pair) clamping to `rail` and GND.
* Prox CH0 (sheet 4/7): fault on the sensor output pin, divider, then Rs to the clamp node.
R14 fault s0 {R14}
R15 s0 0 {R15}
R34 s0 c0 {R34}
D14h c0 rail BAV199
D14l 0 c0 BAV199
* Prox CH1
R16 fault s1 {R16}
R17 s1 0 {R17}
R37 s1 c1 {R37}
D15h c1 rail BAV199
D15l 0 c1 BAV199
* UART TX (sheet 8): MCU pin left out (worst case for node voltage; see README).
R40 fault ctx {R40}
D17h ctx rail BAV199
D17l 0 ctx BAV199
* UART RX: PA10 assumed 5 V-tolerant (no internal diode to VDD).
R41 fault crx {R41}
D20h crx rail BAV199
D20l 0 crx BAV199
