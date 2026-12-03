"""Opt-in automatic LAN sessions for a single-account Expo Go demo."""
import hashlib
import hmac
from pathlib import Path
from typing import Annotated
from ipaddress import ip_address, ip_network
import time

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from app.api.local_session import signature
from app.core.config import get_settings

router=APIRouter(prefix='/api/v1/development/mobile',tags=['mobile development'])
PAIRING_DIRECTORY = Path(".env.mobile-pairing-codes")
_bearer = HTTPBearer(auto_error=False)
_networks=[ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','127.0.0.0/8','::1/128','fc00::/7','fe80::/10')]


def lan_client(host):
    try:
        address=ip_address(host)
        if address.version==6 and address.ipv4_mapped:address=address.ipv4_mapped
        return any(address in network for network in _networks if network.version==address.version)
    except ValueError:return False


def valid_mobile_session(value,settings):
    if settings.app_env!='development' or not settings.mobile_access_enabled or not settings.development_api_token or not value:return False
    try:
        prefix,user,expiry,digest=value.split('.')
        payload=f'{prefix}.{user}.{expiry}'
        secret=settings.development_api_token.get_secret_value()+':lan-demo'
        return prefix=='mobile3' and int(user)==settings.development_user_id and time.time()<int(expiry)<=time.time()+3605 and hmac.compare_digest(digest,signature(payload,secret))
    except (ValueError,TypeError):return False


class PairingRequest(BaseModel):
    pairing_code: str = Field(max_length=64)


def pairing_path(code: str) -> Path:
    return PAIRING_DIRECTORY / hashlib.sha256(code.encode()).hexdigest()


def consume_pairing_code(code: str) -> bool:
    path = pairing_path(code)
    try:
        if time.time() >= int(path.read_text(encoding="ascii")):
            return False
        path.unlink()
    except (FileNotFoundError, ValueError):
        return False
    return True


@router.post('/session')
def mobile_session(
    request: Request,
    response: Response,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    pairing: PairingRequest | None = None,
):
    settings=get_settings()
    host=request.client.host if request.client else ''
    if settings.app_env!='development' or not settings.mobile_access_enabled or not lan_client(host) or request.headers.get('origin'):
        raise HTTPException(403,'Mobile access is available only on the local network')
    if not settings.development_user_id or not settings.development_api_token or len(settings.development_api_token.get_secret_value())<32:
        raise HTTPException(503,'Mobile access is not configured')
    if credentials is not None:
        if not valid_mobile_session(credentials.credentials, settings):
            raise HTTPException(401, "Mobile session expired. Pair the device again.")
    elif pairing is None or not consume_pairing_code(pairing.pairing_code):
        raise HTTPException(401, "A valid mobile pairing code is required.")
    expiry=int(time.time())+3600
    payload=f'mobile3.{settings.development_user_id}.{expiry}'
    secret=settings.development_api_token.get_secret_value()+':lan-demo'
    response.headers['Cache-Control']='no-store'
    return {'access_token':payload+'.'+signature(payload,secret),'expires_at':expiry}
