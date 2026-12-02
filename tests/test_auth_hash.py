import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_hash  # noqa: E402


def test_make_hash_format_and_verify():
    import hashlib, hmac
    h = make_hash.make('correct horse')
    algo, it, salt, dk = h.split('$')
    assert algo == 'pbkdf2_sha256' and int(it) >= 200_000
    calc = hashlib.pbkdf2_hmac('sha256', b'correct horse', bytes.fromhex(salt), int(it)).hex()
    assert hmac.compare_digest(calc, dk)
