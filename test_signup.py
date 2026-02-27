import asyncio
from supabase_client import get_supabase_auth
from gotrue.errors import AuthApiError

async def run():
    try:
        sb = get_supabase_auth(None)
        res = sb.auth.sign_up({
            "email": "democuenta@bitacora.app",
            "password": "Password123!"
        })
        print("OK", res.user.email)
    except Exception as e:
        print("OTHER ERROR:", e)

asyncio.run(run())
