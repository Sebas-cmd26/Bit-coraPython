import os
from supabase import create_client, create_async_client, ClientOptions
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv('SUPABASE_URL', '')
SUPABASE_ANON_KEY = os.getenv('SUPABASE_ANON_KEY', '')

_base_client = None

def get_supabase():
    global _base_client
    if _base_client is None:
        _base_client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    return _base_client

def get_supabase_auth(access_token):
    if access_token:
        options = ClientOptions(headers={'Authorization': f'Bearer {access_token}'})
        client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY, options=options)
        client.postgrest.auth(access_token)
    else:
        client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    return client

async def get_async_supabase_auth(access_token):
    if access_token:
        options = ClientOptions(headers={'Authorization': f'Bearer {access_token}'})
        client = await create_async_client(SUPABASE_URL, SUPABASE_ANON_KEY, options=options)
        # client.postgrest.auth(access_token) # create_async_client handles auth internally if headers are set
    else:
        client = await create_async_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    return client
