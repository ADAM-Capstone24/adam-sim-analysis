"""Prox channel for X/Y re-homing: latency, dip-minimum repeatability and CM rejection.

    python electrical/01-prox-input-filter/scripts/rehoming.py

The Duet sweeps the tool past the sensor and the STM32 reports when it is at the dip minimum.
The dip curvature and speeds are in rig steps (bench data); results are converted to um with
the rig's 25 um full step. The step count is commanded, so missed steps are not seen.

Model:
- Latency: sensor lag + RC group delay (from SPICE) + one ADS1220 data period. The sensor is a
  first-order lag whose 10-90 % rise is the datasheet response time, so its delay is
  tau = response / ln(9). One period
  is the time to the next DRDY with single-cycle settling; it is used as the mean ADC delay.
  The phase of the event within the period is random, so the delay jitters uniformly over one
  period (rms = T / sqrt(12)). Bias = v * latency. It cancels between forward and reverse passes.
- Near the minimum the dip is V = V_min + k/2 * x^2.
  Threshold trigger (fire when V reaches the stored minimum): noise moves the effective
  threshold by about sigma_V, so the crossing lands at sqrt(2 * sigma_V / k) from the minimum.
  Parabola fit over +/- w with N samples: sigma_x0 = sigma_V / (k * sqrt(sum x^2)),
  sum x^2 ~ N * w^2 / 3. w spans the bottom fit_frac of the dip depth.
- ADC noise is datasheet Table 7-3 (normal mode, gain 1, PGA disabled), up to 1000 SPS, the
  highest normal-mode rate. Between table rates it is interpolated on log-log axes.
- Digital filter: 0 dB credit below its first null, the worst plotted sidelobe above it
  (inputs/ads1220_filter.csv, read from the datasheet plots). The 50/60 Hz notch is lost above
  20 SPS, so 60 Hz gets no digital credit.

Writes results/summary_rehoming.csv and results/figures/prox_rehoming.png. Exits non-zero on FAIL.
"""
import csv
import sys

import matplotlib.pyplot as plt
import numpy as np

from adam_common import (
    apply_style,
    check,
    load_parts,
    load_specs,
    save_figure,
    study_paths,
    write_summary,
)
from adam_common.spice import run_ngspice, trace

P = study_paths(__file__)
ADS = load_specs(P["inputs"] / "ads1220.csv")
CRIT = load_specs(P["inputs"] / "criteria.csv")
RH = load_specs(P["inputs"] / "rehoming.csv")
PARTS = load_parts()


def load_filter_table():
    """Data rate -> (first null Hz, worst sidelobe dB) read from the datasheet plots."""
    with open(P["inputs"] / "ads1220_filter.csv", newline="") as fh:
        return {float(r["data_rate"]): (float(r["first_null"]), float(r["sidelobe_max"]))
                for r in csv.DictReader(fh)}


def divider_gain():
    R13, R14 = PARTS["R13"]["value"], PARTS["R14"]["value"]
    return (R13 + R14) / R14


def load_noise_table():
    """Data rates (SPS) and ADS1220 rms noise at the ADC input (V), from Table 7-3."""
    with open(P["inputs"] / "ads1220_noise.csv", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return (np.array([float(r["data_rate"]) for r in rows]),
            np.array([float(r["noise_rms"]) for r in rows]))


NOISE_RATES, NOISE_RMS = load_noise_table()


def adc_noise(rate):
    """ADS1220 rms noise at the ADC input (V), interpolated log-log between table rates."""
    return np.exp(np.interp(np.log(rate), np.log(NOISE_RATES), np.log(NOISE_RMS)))


def ac_responses(raw):
    f = np.real(trace(raw, "frequency"))
    h_dm = trace(raw, "v(a_p)") - trace(raw, "v(a_n)")
    h_cm = trace(raw, "v(b_p)") - trace(raw, "v(b_n)")
    return f, h_dm, h_cm


def group_delay_dc(f, h):
    """Low-frequency group delay (s) from the phase slope of h."""
    phase = np.unwrap(np.angle(h))
    tau = -np.gradient(phase, 2 * np.pi * f)
    return tau[np.searchsorted(f, 10.0)]


def worst_cm_with_digital(f, h_cm, first_null, sidelobe_db):
    """Worst CM-to-DM (dB) over frequency after the digital filter, and where it occurs."""
    cm_db = 20 * np.log10(np.abs(h_cm))
    digital_db = np.where(f < first_null, 0.0, sidelobe_db)
    total = cm_db + digital_db
    i = np.argmax(total)
    return total[i], f[i]


def threshold_error(sigma_v, k):
    return np.sqrt(2 * sigma_v / k)


def fit_error(sigma_v, k, rate, speed):
    """Vertex repeatability (steps) of a parabola fitted to the bottom of the dip."""
    w = np.sqrt(2 * RH["fit_frac"] * RH["dip_depth"] / k)
    n = 2 * w * rate / speed
    return sigma_v / (k * np.sqrt(n * w**2 / 3))


def jitter_error(rate, speed):
    return speed / (rate * np.sqrt(12))


def to_um(steps):
    return steps * RH["mm_per_step"] * 1e3


def plot(rates, sens_v_adc, sens_v_bench, tau_fixed):
    speed = RH["speed"]
    k = RH["k_curv"]
    jitter = jitter_error(rates, speed)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7, 7), sharex=True)
    ax1.loglog(rates, to_um(speed * (tau_fixed + 1 / rates)), label="bias")
    ax1.loglog(rates, to_um(jitter), "--", label="jitter rms")
    ax1.set_title(f"Sweep at {speed:.0f} steps/s", fontsize=10)
    ax1.set_ylabel("Position error [µm]")
    ax1.legend(fontsize=8)

    ax2.loglog(rates, to_um(np.hypot(fit_error(sens_v_adc, k, rates, speed), jitter)),
               label="fit + jitter, ADC noise")
    ax2.loglog(rates, to_um(np.hypot(fit_error(sens_v_bench, k, rates, speed), jitter)), "--",
               label="fit + jitter, bench noise")
    ax2.loglog(rates, to_um(threshold_error(sens_v_adc, k)), ":", c="k",
               label="threshold, ADC noise")
    ax2.loglog(rates, np.full_like(rates, to_um(threshold_error(sens_v_bench, k))), "-.", c="k",
               label="threshold, bench noise")
    ax2.set_xlabel("ADS1220 data rate [SPS]")
    ax2.set_ylabel("Minimum repeatability, 1 sigma [µm]")
    ax2.legend(fontsize=8)
    save_figure(fig, P["figures"] / "prox_rehoming")


