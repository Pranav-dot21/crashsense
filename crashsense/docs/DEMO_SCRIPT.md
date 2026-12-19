# Demo video script (target 1:50, max 2:00)
Screen-record the terminal and `demo_report.html`. Record voice-over in your own voice. Upload to Google Drive and set "Anyone with the link: Viewer".

| Time | On screen | Voice-over |
|---|---|---|
| 0:00-0:15 | Title slide, then the road-safety stat (crashes getting deadlier: 36.3 deaths per 100 accidents in 2024) | "Crashes are getting deadlier, and on rural roads help often arrives late. CrashSense turns a rider's phone into an automatic crash alarm." |
| 0:15-0:30 | Terminal: `python demo.py`, scroll to event 1 | "Here is a simulated pothole at 43 km/h. There is a 5.7 g spike, but the ride continues, so CrashSense ignores it." |
| 0:30-0:45 | Event 2 | "A phone dropped while parked gives a 9.8 g spike, but the phone was not moving, so no alert." |
| 0:45-1:15 | Event 3, crash: detector line, countdown, two SEND blocks, hospital list | "Now a high-speed crash. Impact 11 g, speed drops to zero, the phone tilts and goes still. A 30-second 'I'm OK' countdown starts. No response, so location, impact data and the nearest emergency facilities go to contacts and the ambulance channel, about 35 seconds after impact." |
| 1:15-1:30 | Browser: `demo_report.html`, three traces | "The traces show why: crashes combine impact, stopping, tilt and stillness; potholes and drops do not." |
| 1:30-1:50 | `results/results.png` and README 'Honest results' table | "On simulated data, recall is 78 to 93 percent and easy false alerts are 0.5 to 2 percent. The hard case is a phone falling off its mount, which looks like a crash; the countdown protects against it. These are simulated numbers, so the pilot starts with real data." |
| 1:50-2:00 | Pitch slide: pilot plan | "Next: real rider data, an Android app, and a 108 partnership. Thank you." |

Note: everything shown must be reproducible from the repository (`python demo.py`).
