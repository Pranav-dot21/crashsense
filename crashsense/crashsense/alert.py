"""Alert pipeline: countdown -> cancel window -> dispatch to contacts + nearest hospitals."""
from __future__ import annotations
import json
import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Protocol

from .detector import CrashEvent
from .hospitals import EMERGENCY_NUMBERS, nearest, rough_eta_min


class Notifier(Protocol):
    def send(self, to: str, text: str) -> None: ...


class ConsoleNotifier:
    """Prints instead of sending. Used by the demo and tests."""
    def __init__(self):
        self.sent: List[Dict] = []

    def send(self, to: str, text: str) -> None:
        self.sent.append({"to": to, "text": text})
        print(f"  [SEND -> {to}]\n    " + text.replace("\n", "\n    "))


class SNSNotifier:
    """Optional AWS SNS publisher (needs boto3 + credentials). Not used in the demo."""
    def __init__(self, topic_arn: Optional[str] = None, region: str = "ap-south-1"):
        import boto3  # lazy import
        self.client = boto3.client("sns", region_name=region)
        self.topic_arn = topic_arn or os.environ["CRASHSENSE_TOPIC_ARN"]

    def send(self, to: str, text: str) -> None:
        self.client.publish(TopicArn=self.topic_arn, Message=text, Subject="CrashSense alert",
                            MessageAttributes={"to": {"DataType": "String", "StringValue": to}})


def maps_link(lat: float, lon: float) -> str:
    return f"https://maps.google.com/?q={lat:.6f},{lon:.6f}"


def build_alert(event: CrashEvent, lat: float, lon: float, rider: str = "A rider",
                urban: bool = True, k: int = 3) -> Dict:
    hosp = nearest(lat, lon, k=k)
    avg = 30.0 if urban else 45.0
    for h in hosp:
        h["eta_min_rough"] = rough_eta_min(h["distance_km"], avg)
    spd = f"{event.pre_speed_kmh:.0f} km/h before impact" if event.pre_speed_kmh is not None else "speed unknown (no GPS)"
    text = (
        f"CRASHSENSE ALERT: possible two-wheeler crash.\n"
        f"Rider: {rider}\nLocation: {maps_link(lat, lon)}\n"
        f"Impact {event.peak_g:.1f} g, {spd}. Indicative severity: {event.severity} "
        f"(confidence {event.confidence:.0%}). Not a medical assessment.\n"
        f"Call {EMERGENCY_NUMBERS['national']} / ambulance {EMERGENCY_NUMBERS['ambulance']}. "
        f"Nearest emergency facility (approx.): {hosp[0]['name']} ~{hosp[0]['distance_km']} km."
    )
    return {"text": text, "hospitals": hosp, "location": {"lat": lat, "lon": lon},
            "event": {"peak_g": event.peak_g, "severity": event.severity, "confidence": event.confidence}}


@dataclass
class AlertSession:
    """Models the rider-facing countdown. If the rider taps 'I'm OK' inside the window, nothing is sent."""
    event: CrashEvent
    lat: float
    lon: float
    contacts: List[str]
    notifier: Notifier
    countdown_s: int = 30
    rider: str = "A rider"
    urban: bool = True

    def run(self, cancel_after_s: Optional[float] = None) -> Dict:
        if cancel_after_s is not None and cancel_after_s < self.countdown_s:
            return {"status": "cancelled", "sent": 0, "after_s": cancel_after_s}
        payload = build_alert(self.event, self.lat, self.lon, self.rider, self.urban)
        targets = list(self.contacts) + [f"dispatch:{EMERGENCY_NUMBERS['ambulance']}"]
        for to in targets:
            self.notifier.send(to, payload["text"])
        return {"status": "dispatched", "sent": len(targets), "payload": payload,
                "alert_latency_s": 5 + self.countdown_s}


def dumps(d: Dict) -> str:
    return json.dumps(d, indent=2, default=str)
