"""Standard-library password adapter; no additional native password extension."""

import hashlib
import hmac
import secrets


class PBKDF2Passwords:
    ITERATIONS = 600_000

    def hash(self, password: str) -> str:
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, self.ITERATIONS)
        return f"pbkdf2_sha256${self.ITERATIONS}${salt.hex()}${digest.hex()}"

    def verify(self, encoded: str, password: str) -> bool:
        try:
            scheme, rounds, salt, expected = encoded.split("$")
            if scheme != "pbkdf2_sha256" or not 1 <= int(rounds) <= 2_000_000:
                return False
            actual = hashlib.pbkdf2_hmac(
                "sha256", password.encode("utf-8"), bytes.fromhex(salt), int(rounds)
            )
            return hmac.compare_digest(actual, bytes.fromhex(expected))
        except (ValueError, TypeError):
            return False
