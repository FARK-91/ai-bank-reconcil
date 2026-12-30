import unittest

import pyotp

from src.otp_provider import generate_totp_code


class TestOtpProvider(unittest.TestCase):
    def test_totp_provider_generates_current_code_from_secret(self):
        secret = "JBSWY3DPEHPK3PXP"

        code = generate_totp_code(secret)

        self.assertEqual(len(code), 6)
        self.assertTrue(code.isdigit())
        self.assertTrue(pyotp.TOTP(secret).verify(code))


if __name__ == "__main__":
    unittest.main()
