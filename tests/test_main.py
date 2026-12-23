import unittest

from src.main import build_banesco_source


class TestMainSwitch(unittest.TestCase):
    def test_switch_false_uses_imap_and_never_touches_portal(self):
        calls = []
        imap_sentinel = object()

        def fake_imap_factory():
            calls.append("imap")
            return imap_sentinel

        def fake_portal_factory():
            calls.append("portal")
            raise AssertionError("No debe tocar el portal cuando BANESCO_USE_PORTAL=false")

        source = build_banesco_source(
            {"BANESCO_USE_PORTAL": "false"},
            imap_factory=fake_imap_factory,
            portal_factory=fake_portal_factory,
        )

        self.assertIs(source, imap_sentinel)
        self.assertEqual(calls, ["imap"])


if __name__ == "__main__":
    unittest.main()