def main():
    apply_style()
    out = P["results"]
    gain = divider_gain()
    k = RH["k_curv"]

    f, h_dm, h_cm = ac_responses(run_ngspice(P["model"] / "ac_mc.cir", out, name="ac_rehoming"))
    _, _, h_cm_old = ac_responses(run_ngspice(P["model"] / "ac_mc.cir", out,
                                              params={"R26": CRIT["r26_original"]},
                                              name="ac_rehoming_old"))
    tau_rc = group_delay_dc(f, h_dm)
    tau_fixed = CRIT["sensor_response"] / np.log(9) + tau_rc

    rows = [check("RC group delay", tau_rc * 1e3, "ms")]
    for rate in NOISE_RATES:
        rate = int(rate)
        latency = tau_fixed + 1 / rate
        sigma_v = adc_noise(rate) * gain
        rows += [
            check(f"{rate} SPS: latency", latency * 1e3, "ms"),
            check(f"{rate} SPS: bias at {RH['speed']:.0f} steps/s",
                  to_um(RH["speed"] * latency), "um"),
            check(f"{rate} SPS: threshold trigger error, ADC noise",
                  to_um(threshold_error(sigma_v, k)), "um"),
            check(f"{rate} SPS: fit repeatability at {RH['speed']:.0f} steps/s, ADC noise",
                  to_um(np.hypot(fit_error(sigma_v, k, rate, RH["speed"]),
                                 jitter_error(rate, RH["speed"]))), "um"),
        ]
    rate_bench = 1000.0
    rows += [
        check("1 kSPS: threshold trigger error, bench noise",
              to_um(threshold_error(RH["noise_bench"], k)), "um"),
        check(f"1 kSPS: fit repeatability at {RH['speed']:.0f} steps/s, bench noise",
              to_um(np.hypot(fit_error(RH["noise_bench"], k, rate_bench, RH["speed"]),
                             jitter_error(rate_bench, RH["speed"]))), "um"),
    ]

    # A v_cm disturbance must convert to less than the ADC rms noise at the same data rate.
    cm_60_db = 20 * np.log10(np.abs(np.interp(CRIT["f_line"], f, np.abs(h_cm))))
    for rate, (first_null, sidelobe_db) in load_filter_table().items():
        limit = 20 * np.log10(adc_noise(rate) / CRIT["v_cm"])
        worst, f_worst = worst_cm_with_digital(f, h_cm, first_null, sidelobe_db)
        worst_old, _ = worst_cm_with_digital(f, h_cm_old, first_null, sidelobe_db)
        rows += [
            check(f"{rate:.0f} SPS: CM-to-DM worst incl. digital filter", worst, "dB", max=limit),
            check(f"{rate:.0f} SPS: frequency of worst CM-to-DM", f_worst, "Hz"),
            check(f"{rate:.0f} SPS: CM-to-DM at 60 Hz (no notch)", cm_60_db, "dB", max=limit),
            check(f"{rate:.0f} SPS: CM-to-DM worst, R26 = 1 kOhm (before)", worst_old, "dB"),
        ]

    rates = np.geomspace(NOISE_RATES[0], NOISE_RATES[-1], 50)
    plot(rates, adc_noise(rates) * gain, RH["noise_bench"], tau_fixed)
    if not write_summary(rows, out / "summary_rehoming.csv"):
        sys.exit(1)


if __name__ == "__main__":
    main()
