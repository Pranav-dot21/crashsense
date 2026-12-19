"""Streaming crash detector: multi-signal evidence scoring (no ML model, fully explainable)."""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass, field
from statistics import median, pstdev
from typing import Deque, Dict, List, Optional

from .simulator import HZ, Sample


@dataclass
class Config:
    impact_g: float = 4.0            # gate: nothing below this is ever considered
    min_riding_kmh: float = 8.0      # must have been riding before impact
    stopped_kmh: float = 5.0         # speed after impact that counts as "stopped"
    continues_ratio: float = 0.6     # speed_after >= ratio * speed_before => ride continues (reject)
    tilt_change_deg: float = 45.0
    still_acc_std_g: float = 0.06
    still_gyro_dps: float = 12.0
    post_window_s: float = 5.0       # evaluate this long after impact
    eval_from_s: float = 3.0         # settled-state window = [t0+3s, t0+5s]
    w_speed_drop: float = 2.0
    w_tilt: float = 1.5
    w_still: float = 1.0
    threshold_gps: float = 3.0       # points needed when GPS is healthy
    threshold_nogps: float = 2.5     # points needed when GPS is unavailable (tilt + still only)


@dataclass
class CrashEvent:
    t_impact: float
    peak_g: float
    pre_speed_kmh: Optional[float]
    score: float
    confidence: float
    severity: str
    evidence: Dict[str, bool] = field(default_factory=dict)


def severity_label(peak_g: float, pre_speed: Optional[float]) -> str:
    """Indicative only. NOT a clinical triage score."""
    v = pre_speed if pre_speed is not None else 0.0
    if peak_g >= 10 or v >= 50:
        return "HIGH"
    if peak_g >= 6 or v >= 30:
        return "MEDIUM"
    return "LOW"


class CrashDetector:
    def __init__(self, cfg: Optional[Config] = None):
        self.cfg = cfg or Config()
        self.buf: Deque[Sample] = deque(maxlen=int(HZ * 10))
        self._pending: Optional[dict] = None
        self.last_decision: Optional[str] = None   # human-readable reason, useful for the demo

    def process(self, s: Sample) -> Optional[CrashEvent]:
        self.buf.append(s)
        cfg = self.cfg
        if self._pending is None:
            if s.acc_g >= cfg.impact_g:
                pre = [x for x in self.buf if s.t - 3.0 <= x.t < s.t - 0.3]
                self._pending = dict(t0=s.t, peak=s.acc_g, pre=pre)
            return None
        p = self._pending
        if s.t - p["t0"] <= 0.3:
            p["peak"] = max(p["peak"], s.acc_g)
        if s.t - p["t0"] >= cfg.post_window_s:
            self._pending = None
            return self._evaluate(p)
        return None

    def _evaluate(self, p: dict) -> Optional[CrashEvent]:
        cfg = self.cfg
        t0, peak, pre = p["t0"], p["peak"], p["pre"]
        post = [x for x in self.buf if t0 + cfg.eval_from_s <= x.t <= t0 + cfg.post_window_s]
        if len(pre) < HZ or len(post) < HZ:
            self.last_decision = "ignored: not enough data around the impact"
            return None

        gps_ok = (sum(x.gps_ok for x in pre) / len(pre) >= 0.8 and
                  sum(x.gps_ok for x in post) / len(post) >= 0.8)
        pre_speed = median(x.speed_kmh for x in pre) if gps_ok else None
        post_speed = median(x.speed_kmh for x in post) if gps_ok else None

        ev: Dict[str, bool] = {}
        score = 0.0
        if gps_ok:
            if pre_speed < cfg.min_riding_kmh:
                self.last_decision = f"ignored: {peak:.1f} g spike but phone was not moving (dropped/handled)"
                return None
            if post_speed >= cfg.continues_ratio * pre_speed:
                self.last_decision = f"ignored: {peak:.1f} g spike but ride continued ({post_speed:.0f} km/h) - pothole/bump"
                return None
            ev["speed_drop"] = post_speed <= cfg.stopped_kmh
            if ev["speed_drop"]:
                score += cfg.w_speed_drop

        pre_tilt = median(x.tilt_deg for x in pre)
        post_tilt = median(x.tilt_deg for x in post)
        ev["tilt_change"] = abs(post_tilt - pre_tilt) >= cfg.tilt_change_deg
        if ev["tilt_change"]:
            score += cfg.w_tilt
        ev["still"] = (pstdev(x.acc_g for x in post) < cfg.still_acc_std_g and
                       sum(x.gyro_dps for x in post) / len(post) < cfg.still_gyro_dps)
        if ev["still"]:
            score += cfg.w_still

        need = cfg.threshold_gps if gps_ok else cfg.threshold_nogps
        if score < need:
            self.last_decision = f"ignored: {peak:.1f} g spike, evidence {score:.1f} < {need:.1f}"
            return None
        conf = min(1.0, score / (cfg.w_speed_drop + cfg.w_tilt + cfg.w_still))
        self.last_decision = f"CRASH: {peak:.1f} g, evidence {score:.1f}/{need:.1f}"
        return CrashEvent(t_impact=t0, peak_g=peak, pre_speed_kmh=pre_speed, score=score,
                          confidence=conf, severity=severity_label(peak, pre_speed), evidence=ev)


def run_stream(samples: List[Sample], cfg: Optional[Config] = None) -> List[CrashEvent]:
    det = CrashDetector(cfg)
    out = []
    for s in samples:
        e = det.process(s)
        if e:
            out.append(e)
    return out
