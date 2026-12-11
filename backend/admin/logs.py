"""Vizualizare read-only a evenimentelor aplicative recente."""

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse

from .common import templates
from .log_store import recent_logs

def require_admin_route(request: Request):
    if not getattr(request.state, 'is_admin_route', False):
        raise HTTPException(404, 'Pagina nu a fost găsită.')


router = APIRouter(dependencies=[Depends(require_admin_route)])


@router.get('/loguri', include_in_schema=False)
def logs_page(request: Request):
    return templates.TemplateResponse(request, 'admin/logs/index.html', {})


@router.get('/loguri/date', include_in_schema=False)
def logs_data():
    return JSONResponse({'events': recent_logs.snapshot()}, headers={'Cache-Control': 'no-store'})
