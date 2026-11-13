"""
security.py  --  Partner A: password hashing

Only deals with passwords. Knows nothing about the database or GUI.
"""

import hashlib
import hmac
import secrets

HASH_ALGORITHM = "sha256"
ITERATIONS = 200_000      # slow on purpose, makes brute-forcing hard
SALT_BYTES = 16


def new_salt():
    """Generate a random salt (hex string)."""
    return secrets.token_hex(SALT_BYTES)


def hash_password(password, salt_hex):
    """Return the hex hash of `password` combined with the given salt."""
    digest = hashlib.pbkdf2_hmac(
        HASH_ALGORITHM,
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        ITERATIONS,
    )
    return digest.hex()


def verify_password(password, salt_hex, stored_hash):
    """True if `password` + salt matches the stored hash (timing-safe)."""
    attempt = hash_password(password, salt_hex)
    return hmac.compare_digest(attempt, stored_hash)


if __name__ == "__main__":
    s = new_salt()
    h = hash_password("secret123", s)
    print(verify_password("secret123", s, h))   # True
    print(verify_password("wrong", s, h))       # False
