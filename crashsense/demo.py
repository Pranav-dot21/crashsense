"""Demo: three events through the detector. Writes demo_report.html for screen-recording.
Run: python demo.py"""
import html
from crashsense.simulator import generate, HZ
from crashsense.detector import CrashDetector
from crashsense.alert import AlertSession, ConsoleNotifier

LAT, LON = 13.0560, 80.2600      # near Royapettah, Chennai (illustrative)
CASES = [
    ("pothole", "Pothole at speed", 11),
    ("phone_drop_stationary", "Phone dropped while parked", 5),
    ("crash_highspeed", "High-speed two-wheeler crash", 3),
]


def svg_trace(samples, event_t, verdict):
    w, h = 640, 130
    pts_a = " ".join(f"{s.t / samples[-1].t * w:.1f},{h - 10 - min(s.acc_g, 12) / 12 * (h - 20):.1f}" for s in samples[::2])
    vmax = max(s.speed_kmh for s in samples) or 1
    pts_v = " ".join(f"{s.t / samples[-1].t * w:.1f},{h - 10 - s.speed_kmh / vmax * (h - 20):.1f}" for s in samples[::2])
    x = event_t / samples[-1].t * w
    return (f'<svg viewBox="0 0 {w} {h}" width="100%"><rect width="{w}" height="{h}" fill="#0f172a"/>'
            f'<polyline points="{pts_v}" fill="none" stroke="#38bdf8" stroke-width="1.5"/>'
            f'<polyline points="{pts_a}" fill="none" stroke="#fbbf24" stroke-width="1.5"/>'
            f'<line x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{h}" stroke="#f87171" stroke-dasharray="4"/>'
            f'<text x="{x + 6:.1f}" y="16" fill="#f87171" font-size="12">impact</text>'
            f'<text x="8" y="{h - 6}" fill="#94a3b8" font-size="11">yellow = acceleration (g)   blue = GPS speed</text></svg>')


def main():
    cards = []
    for scenario, title, seed in CASES:
        print("=" * 70)
        print(f"EVENT: {title}")
        s = generate(scenario, "smooth_urban", seed)
        det = CrashDetector()
        ev = None
        for x in s:
            ev = det.process(x) or ev
        print(f"  detector: {det.last_decision}")
        verdict = det.last_decision
        if ev:
            n = ConsoleNotifier()
            print("  Countdown 30 s ... rider does not respond -> dispatching")
            r = AlertSession(ev, LAT, LON, ["+91-98xxxxxx01 (family)"], n, rider="Demo Rider").run()
            print(f"  alert dispatched to {r['sent']} targets, ~{r['alert_latency_s']} s after impact")
            for h in r["payload"]["hospitals"]:
                print(f"    - {h['name']}: {h['distance_km']} km (rough ETA {h['eta_min_rough']} min)")
        else:
            print("  -> no alert (correctly ignored)")
        cards.append(f'<div class="c"><h3>{html.escape(title)}</h3>{svg_trace(s, 8.0, verdict)}'
                     f'<p class="v {"bad" if ev else "ok"}">{html.escape(verdict)}</p></div>')
    page = ("<!doctype html><meta charset=utf-8><title>CrashSense demo</title><style>"
            "body{font-family:system-ui;background:#020617;color:#e2e8f0;max-width:720px;margin:24px auto;padding:0 12px}"
            ".c{background:#0b1220;border:1px solid #1e293b;border-radius:10px;padding:14px;margin:14px 0}"
            "h3{margin:0 0 8px}.v{margin:8px 0 0;font-family:monospace}.ok{color:#4ade80}.bad{color:#f87171}</style>"
            "<h1>CrashSense - simulated sensor demo</h1><p>All data simulated. See README for limits.</p>"
            + "".join(cards))
    open("demo_report.html", "w").write(page)
    print("\nWrote demo_report.html")


if __name__ == "__main__":
    main()
