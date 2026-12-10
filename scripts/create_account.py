"""Provision a CourseFlow account locally; no password command-line arguments."""
import argparse
import json
from getpass import getpass
from pathlib import Path

from dotenv import set_key
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from app.core.account_sessions import utcnow
from app.core.passwords import hash_password, normalize_email
from app.core.config import get_settings
from app.db.models import AccountCredential, AccountSession, User
from app.db.session import get_session_factory


def enable_local_web():
    origins=list(dict.fromkeys(get_settings().cors_origins+[
        f'http://{host}:{port}' for host in ('localhost','127.0.0.1') for port in (8081,8082)]))
    for name,values in {
        '.env':{'ACCOUNT_AUTH_ENABLED':'true','AUTH_ALLOW_LOOPBACK_HTTP':'true','CORS_ORIGINS':json.dumps(origins)},
        'frontend/.env.local':{'EXPO_PUBLIC_ACCOUNT_AUTH':'true','EXPO_PUBLIC_ALLOW_LOCAL_AUTH':'true'},
    }.items():
        target=Path(name)
        if target.is_symlink():raise ValueError('Refusing to write configuration through a symlink')
        if not target.exists():target.touch(mode=0o600)
        for key,value in values.items():set_key(str(target),key,value)
        target.chmod(0o600)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--user-id',type=int,help='Attach login to an existing Canvas user; preserves courses and study history')
    parser.add_argument('--email')
    parser.add_argument('--name')
    parser.add_argument('--reset',action='store_true',help='Replace password and revoke all account sessions')
    parser.add_argument('--enable-local-web',action='store_true',help='Enable account UI and explicit localhost-only HTTP testing')
    args=parser.parse_args()
    try:
        with get_session_factory().begin() as db:
            user=db.get(User,args.user_id) if args.user_id else None
            if args.user_id and user is None:raise ValueError('Existing user was not found')
            email=normalize_email(args.email or (user.email if user else None) or input('Account email: '))
            credential=db.scalar(select(AccountCredential).where(AccountCredential.email==email))
            if credential and (user is None or credential.user_id!=user.id):
                raise ValueError('Email is already registered to an account. Use --user-id and --reset for a password reset')
            if user:
                credential=db.get(AccountCredential,user.id)
                if credential and not args.reset:raise ValueError('User already has a login; use --reset to replace it')
            password=getpass('New CourseFlow password (12–128 characters): ')
            if password!=getpass('Confirm password: '):raise ValueError('Passwords do not match')
            encoded=hash_password(password)
            if user is None:
                user=User(display_name=args.name or email.split('@')[0],email=email);db.add(user);db.flush()
            user.email=email
            if credential:
                credential.email=email;credential.password_hash=encoded;credential.active=True
                db.execute(update(AccountSession).where(AccountSession.user_id==user.id,AccountSession.revoked_at.is_(None)).values(revoked_at=utcnow()))
            else:db.add(AccountCredential(user_id=user.id,email=email,password_hash=encoded))
            user_id=user.id
        if args.enable_local_web:enable_local_web()
    except (ValueError,IntegrityError,EOFError):
        parser.exit(1,'Account setup failed. Check the email, existing user and password confirmation; no password is logged.\n')
    print(f'Account configured for user {user_id}. Password stored as a salted hash.')
    if args.enable_local_web:print('Local account UI enabled. Restart API and Expo. Other devices require HTTPS account hosting.')


if __name__=='__main__':main()
