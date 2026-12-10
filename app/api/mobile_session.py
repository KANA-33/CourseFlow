"""Opt-in automatic LAN sessions for a single-account Expo Go demo."""
import hmac
from ipaddress import ip_address, ip_network
import time

from fastapi import APIRouter, HTTPException, Request, Response
from app.api.local_session import signature
from app.core.config import get_settings

router=APIRouter(prefix='/api/v1/development/mobile',tags=['mobile development'])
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
        return prefix=='mobile2' and int(user)==settings.development_user_id and time.time()<int(expiry)<=time.time()+3605 and hmac.compare_digest(digest,signature(payload,secret))
    except (ValueError,TypeError):return False


@router.post('/session')
def mobile_session(request:Request,response:Response):
    settings=get_settings()
    if settings.account_auth_enabled:raise HTTPException(403,'Use account sign-in')
    host=request.client.host if request.client else ''
    if settings.app_env!='development' or not settings.mobile_access_enabled or not lan_client(host) or request.headers.get('origin'):
        raise HTTPException(403,'Mobile access is available only on the local network')
    if not settings.development_user_id or not settings.development_api_token or len(settings.development_api_token.get_secret_value())<32:
        raise HTTPException(503,'Mobile access is not configured')
    expiry=int(time.time())+3600
    payload=f'mobile2.{settings.development_user_id}.{expiry}'
    secret=settings.development_api_token.get_secret_value()+':lan-demo'
    response.headers['Cache-Control']='no-store'
    return {'access_token':payload+'.'+signature(payload,secret),'expires_at':expiry}
