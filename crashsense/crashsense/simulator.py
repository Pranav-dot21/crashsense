"""Synthetic sensor-stream generator.

IMPORTANT: No real crash data is used anywhere in this project. All results come from
simulated 50 Hz phone-sensor streams whose parameters are *assumptions* (documented below).
Real-world validation is listed as the first pilot milestone in the README.
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass
from typing import List

HZ = 50
DUR_S = 14.0
EVENT_T = 8.0          # the injected event happens here
MAX_G = 16.0           # typical phone accelerometer clipping


@dataclass
class Sample:
    t: float            # seconds
    acc_g: float        # |acceleration| in g (about 1.0 at rest)
    gyro_dps: float     # |angular velocity| in deg/s
    speed_kmh: float    # GPS speed
    tilt_deg: float     # angle of the phone's gravity axis vs. its riding orientation
    gps_ok: bool = True


# Assumed conditions. vib = accelerometer noise (g), bump_* = background road bumps,
# gps_drop = probability of a GPS dropout around the event, atten = impact attenuation,
# tilt_noise = orientation noise (phone loose in a pocket is much noisier than a mount).
CONDITIONS = {
    "smooth_urban": dict(vib=0.04, bump_rate=0.03, bump_max=3.2, gps_drop=0.03, atten=1.0, tilt_noise=2.5),
    "rough_rural":  dict(vib=0.12, bump_rate=0.12, bump_max=4.8, gps_drop=0.12, atten=1.0, tilt_noise=4.0),
    "pocket_carry": dict(vib=0.03, bump_rate=0.03, bump_max=2.5, gps_drop=0.03, atten=0.7, tilt_noise=12.0),
}

# label: True = rider crash/fall that SHOULD raise an alert
SCENARIOS = {
    "normal_ride": False,
    "pothole": False,
    "speed_breaker": False,
    "hard_braking": False,
    "phone_drop_stationary": False,
    "phone_falls_while_riding": False,   # hard negative: looks like a crash to a phone-only system
    "crash_highspeed": True,
    "crash_lowspeed_fall": True,
    "crash_rider_moves_phone": True,
}


def _bump(acc: List[float], i: int, peak: float) -> None:
    for k in range(4):
        if 0 <= i + k < len(acc):
            acc[i + k] = max(acc[i + k], 1 + (peak - 1) * (0.55 ** k))


def generate(scenario: str, condition: str = "smooth_urban", seed: int | None = None) -> List[Sample]:
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario {scenario!r}")
    rng = random.Random(seed)
    c = CONDITIONS[condition]
    n = int(DUR_S * HZ)
    te = int(EVENT_T * HZ)

    stationary = scenario == "phone_drop_stationary"
    if scenario == "crash_lowspeed_fall":
        cruise = rng.uniform(12, 25)
    elif stationary:
        cruise = rng.uniform(0, 2)
    else:
        cruise = rng.uniform(25, 70)

    acc, gyro, speed, tilt = [], [], [], []
    for i in range(n):
        t = i / HZ
        acc.append(1.0 + rng.gauss(0, c["vib"]))
        gyro.append(abs(rng.gauss(0, 6)) + c["vib"] * 40)
        base = cruise + (3 * math.sin(t / 2.3) if cruise > 5 else 0)
        speed.append(max(0.0, base + rng.gauss(0, 0.8)))
        tilt.append(rng.gauss(0, c["tilt_noise"]))

    # background road bumps (never at the event)
    if not stationary:
        for sec in range(int(DUR_S)):
            if rng.random() < c["bump_rate"]:
                i = sec * HZ + rng.randrange(HZ)
                if abs(i - te) > HZ:
                    _bump(acc, i, rng.uniform(1.5, c["bump_max"]))

    atten = c["atten"]

    def decay_speed(duration_s: float, final: float = 0.0):
        d = max(1, int(duration_s * HZ))
        start = speed[te]
        for k in range(n - te):
            f = min(1.0, k / d)
            speed[te + k] = max(0.0, start * (1 - f) + final * f + rng.gauss(0, 0.3))

    def settle(from_i: int, final_tilt: float, still_vib: float = 0.012):
        for i in range(from_i, n):
            acc[i] = 1.0 + rng.gauss(0, still_vib)
            gyro[i] = abs(rng.gauss(0, 1.5))
            tilt[i] = final_tilt + rng.gauss(0, 0.8)

    def tumble(dur_s: float, scale: float):
        d = int(dur_s * HZ)
        for k in range(4, d):          # first 4 samples keep the impact spike
            f = 1 - k / d
            acc[te + k] = max(0.2, 1.0 + rng.gauss(0, 0.6 * f))
            gyro[te + k] = rng.uniform(150, 500) * f * scale
        return te + d

    sign = rng.choice([-1, 1])

    if scenario == "pothole":
        _bump(acc, te, rng.uniform(3.5, 7.0) * (atten if atten < 1 else 1))
        for k in range(10):
            tilt[te + k] += 10 * (1 - k / 10)
    elif scenario == "speed_breaker":
        _bump(acc, te, rng.uniform(2.0, 3.6))
    elif scenario == "hard_braking":
        d = int(rng.uniform(2.5, 4.0) * HZ)
        start = speed[te]
        for k in range(n - te):
            f = min(1.0, k / d)
            speed[te + k] = max(0.0, start * (1 - f) + rng.gauss(0, 0.3))
            if k < d:
                acc[te + k] += 0.3 * rng.random()
                tilt[te + k] += 8
    elif scenario == "phone_drop_stationary":
        peak = min(MAX_G, rng.uniform(5, 12))
        _bump(acc, te, peak)
        e = tumble(0.4, 1.0)
        settle(e, sign * rng.uniform(20, 170))
        for i in range(te, n):
            speed[i] = 0.0
    elif scenario == "phone_falls_while_riding":
        peak = min(MAX_G, rng.uniform(5, 10))
        _bump(acc, te, peak)
        e = tumble(0.6, 0.8)
        decay_speed(rng.uniform(1.0, 2.0))
        settle(e, sign * rng.uniform(20, 170))
    elif scenario in ("crash_highspeed", "crash_rider_moves_phone"):
        peak = min(MAX_G, rng.uniform(6, 20)) * atten
        _bump(acc, te, peak)
        e = tumble(1.5, 1.0)
        decay_speed(rng.uniform(1.0, 2.5))
        final_tilt = sign * rng.uniform(60, 110)
        settle(e, final_tilt)
        if scenario == "crash_rider_moves_phone":
            for i in range(te + 3 * HZ, n):       # phone picked up after ~3 s
                acc[i] = 1.0 + rng.gauss(0, 0.25)
                gyro[i] = rng.uniform(30, 90)
                tilt[i] = final_tilt + rng.gauss(0, 20)
                speed[i] = rng.uniform(2, 5)
    elif scenario == "crash_lowspeed_fall":
        peak = min(MAX_G, rng.uniform(3.6, 7.0)) * atten
        _bump(acc, te, peak)
        e = tumble(0.8, 0.5)
        decay_speed(rng.uniform(0.5, 1.2))
        settle(e, sign * rng.uniform(50, 95))

    # pocket carry: orientation is unreliable
    # GPS dropout around the event (tunnels, flyovers, rural canopy): speed freezes at last value
    gps_flags = [True] * n
    if rng.random() < c["gps_drop"]:
        a, b = te - 3 * HZ, te + 6 * HZ
        frozen = cruise
        for i in range(max(0, a), min(n, b)):
            gps_flags[i] = False
            speed[i] = frozen

    return [
        Sample(t=i / HZ, acc_g=min(MAX_G, acc[i]), gyro_dps=gyro[i], speed_kmh=speed[i],
               tilt_deg=tilt[i], gps_ok=gps_flags[i])
        for i in range(n)
    ]
