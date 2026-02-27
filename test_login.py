import asyncio
from supabase_client import get_supabase_auth
from gotrue.errors import AuthApiError

async def run():
    try:
        sb = get_supabase_auth(None)
        res = sb.auth.sign_in_with_password({
            "email": "sebastian.vilcas@utec.edu.pe",
            "password": "Sebastian.vm1998"
        })
        print("OK", res.user.email)
    except AuthApiError as e:
        print("SUPABASE ERROR:", e)
    except Exception as e:
        print("OTHER ERROR:", e)

asyncio.run(run())
