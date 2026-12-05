# 01: Prox input filter

**Domain:** electrical
**Tool(s):** ngspice 47, Python 3.13 (numpy / matplotlib / spicelib)
**Owner:** [@Mthanson1](https://github.com/Mthanson1)
**Status:** in progress

## Goal
Check the inductive-proximity sensor channel on the ADAM Calibration Board V2 (schematic sheets
4 and 7). The chain is 8.2k/1.8k divider → Rs (1 kΩ on the + leg, 2.49 kΩ on the − leg) →
Ccm/Cdiff → ADS1220. This study checks:

1. **Anti-aliasing:** attenuation at the ADS1220 modulator frequency (256 kHz) is
   **≥ 50 dB** across component tolerances.
2. **CM-to-DM conversion:** a 10 mV common-mode disturbance between the sensor return
   and ADC ground converts to less differential signal than the ADC noise (3.89 µVrms).
   That puts the limit at **≤ −68.2 dB**. It is checked at 60 Hz, where the ADC's 20 SPS
   50/60 Hz notch gets credit, and at 400 kHz, the buck frequency, where the analog filter
   gets no help.
3. **Settling:** time to settle after a 0 → 10 V sensor step, for the filter alone and with
   the sensor modeled as a first-order lag (informational).
4. **DC error budget:** error in µm of target distance along the sensor's
   output curve, before and after a two-point calibration. The requirement is
   **≤ 5 µm after calibration**. Also checks that the sensor's 10.7 V no-metal output
   fits in the ADC range.
5. **Re-homing:** latency, dip-minimum repeatability and CM-to-DM conversion against the
   ADS1220 data rate, for X/Y re-homing on a moving sweep (see below).

## Setup
- Model files:
  - [`model/prox_filter.inc`](model/prox_filter.inc): one channel (CH0) as a subcircuit. It
    uses R14, R15, R34, R36, C26, C28 and C27 from
    [`shared/board/adam_cal_v2_1.csv`](../../shared/board/adam_cal_v2_1.csv).
  - [`model/ac_mc.cir`](model/ac_mc.cir): two copies of the channel, one driven
    differentially and one by a ground offset.
  - [`model/step.cir`](model/step.cir): 0 → 10 V step through a first-order sensor lag.
- Monte Carlo: 500 runs, each part uniform within its tolerance. That is ±0.1 % for the
  divider, ±0.1 % for Rs (precision), and ±2 % for Ccm (C0G) and ±5 % for Cdiff (X7R, the only 100 nF
  option JLC stocks).
  X7R also drifts with temperature and DC bias (a few % over ±10 K at ≤ 2 V). That is not
  modelled. Cdiff is shared by both legs, so it moves only the DM corner, not the DC gain or the
  CM-to-DM balance.
- ADC settings for the noise and error terms: normal mode, 20 SPS, gain 1, **PGA bypassed**.
  The bypass is required because AINN sits at AVSS (V_SENSE− is GND). Datasheet values with
  table and page references are in [`inputs/ads1220.csv`](inputs/ads1220.csv).
- Sensor curve: [`inputs/prox_sensor_curve.csv`](inputs/prox_sensor_curve.csv) is the Steel
  FE360 curve, digitized by eye (±0.1 V) from the DW-AS-509-M12-309 typical curves. FE360 is
  the standard rating target. The datasheet plot is for a variant whose output saturates at 5.78 V; the sensor in the logs
  maps the same range to about 10.7 V, so the curve is scaled by 10.7/5.78 (1.85). FE360 has
  not reached saturation by 6 mm (5.05 V, 9.35 V scaled); the curve is not extrapolated past
  6 mm. The plot's second "4.00" x-axis label is a datasheet typo for 5.00.
- Criteria and assumptions: [`inputs/criteria.csv`](inputs/criteria.csv). Re-homing inputs:
  [`inputs/rehoming.csv`](inputs/rehoming.csv) (bench values) and
  [`inputs/ads1220_filter.csv`](inputs/ads1220_filter.csv) (digital filter, read from the
  datasheet plots).

## Assumptions
- The sensor output is a voltage source behind a first-order lag. Its 10–90 % rise is the
  datasheet's 1 ms response time, so τ = 1 ms / ln 9 = 0.455 ms. The datasheet doesn't say how
  it defines response time, so this is an assumption.
- The sensor output has no source impedance. The sensor return equals board GND at the connector.
- The ADS1220 inputs are modeled as 5 pF each. The input current (≤ 15 nA, read from the
  axis limits of datasheet Fig 6-21 to 6-24) and the BAV199 leakage (5 nA) only enter the
  error budget. The clamp diodes' ~2 pF is negligible next to 10 nF.
- **The sensor's no-metal output is taken as 10.7 V.** The datasheet gives a ~10 V maximum
  output, and `dip_analysis.py` and the STM32 channel (flat at 10.66 V) agree. The rig's
  ADS1220 read 15.68 V, which a 0–10 V sensor can't output, so its absolute scale (3.231:1
  divider, AVDD assumed 5.0 V) is suspect. Its shape is still used: every ADS1220 voltage
  (dip 10.18 V, curvature, fit residual) is rescaled by 10.7/15.68. Measure the no-metal output
  with a DMM, and the rig divider and AVDD, to confirm.
