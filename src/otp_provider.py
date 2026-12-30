import pyotp


def generate_totp_code(secret):
    normalized = (secret or "").strip()
    if not normalized:
        raise ValueError("La semilla TOTP no esta configurada.")
    return pyotp.TOTP(normalized).now()
