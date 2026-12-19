# CrashSense: smartphone crash detection and alerting for two-wheeler riders

**Hackathon:** Road Safety Innovation Challenge and Hackathon 2027
**Theme:** Emergency Care that Saves Crash Victims
**Road users protected:** two-wheeler riders (46.2% of 2024 road deaths per the challenge brief), first in urban and rural Tamil Nadu
**Author:** Pranav S (pranavsaravananm@gmail.com, github.com/Pranav-dot21)

## What it does
A rider's phone watches its own motion sensors and GPS. When it sees the signature of a crash (a hard impact, then the rider stops moving, the phone's orientation changes and the phone goes still) it starts a 30-second "I'm OK" countdown. If the rider does not respond, CrashSense sends the exact location, impact details and the nearest emergency facilities to emergency contacts and an ambulance dispatch channel.

The aim is to cut the time between a crash and the first call for help, which matters most on rural roads where nobody may be around.

## What this repository is (and is not)
- **Is:** a working, tested, explainable proof of concept of the detection and alert pipeline, plus a reproducible evaluation.
- **Is not:** a mobile app, a clinically validated device, or a live integration with 108/112. Those are the pilot milestones below.
- **All results here use SIMULATED sensor streams.** No real crash data, no real riders. See "Honest results and limits".

## Quick start (Python 3.9+, standard library only)
```bash
python demo.py                 # 3 events -> console log + demo_report.html (open it in a browser)
python -m unittest discover -s tests -v     # 11 tests
python evaluate.py --n 300 --seed 7         # regenerates results/results.md, .json, .png (matplotlib optional)
```
Everything shown in the demo video comes from `python demo.py` and `demo_report.html`.

## How detection works (no black box)
`crashsense/detector.py` is a streaming, rule-based evidence scorer:
1. **Gate:** acceleration peak >= 4 g. Nothing below this is considered.
2. **Context:** the rider must have been moving (GPS >= 8 km/h) before impact. A spike while parked means the phone was dropped, so it is ignored.
3. **Ride-continues check:** if speed 3-5 s later is still >= 60% of the pre-impact speed, it was a pothole or bump, so it is ignored.
4. **Evidence points:** speed fell to <= 5 km/h (+2.0), phone orientation changed >= 45 degrees (+1.5), phone is still (+1.0). An alert needs >= 3.0 points (>= 2.5 when GPS is unavailable, using orientation and stillness only).
5. **Rider countdown (30 s):** tapping "I'm OK" cancels; otherwise `alert.py` dispatches.

Total time from impact to dispatch: about 5 s detection + 30 s countdown = about 35 s.

## Honest results and limits
Simulated, 300 runs per scenario per condition, seed 7 (`python evaluate.py --n 300 --seed 7`).

| Condition | Crash recall | False alerts, 5 easy non-crash types | Hard negative (phone falls off mount while riding) alerts |
|---|---|---|---|
| smooth_urban (handlebar mount) | 93.1% | 0.5% | 100% |
| rough_rural (more vibration, 12% GPS dropout) | 85.1% | 2.1% | 91% |
| pocket_carry (damped impact, noisy orientation) | 78.2% | 0.6% | 98% |

Where it fails, by design of the test:
- **Phone falls off its mount while riding** looks identical to a crash for a phone-only system (impact, stop, tilt, still). It is a deliberate hard negative and the 30-second countdown is the safeguard. This is the main false-alarm source.
- **Low-speed falls in a pocket** are missed often (36% recall) because the impact is damped below the 4 g gate.
- **Rural roads** lose accuracy from vibration and GPS dropouts.
- **Circular evaluation risk:** the thresholds were chosen while looking at this same simulator, so real-world numbers will be lower. The simulator parameters are assumptions, not measurements.
- **Not modelled:** pillion riders, phones in bags, cars and other vehicles, sensor differences between phone models, and riders who are unconscious but whose phone is thrown clear.
- The severity label (LOW/MEDIUM/HIGH) is indicative only and is **not** a clinical triage score.
- `crashsense/hospitals.py` uses a small sample list with approximate coordinates. A deployment needs a verified registry. ETAs are straight-line estimates, not routing.
- The `dispatch:108` target in the demo is a simulated channel. Real 108/112 integration needs a formal agreement with the state emergency response service.

## Pilot plan (real world)
1. **Collect real data (weeks 1-4):** log sensor traces from volunteer riders (delivery riders, college commuters) on different phones and mounts, plus staged low-speed falls with consent and safety gear. Tune on a train split, report on a held-out split.
2. **Android app (weeks 3-8):** background sensor service, countdown UI, contact setup, SMS fallback that works without data.
3. **Backend (weeks 5-8):** the reference `cloud/lambda_handler.py` (API Gateway, Lambda, SNS, DynamoDB log) is included but not deployed or load-tested here.
4. **Pilot with partners (months 3-6):** a college campus plus a delivery-rider group; later a district 108 centre for a data-sharing trial. Track real false alerts per rider-month, time-to-call, and rider feedback.
5. **Running cost:** SMS and a small serverless backend; the main ongoing work is contact/facility data upkeep and privacy compliance.

## Privacy and safety
Location and sensor data should be processed on-device and sent only when an alert is confirmed. The pilot must use explicit consent, minimal retention and compliance with India's DPDP Act. Failure to alert must never be presented as a guarantee of safety.

## Structure
```
crashsense/simulator.py   synthetic 50 Hz sensor streams (9 scenarios x 3 conditions)
crashsense/detector.py    streaming evidence-scoring detector
crashsense/alert.py       countdown, message builder, console/SNS notifiers
crashsense/hospitals.py   sample facilities, haversine, rough ETA
demo.py, evaluate.py      demo and reproducible evaluation
tests/                    unit tests
cloud/lambda_handler.py   reference serverless design (not deployed)
results/                  generated metrics and chart
docs/DEMO_SCRIPT.md       2-minute demo video script
```

## Credits
Written from scratch for this hackathon with the Python standard library. Optional: matplotlib (chart), boto3 (SNS). No third-party datasets or pretrained models. Emergency numbers 112 (national) and 108 (ambulance) are public. Statistics about road deaths are quoted from the challenge brief.

## License
MIT