- The noise tables were measured at AVDD = 3.3 V. This board runs the prox ADC at 5 V.
- **The real sensor's curve has the same shape as the datasheet's FE360 curve, scaled to its
  10.7 V no-metal output.** The sweep data (prox-sensor-test
  Final-Sweep-Bad-Driver-261115-185349, ADS1220 channel) shows the scale
  but not the distance axis, because steps/mm is not in hand. The closest point in the sweep,
  6.95 V (rescaled), maps to about 3.9 mm on the scaled curve. **The target is H2 tool steel.** It is
  ferromagnetic like FE360, so the FE360 curve is the right stand-in. Non-ferrous targets would
  change the slope a lot; copper and aluminium saturate by 2.2 mm.
- Divider resistors are either the standard 1 % thick film at 100 ppm/K, or the 0.1 %
  precision option at 25 ppm/K (typical thin film, assumed). Neither assumes tracking. The lab
  temperature changes by ±10 K between calibration and use.
- The AC Monte Carlo varies each part uniformly within its board-CSV tolerance: R14/R15 and
  R34/R36 at 0.1 %, C26/C28 at 2 %, C27 at 5 %. The 1 % divider column in the DC budget is a comparison
  only (`resistor_tol_standard` in criteria.csv).

## How to reproduce
From the repo root with the venv active and ngspice installed (see the top-level README):

```powershell
python electrical/01-prox-input-filter/scripts/run_sims.py      # AC and step sims, ~1 min
python electrical/01-prox-input-filter/scripts/error_budget.py  # DC error budget
python electrical/01-prox-input-filter/scripts/rehoming.py      # re-homing vs data rate
```

Each script prints a pass/fail table and writes it to `results/summary_*.csv` (not committed).
Each exits non-zero if any criterion fails.

## Results
![](results/figures/prox_filter_ac.png)

| Criterion | Result | Limit | |
|---|---|---|---|
| DM −3 dB corner (nominal / MC range) | 305 Hz / 291–321 Hz | n/a | info |
| Attenuation at 256 kHz, MC worst | 58.1 dB | ≥ 50 dB | **PASS** |
| CM-to-DM at 400 kHz, nominal / MC worst | −107.3 / −89.6 dB | ≤ −68.2 dB | **PASS** |
| CM-to-DM at 60 Hz, analog only (nominal / MC worst) | −85.7 / −68.1 dB | n/a | info |
| CM-to-DM at 60 Hz with 20 SPS notch, MC worst | −158.0 dB | ≤ −68.2 dB | **PASS** |
| Settling to 0.1 % / 16 bit, filter only | 3.60 / 5.78 ms | n/a | info |
| Settling to 0.1 % / 16 bit, sensor lag + filter | 4.53 / 6.79 ms | n/a | info |

The dashed curves show the original R36 = 1 kΩ. With it the corner was 432 Hz, settling to
0.1 % took 2.55 ms, and CM-to-DM at 400 kHz was −59.0 dB nominal. That **failed** the −68.2 dB
limit by about 10 dB.

**The CM conversion came from the circuit's asymmetry, not from part tolerances.** The divider
puts R14‖R15 = 1.48 kΩ in series with the + leg only. With R36 = 1 kΩ, moving each part to its
tolerance limit shifted the 400 kHz conversion by less than 1 dB, so tighter Ccm matching would
not have helped. **R36 = R39 = 2.49 kΩ** (≈ Rs + R14‖R15 = 2.48 kΩ; a standard E96 value,
which the 0.1 % thin-film series comes in) balances the legs. Now that the legs match, the
tolerances do set the result: the MC worst case is 18 dB worse than nominal, but still has
21 dB of margin at 400 kHz. The costs are the lower 305 Hz corner and 1 ms more settling.

The ADS1220 digital filter would add rejection at 400 kHz on top of this, because 400 kHz is
112 kHz from the nearest multiple of f_mod. The datasheet gives no figure to credit, so the
check uses the analog filter alone.

![](results/figures/prox_filter_step.png)

The sensor lag adds about 1 ms to settling, roughly its own 10–90 % rise time. Together they
settle to 0.1 % in 4.5 ms. That is fine for static calibration. On a moving sweep it shows up
as delay, which the re-homing section accounts for.

![](results/figures/prox_error_vs_distance.png)

