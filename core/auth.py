"""Login and data-admin authentication.

Users, passcode hashes and the data-admin list live in Streamlit Secrets
(never in GitHub).  Passcodes are stored as PBKDF2-SHA256 hashes; create them
with:  python tools/make_hash.py

secrets.toml layout:

    [auth]
    session_minutes = 60
    admin_unlock_minutes = 15
    max_attempts = 5
    data_admins = ["you@sunstripe.com", "manager@sunstripe.com"]

    [auth.users."you@sunstripe.com"]
    name = "Your Name"
    role = "admin"
    hash = "pbkdf2_sha256$..."
    admin_hash = "pbkdf2_sha256$..."   # second passcode for Data Collection
"""
import hashlib
import hmac
import os
import time

import streamlit as st

ITER = 260_000


# ---------------------------------------------------------------- hashing
def hash_passcode(passcode, iterations=ITER, salt=None):
    salt = salt or os.urandom(16)
    dk = hashlib.pbkdf2_hmac('sha256', passcode.encode('utf-8'), salt, iterations)
    return f'pbkdf2_sha256${iterations}${salt.hex()}${dk.hex()}'


def verify(passcode, stored):
    try:
        algo, it, salt, h = str(stored).split('$')
        if algo != 'pbkdf2_sha256':
            return False
        dk = hashlib.pbkdf2_hmac('sha256', passcode.encode('utf-8'), bytes.fromhex(salt), int(it))
        return hmac.compare_digest(dk.hex(), h)
    except Exception:
        return False


# ---------------------------------------------------------------- secrets
def _auth():
    try:
        return st.secrets['auth']
    except Exception:
        return None


def _cfg(key, default):
    a = _auth()
    try:
        return a.get(key, default) if a is not None else default
    except Exception:
        return default


def users():
    a = _auth()
    if a is None or 'users' not in a:
        return {}
    return {str(k).strip().lower(): dict(v) for k, v in a['users'].items()}


def data_admins():
    return [str(e).strip().lower() for e in _cfg('data_admins', [])]


def is_data_admin(email):
    return bool(email) and email.lower() in data_admins()


# ---------------------------------------------------------------- session
def current_user():
    u = st.session_state.get('user')
    if not u:
        return None
    timeout = float(_cfg('session_minutes', 60)) * 60
    if time.time() - u.get('last', 0) > timeout:
        logout('Session expired — please sign in again.')
        return None
    u['last'] = time.time()
    return u


def logout(message=None):
    keep = {}
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.session_state.update(keep)
    if message:
        st.session_state['login_message'] = message


def _locked(prefix):
    until = st.session_state.get(f'{prefix}_lock_until', 0)
    return until > time.time(), until


def _fail(prefix, max_attempts, lock_minutes):
    n = st.session_state.get(f'{prefix}_fails', 0) + 1
    st.session_state[f'{prefix}_fails'] = n
    if n >= max_attempts:
        st.session_state[f'{prefix}_lock_until'] = time.time() + lock_minutes * 60
        st.session_state[f'{prefix}_fails'] = 0
    return max(0, max_attempts - n)


def login_page():
    U = users()
    _, mid, _ = st.columns([1, 1.15, 1])
    with mid:
        st.markdown('<div style="height:7vh"></div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown('<div class="ss-login-logo">S</div>'
                        '<div class="ss-login-title">SunStripe BESS Sizing Tool</div>'
                        '<div class="ss-login-sub">Authorised users only</div>', unsafe_allow_html=True)
            if not U:
                st.error('No users are configured. Add the [auth] section to Streamlit Secrets '
                         '(see README → “Set up users”).')
                return
            msg = st.session_state.pop('login_message', None)
            if msg:
                st.info(msg)
            locked, until = _locked('login')
            if locked:
                st.error(f'Too many failed attempts. Try again in {int((until - time.time()) / 60) + 1} min.')
                return
            with st.form('login', clear_on_submit=False):
                email = st.text_input('Work email', placeholder='name@sunstripe.com')
                pw = st.text_input('Passcode', type='password')
                ok = st.form_submit_button('Sign in', type='primary', use_container_width=True)
            if ok:
                e = email.strip().lower()
                rec = U.get(e)
                if rec and verify(pw, rec.get('hash', '')):
                    st.session_state['user'] = {'email': e, 'name': rec.get('name', e), 'role': rec.get('role', 'engineer'),
                                                'login': time.time(), 'last': time.time()}
                    st.session_state.pop('login_fails', None)
                    st.rerun()
                else:
                    left = _fail('login', int(_cfg('max_attempts', 5)), 15)
                    st.error('Email or passcode not recognised.' + (f' {left} attempt(s) left.' if left else ''))
            st.caption('Access list held in Streamlit Secrets · passcodes stored as salted hashes · '
                       'sessions expire after inactivity.')
        st.markdown('<div class="ss-foot">CONFIDENTIAL · © SunStripe</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------- Data Collection gate
def admin_unlocked():
    t = st.session_state.get('admin_unlock_until', 0)
    return t > time.time()


def admin_unlock_form(user):
    """Re-authentication form for the Data Collection tab. Returns True once unlocked."""
    locked, until = _locked('admin')
    if locked:
        st.error(f'Data Collection is locked after 3 failed attempts. Try again in {int((until - time.time()) / 60) + 1} min.')
        return False
    with st.form('admin_unlock'):
        st.markdown('#### 🔒 Restricted area – Data Collection')
        st.caption(f'Container, PCS and SOH-curve libraries are confidential. Re-enter your admin email and admin passcode. '
                   f'Signed in as **{user["email"]}**.')
        email = st.text_input('Admin email')
        pw = st.text_input('Admin passcode', type='password')
        ok = st.form_submit_button('Verify & unlock', type='primary')
    if ok:
        e = email.strip().lower()
        rec = users().get(e, {})
        good = (e == user['email'] and is_data_admin(e) and verify(pw, rec.get('admin_hash') or rec.get('hash', '')))
        if good:
            st.session_state['admin_unlock_until'] = time.time() + float(_cfg('admin_unlock_minutes', 15)) * 60
            st.session_state.pop('admin_fails', None)
            st.rerun()
        else:
            left = _fail('admin', 3, 30)
            st.error('Verification failed.' + (f' {left} attempt(s) left.' if left else ''))
    return False


def lock_admin():
    st.session_state.pop('admin_unlock_until', None)
