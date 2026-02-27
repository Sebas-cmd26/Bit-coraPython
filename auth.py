import time
from fastapi import Request, HTTPException
from supabase_client import get_supabase_auth

# In-memory TTL cache for auth results (avoids re-hitting Supabase Auth API)
_auth_cache = {}
_profile_cache = {}
_CACHE_TTL = 120  # 2 minutes

async def get_current_user(request: Request):
    token = request.cookies.get('sb_access_token')
    if not token:
        raise HTTPException(status_code=401, detail='No autenticado')
    # Check cache first
    now = time.time()
    cached = _auth_cache.get(token)
    if cached and (now - cached['ts']) < _CACHE_TTL:
        return cached['data']
    try:
        sb = get_supabase_auth(token)
        response = sb.auth.get_user(token)
        if not response or not response.user:
            raise HTTPException(status_code=401, detail='Usuario invalido')
        result = {'user': response.user, 'token': token}
        _auth_cache[token] = {'data': result, 'ts': now}
        return result
    except HTTPException:
        raise
    except Exception:
        _auth_cache.pop(token, None)
        raise HTTPException(status_code=401, detail='Sesion expirada')

async def get_user_profile(request: Request):
    try:
        user_data = await get_current_user(request)
        user = user_data['user']
        token = user_data['token']
        now = time.time()
        cache_key = user.id
        cached = _profile_cache.get(cache_key)
        if cached and (now - cached['ts']) < _CACHE_TTL:
            return cached['data']
        sb = get_supabase_auth(token)
        res = sb.table('profiles').select('*').eq('id', user.id).single().execute()
        _profile_cache[cache_key] = {'data': res.data, 'ts': now}
        return res.data
    except Exception:
        return None