| Error budget, worst-case sum | 1 % thick film | 0.1 % thin film | Limit |
|---|---|---|---|
| Uncalibrated, steepest point (1.8 mm, 2.6 V/mm) | 16.3 µm | 3.8 µm | info |
| After calibration, steepest point | 1.99 µm **PASS** | 0.95 µm **PASS** | ≤ 5 µm |
| After calibration, measured dip (6.95 V, ~3.9 mm, 1.9 V/mm) | **7.6 µm FAIL** | 3.1 µm **PASS** | ≤ 5 µm |
| Distance range meeting 5 µm after calibration | 0–3.3 mm | 0–4.7 mm | info |
| Max V_IN inside ADC range (worst-case divider and reference) | 11.18 V **PASS** | 11.34 V **PASS** | ≥ 10.7 V |

![](results/figures/prox_error_budget.png)

The sensor curve makes the budget depend on distance. Error is smallest where the curve is
steepest, and grows quickly as it flattens toward saturation. After calibration, the divider's
untracked resistor drift is the largest term. The ADC's own terms stay under about 1 µm at the
steepest point, led by reference drift.

**The divider was changed so the ADC reads the full sensor output.** With the original
7.5k/1.8k divider and the 2.048 V internal reference, the worst-case channel clipped at
10.40 V (1 %) or 10.55 V (0.1 %), below the sensor's ~10.7 V no-metal output. R14 = R16 =
8.2 kΩ with R15 = R17 = 1.8 kΩ clips at 11.34 V worst case with 0.1 % parts (6 % headroom).
R36/R39 moved with R14‖R15 to 2.49 kΩ. Error in µm barely changed, because every term scales
with full scale.

## Use for X/Y toolhead re-homing
A second use for this channel: after a toolhead or workpiece change, the Duet sweeps the tool
past the sensor. On pass 1 the STM32 records the dip. On pass 2 it signals the Duet (GPIO,
active low) when the tool is at the dip minimum. The result is a lateral position, measured
relative to the last calibration, while the tool is moving. Most of the DC error budget above
cancels, because both passes happen within seconds on the same hardware. What matters is:

- **Latency bias, Δx = v · τ.** τ is the sensor lag (0.455 ms), the RC filter (0.51 ms group
  delay, from SPICE) and one ADS1220 data period. The constant part cancels between forward and
  reverse passes. Sample-phase jitter of up to one data period (rms T/√12) does not.
- **Repeatability of the minimum.** The slope is zero at the minimum, so a trigger on
  "V = stored minimum" is set off by noise and gives an error of roughly √(2σ_V/k), where k is
  the curvature. A parabola fitted to the bottom of the dip averages many samples instead.
- **CM-to-DM without the 50/60 Hz notch.** Above 20 SPS the notch is gone, and between its
  nulls the digital filter's sidelobes only reach −7 to −11 dB (datasheet Fig 8-19 to 8-22).
  The check gives no digital credit below the first null and the worst plotted sidelobe above
  it. The limit is the ADC noise at that data rate.

The bench inputs come from one log, Final-Sweep-Bad-Driver-261115-185349 (ADS1220 at
1 kSPS, no input filter, 50 steps/s), in [`inputs/rehoming.csv`](inputs/rehoming.csv):

- k = 1.11 mV/step² (parabola within 15 steps of the minimum) and dip depth = 3.75 V
  (10.7 V down to 6.95 V), from the ADS1220 channel rescaled by 10.7/15.68. The STM32 channel
  is not used: it clips at 10.66 V.
- **The log has no dwells,** so there is no stationary noise. The bench noise is the 34 mV rms
  residual of the parabola fit. That includes step ringing, so it is an upper bound.
- The speed is 50 steps/s (1.25 mm/s, `STEPPER_MAX_SPEED` in `RigConfig.h`), read from
  position vs time. Steps convert to µm with a 5 mm lead screw at 200 full steps/rev:
  25 µm/step.

ADC noise is datasheet Table 7-3 (gain 1, PGA disabled), in
[`inputs/ads1220_noise.csv`](inputs/ads1220_noise.csv). It stops at 1000 SPS, the highest
normal-mode rate.

**The step count is commanded, not measured.** The rig drives the stepper open loop, full
step, through an L298N in voltage mode. Missed steps are not seen, and a full step at low
speed rings around its target. So k and every bench number in µm carry that error. The
Final-Sweep log was also taken with a driver that was known to misbehave.

![](results/figures/prox_rehoming.png)

