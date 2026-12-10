"""Read-only bridge for the already configured local Canvas account, not OAuth."""
from fastapi import APIRouter
from app.api.coursework import DB, Identity
from app.core.config import get_settings
from app.db.models import User

router=APIRouter(prefix='/api/v1/canvas/connection',tags=['Canvas connection'])


@router.get('')
def connection(db:DB,user_id:Identity):
    settings=get_settings();user=db.get(User,user_id)
    connected=bool(user and user_id==settings.development_user_id and user.canvas_user_id and
                   settings.canvas_access_token and settings.canvas_base_url and
                   user.canvas_base_url==settings.canvas_base_url.rstrip('/'))
    result={'status':'connected' if connected else 'disconnected','can_authorize':False,'can_disconnect':False}
    if connected:result['canvas_name']=user.display_name
    else:result['message']='This account has no linked Canvas account. Canvas OAuth setup is still pending.'
    return result
