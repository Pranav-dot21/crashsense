import unittest
from crashsense.simulator import generate
from crashsense.detector import run_stream, CrashDetector
from crashsense.hospitals import haversine_km, nearest
from crashsense.alert import AlertSession, ConsoleNotifier, build_alert


class TestDetector(unittest.TestCase):
    def test_crash_detected(self):
        hits = sum(bool(run_stream(generate("crash_highspeed", "smooth_urban", s))) for s in range(30))
        self.assertGreaterEqual(hits, 27)

    def test_pothole_ignored(self):
        hits = sum(bool(run_stream(generate("pothole", "smooth_urban", s))) for s in range(50))
        self.assertEqual(hits, 0)

    def test_phone_drop_while_parked_ignored(self):
        hits = sum(bool(run_stream(generate("phone_drop_stationary", "smooth_urban", s))) for s in range(50))
        self.assertLessEqual(hits, 3)

    def test_hard_braking_never_triggers(self):
        self.assertEqual(sum(bool(run_stream(generate("hard_braking", "rough_rural", s))) for s in range(30)), 0)

    def test_deterministic(self):
        a = run_stream(generate("crash_highspeed", "rough_rural", 5))
        b = run_stream(generate("crash_highspeed", "rough_rural", 5))
        self.assertEqual([e.peak_g for e in a], [e.peak_g for e in b])

    def test_unknown_scenario(self):
        with self.assertRaises(ValueError):
            generate("nope")


class TestAlert(unittest.TestCase):
    def _event(self):
        ev = run_stream(generate("crash_highspeed", "smooth_urban", 3))
        self.assertTrue(ev)
        return ev[0]

    def test_haversine(self):
        self.assertAlmostEqual(haversine_km(13.0, 80.0, 13.0, 80.0), 0.0)
        self.assertAlmostEqual(haversine_km(0, 0, 0, 1), 111.19, delta=0.5)

    def test_nearest_sorted(self):
        r = nearest(13.0560, 80.2600, k=3)
        self.assertEqual(r, sorted(r, key=lambda x: x["distance_km"]))

    def test_cancel_blocks_dispatch(self):
        n = ConsoleNotifier()
        r = AlertSession(self._event(), 13.05, 80.26, ["a"], n).run(cancel_after_s=10)
        self.assertEqual(r["status"], "cancelled")
        self.assertEqual(n.sent, [])

    def test_dispatch_when_no_response(self):
        n = ConsoleNotifier()
        r = AlertSession(self._event(), 13.05, 80.26, ["a", "b"], n).run()
        self.assertEqual(r["status"], "dispatched")
        self.assertEqual(len(n.sent), 3)

    def test_message_has_location_and_disclaimer(self):
        t = build_alert(self._event(), 13.05, 80.26)["text"]
        self.assertIn("maps.google.com", t)
        self.assertIn("Not a medical assessment", t)


if __name__ == "__main__":
    unittest.main()
