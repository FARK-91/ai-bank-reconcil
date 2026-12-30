import unittest

from src.main import build_banesco_source, parse_2fa_settings, parse_security_questions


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

    def test_portal_config_parses_security_questions_from_env(self):
        self.assertEqual(parse_security_questions({}), {})
        self.assertEqual(
            parse_security_questions(
                {
                    "BANESCO_SECURITY_QUESTIONS": (
                        '{"¿Cuál es tu ciudad?": "Caracas", '
                        '"¿Nombre de tu mascota?": "Max"}'
                    )
                }
            ),
            {
                "¿Cuál es tu ciudad?": "Caracas",
                "¿Nombre de tu mascota?": "Max",
            },
        )

    def test_portal_config_parses_2fa_settings_with_default_timeout(self):
        self.assertEqual(
            parse_2fa_settings({}),
            {
                "method": "",
                "otp_sender": "",
                "otp_subject": "",
                "timeout_seconds": 90,
                "totp_secret": "",
            },
        )
        self.assertEqual(
            parse_2fa_settings(
                {
                    "BANESCO_2FA_METHOD": "EMAIL",
                    "BANESCO_2FA_OTP_SENDER": "seguridad@banesco.com",
                    "BANESCO_2FA_OTP_SUBJECT": "Código de verificación",
                    "BANESCO_2FA_TIMEOUT_SECONDS": "120",
                    "BANESCO_2FA_TOTP_SECRET": "JBSWY3DPEHPK3PXP",
                }
            ),
            {
                "method": "email",
                "otp_sender": "seguridad@banesco.com",
                "otp_subject": "Código de verificación",
                "timeout_seconds": 120,
                "totp_secret": "JBSWY3DPEHPK3PXP",
            },
        )


if __name__ == "__main__":
    unittest.main()
