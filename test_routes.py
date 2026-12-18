import unittest

from routes import Decision, Result, decide


class RoutingTests(unittest.TestCase):
    def test_prefer_overlay_on_start(self):
        self.assertEqual(decide("", Result.READY, Result.READY),
                         Decision("connect", "Tailscale"))

    def test_fallback_then_keep_healthy_session(self):
        d = decide("Tailscale", Result.UNREACHABLE, Result.READY)
        self.assertEqual(d, Decision("connect", "LAN"))
        self.assertEqual(decide(d.route, Result.READY, Result.READY),
                         Decision("keep", "LAN"))

    def test_leave_home(self):
        self.assertEqual(decide("LAN", Result.READY, Result.UNREACHABLE),
                         Decision("connect", "Tailscale"))

    def test_both_down(self):
        self.assertEqual(decide("LAN", Result.UNREACHABLE, Result.UNREACHABLE),
                         Decision("retry"))

    def test_never_mask_errors_with_fallback(self):
        for result in (Result.IDENTITY_ERROR, Result.FORWARD_FAILED, None):
            with self.subTest(result=result):
                self.assertEqual(decide("", result, Result.READY),
                                 Decision("stop", "Tailscale"))

    def test_unknown_route(self):
        with self.assertRaises(ValueError):
            decide("unknown", Result.READY, Result.READY)
