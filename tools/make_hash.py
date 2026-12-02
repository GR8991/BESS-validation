"""Create a passcode hash for Streamlit Secrets.

    python tools/make_hash.py
Paste the printed line into secrets.toml as  hash = "..."  (or admin_hash = "...").
"""
import getpass
import hashlib
import os
import sys

ITER = 260_000


def make(passcode):
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac('sha256', passcode.encode('utf-8'), salt, ITER)
    return f'pbkdf2_sha256${ITER}${salt.hex()}${dk.hex()}'


if __name__ == '__main__':
    p1 = getpass.getpass('Passcode: ')
    p2 = getpass.getpass('Repeat passcode: ')
    if p1 != p2 or len(p1) < 8:
        sys.exit('Passcodes do not match or are shorter than 8 characters.')
    print(make(p1))