| Data rate | Latency | Bias at 1.25 mm/s | Threshold trigger, ADC noise | Fit + jitter at 1.25 mm/s, ADC noise |
|---|---|---|---|---|
| 20 SPS | 51.0 ms | 64 µm | 4.9 µm | 18 µm |
| 45 SPS | 23.2 ms | 29 µm | 6.6 µm | 8.0 µm |
| 90 SPS | 12.1 ms | 15 µm | 7.3 µm | 4.0 µm |
| 175 SPS | 6.7 ms | 8.4 µm | 9.0 µm | 2.1 µm |
| 330 SPS | 4.0 ms | 5.0 µm | 11 µm | 1.1 µm |
| 600 SPS | 2.6 ms | 3.3 µm | 13 µm | 0.60 µm |
| 1000 SPS | 2.0 ms | 2.5 µm | 15 µm | 0.36 µm |

Bias and jitter scale with sweep speed; the fit term scales with its square root.

| Data rate | CM-to-DM worst, incl. digital filter (at) | 60 Hz, no notch | Limit (ADC noise / 10 mV) | R36 = 1 kΩ (before) |
|---|---|---|---|---|
| 330 SPS | −74.1 dB (331 Hz) **PASS** | −85.7 dB **PASS** | ≤ −54.8 dB | −32.3 dB |
| 600 SPS | −72.5 dB (603 Hz) **PASS** | −85.7 dB **PASS** | ≤ −51.9 dB | −29.8 dB |
| 1000 SPS | −71.9 dB (1.0 kHz) **PASS** | −85.7 dB **PASS** | ≤ −48.4 dB | −28.7 dB |

- **Below about 100 SPS, timing dominates.** Jitter alone is 18 µm rms at 20 SPS and
  1.25 mm/s. From 330 SPS up, the fitted minimum repeats to about 1 µm.
- **A threshold trigger gets worse as the data rate rises,** because it uses one noisy sample
  at the flat bottom of the dip. The fit gets better, because it averages more samples.
- **With R36 = 2.49 kΩ the channel passes at every data rate by 19–24 dB.** With the original
  1 kΩ it would have failed by about 20 dB at every rate above 20 SPS.
- **Keep the differential RC filter.** The digital filter's response repeats around f_mod
  (256 kHz), and the RC is the only anti-aliasing protection there. Its 0.5 ms delay is about the
  same as the sensor's and small next to the ADC's data period.
- **Even at the 34 mV bench noise, a parabola fit predicts 0.8 µm at 1 kSPS.** The same log
  shows 60 µm (2.4 steps) of scatter between sweeps (`dip_analysis.py`, forward passes). So
  the scatter does not come from voltage noise. It is mechanical: missed steps, ringing or the
  L298N drive. A threshold trigger at the bench noise would add 195 µm on its own.
- In the same log the STM32's 12-bit ADC finds the minimum within 0.08 steps (2 µm) of the
  ADS1220. Its voltages clip at 10.66 V, but a vertex position doesn't depend on scale, so the ADC
  channel is not what limits position on the rig.

## Conclusions
- **Schematic v2.1 carries these values** (and so does the board CSV):
  - **R14 = R16 = 8.2 kΩ, 0.1 %, ≤ 25 ppm/K** (were 7.5 kΩ, 1 %).
  - **R15 = R17 = 1.8 kΩ, 0.1 %, ≤ 25 ppm/K** (were 1 %).
  - **R36 = R39 = 2.49 kΩ, 0.1 %** (were 1 kΩ). R36/R39 must equal Rs + R14‖R15; change them
    together with the divider. Every CM-to-DM PASS above depends on the R36/R39 balance, at 20 SPS and at the re-homing data rates.
  If a different value goes on the board, set it
  in [`shared/board/adam_cal_v2_1.csv`](../../shared/board/adam_cal_v2_1.csv) and rerun the sims.
  Confirm on hardware by measuring with the buck running.
- **The ADC range now passes:** the channel clips at 11.34 V worst case against the sensor's
  ~10.7 V no-metal output. Confirm that output with a DMM; the 8.2k divider depends on it.
- Anti-aliasing passes with 8 dB of margin across tolerances.
- **5 µm is met at 0–4.7 mm with the 0.1 % thin-film divider** (0–3.3 mm with 1 %). The recorded
  sweep's closest point (~3.9 mm) is inside the 0.1 % range and outside the 1 % one.
- Run measurements as close to the target as the setup allows (the steepest part of the
  curve, near 1.5–2 mm), and keep away from saturation.
- For re-homing, run the ADS1220 at 330 SPS or faster, keep the RC filter, find the minimum
  with a parabola fit rather than a threshold, and average forward and reverse passes to
  cancel the latency bias. Signal the Duet on GPIO rather than UART.
- Next steps:
  - Measure the dip curvature on the real machine (Duet, closed-loop or microstepped axis),
    so k and the scatter no longer depend on the open-loop L298N step count.
  - Log a stationary dwell with the board's RC filter fitted, to get a real noise figure in
    place of the 50 mV fit residual.
  - Find the mechanical source of the 60 µm scatter on the rig. The fitted minimum shifts about 5 steps
    over sweeps 3–5, and the ADS1220 and the STM32 ADC agree on the shift.
