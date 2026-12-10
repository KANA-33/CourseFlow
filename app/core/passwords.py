"""Salted scrypt password hashes; passwords are never stored or logged."""
import hashlib
import hmac
import re
import secrets
from functools import lru_cache

N=2**17
R=8
P=1


def normalize_email(email):
    value=email.strip().casefold()
    if len(value)>254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',value):
        raise ValueError('Use a valid email address')
    return value


def hash_password(password):
    if not 12<=len(password)<=128:raise ValueError('Password must contain 12 to 128 characters')
    salt=secrets.token_bytes(16)
    digest=hashlib.scrypt(password.encode(),salt=salt,n=N,r=R,p=P,dklen=32,maxmem=256*1024*1024)
    return f'scrypt${N}${R}${P}${salt.hex()}${digest.hex()}'


def verify_password(password,encoded):
    try:
        scheme,n,r,p,salt,digest=encoded.split('$')
        if scheme!='scrypt' or (int(n),int(r),int(p))!=(N,R,P) or len(salt)!=32 or len(digest)!=64:return False
        computed=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=N,r=R,p=P,dklen=32,maxmem=256*1024*1024)
        return hmac.compare_digest(computed,bytes.fromhex(digest))
    except (ValueError,TypeError,AttributeError):return False


@lru_cache(maxsize=1)
def dummy_hash():
    return hash_password(secrets.token_urlsafe(24))
