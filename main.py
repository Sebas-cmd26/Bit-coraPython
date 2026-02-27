import os
from datetime import datetime, date
from typing import Optional
from concurrent.futures import ThreadPoolExecutor
from fastapi import FastAPI, Request, Form, Depends, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv

import asyncio
from supabase_client import get_supabase, get_supabase_auth, get_async_supabase_auth
from auth import get_current_user, get_user_profile

load_dotenv()

app = FastAPI(title="Bitacora Python")

os.makedirs("static/css", exist_ok=True)
os.makedirs("static/js", exist_ok=True)
os.makedirs("templates", exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

ETAPAS = [
    "Identificación de oportunidad",
    "Diseño Integral",
    "Implementación de piloto",
    "Escalamiento y mejora continua",
]


def fmt_fecha(date_str):
    if not date_str:
        return ""
    try:
        dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        meses = ["ene","feb","mar","abr","may","jun","jul","ago","sep","oct","nov","dic"]
        return f"{dt.day:02d} {meses[dt.month-1]} {dt.year}"
    except Exception:
        return str(date_str)[:10]


templates.env.globals["fmt_fecha"] = fmt_fecha
templates.env.globals["etapas"] = ETAPAS
templates.env.globals["today"] = lambda: date.today().isoformat()


@app.get("/")
async def root(request: Request):
    token = request.cookies.get("sb_access_token")
    if token:
        try:
            sb = get_supabase_auth(token)
            sb.auth.get_user(token)
            return RedirectResponse(url="/dashboard", status_code=302)
        except Exception:
            pass
    return RedirectResponse(url="/login", status_code=302)


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    token = request.cookies.get("sb_access_token")
    if token:
        try:
            sb = get_supabase_auth(token)
            sb.auth.get_user(token)
            return RedirectResponse(url="/dashboard", status_code=302)
        except Exception:
            pass
    return templates.TemplateResponse("login.html", {"request": request, "error": None})


@app.post("/login")
async def login(request: Request):
    form = await request.form()
    email = form.get("email", "").strip()
    password = form.get("password", "")
    action = form.get("action", "login")
    if not email or not password:
        return templates.TemplateResponse("login.html", {"request": request, "error": "Ingresa email y contrasena."})
    try:
        sb = get_supabase()
        if action == "signup":
            sb.auth.sign_up({"email": email, "password": password})
            return templates.TemplateResponse("login.html", {"request": request, "error": None, "message": "Cuenta creada! Revisa tu correo para confirmar."})
        else:
            response = sb.auth.sign_in_with_password({"email": email, "password": password})
            res = RedirectResponse(url="/dashboard", status_code=302)
            res.set_cookie(key="sb_access_token", value=response.session.access_token, httponly=True, secure=False, samesite="Lax")
            res.set_cookie(key="sb_refresh_token", value=response.session.refresh_token, httponly=True, secure=False, samesite="Lax")
            return res
    except Exception as e:
        msg = str(e)
        if "Invalid login credentials" in msg:
            msg = "Credenciales incorrectas. Verifica tu email y contrasena."
        return templates.TemplateResponse("login.html", {"request": request, "error": msg})

@app.post("/logout")
async def logout(request: Request):
    response = RedirectResponse(url="/login", status_code=302)
    response.delete_cookie("sb_access_token")
    response.delete_cookie("sb_refresh_token")
    token = request.cookies.get("sb_access_token")
    if token:
        try:
            get_supabase_auth(token).auth.sign_out()
        except Exception:
            pass
    return response


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    try:
        user_data = await get_current_user(request)
    except HTTPException:
        return RedirectResponse(url="/login", status_code=302)
    token = user_data["token"]
    # Run profile fetch + data query in parallel
    def q_dash():
        s = get_supabase_auth(token)
        return s.table("iniciativas").select("*").order("created_at", desc=True).execute()
    with ThreadPoolExecutor(max_workers=1) as pool:
        f_dash = pool.submit(q_dash)
    profile = await get_user_profile(request)
    is_admin = profile.get("role") == "admin" if profile else False
    iniciativas = f_dash.result().data or []
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "iniciativas": iniciativas,
        "etapas": ETAPAS,
        "user": user_data["user"],
        "is_admin": is_admin,
        "error": None,
    })


@app.post("/dashboard/nueva")
async def crear_iniciativa(request: Request):
    try:
        user_data = await get_current_user(request)
    except HTTPException:
        return RedirectResponse(url="/login", status_code=302)
    form = await request.form()
    codigo = form.get("codigo", "").strip()
    nombre = form.get("nombre", "").strip()
    etapa = form.get("etapa", ETAPAS[0])
    token = user_data["token"]
    sb = get_supabase_auth(token)
    try:
        sb.table("iniciativas").insert({
            "codigo": codigo,
            "nombre": nombre,
            "etapa": etapa,
            "owner_id": user_data["user"].id,
        }).execute()
    except Exception:
        pass
    return RedirectResponse(url="/dashboard", status_code=302)


@app.post("/dashboard/eliminar/{iniciativa_id}")
async def eliminar_iniciativa(request: Request, iniciativa_id: str):
    try:
        user_data = await get_current_user(request)
    except HTTPException:
        return RedirectResponse(url="/login", status_code=302)
    token = user_data["token"]
    sb = get_supabase_auth(token)
    try:
        def del_reg():
            sb.table("bitacora_registros").delete().eq("iniciativa_id", iniciativa_id).execute()
        def del_mem():
            sb.table("initiative_members").delete().eq("iniciativa_id", iniciativa_id).execute()
        with ThreadPoolExecutor(max_workers=2) as pool:
            pool.submit(del_reg)
            pool.submit(del_mem)
        sb.table("iniciativas").delete().eq("id", iniciativa_id).execute()
    except Exception:
        pass
    return RedirectResponse(url="/dashboard", status_code=302)


@app.get("/dashboard/iniciativas/{iniciativa_id}", response_class=HTMLResponse)
async def detalle_iniciativa(request: Request, iniciativa_id: str):
    try:
        user_data = await get_current_user(request)
    except HTTPException:
        return RedirectResponse(url="/login", status_code=302)
    token = user_data["token"]
    profile = await get_user_profile(request)
    is_admin = profile.get("role") == "admin" if profile else False
    sb_async = await get_async_supabase_auth(token)
    # Run queries concurrently using asyncio.gather
    async def fetch_ini():
        return await sb_async.table("iniciativas").select("*").eq("id", iniciativa_id).single().execute()
    async def fetch_reg():
        return await sb_async.table("bitacora_registros").select("*").eq("iniciativa_id", iniciativa_id).order("fecha", desc=True).execute()
    async def fetch_mem():
        return await sb_async.table("initiative_members").select("*, profiles(*)").eq("iniciativa_id", iniciativa_id).execute()
    
    res_ini, res_reg, res_mem = await asyncio.gather(fetch_ini(), fetch_reg(), fetch_mem(), return_exceptions=True)
    
    iniciativa = res_ini.data if not isinstance(res_ini, Exception) else None
    if not iniciativa:
        return RedirectResponse(url="/dashboard", status_code=302)
        
    registros = res_reg.data if not isinstance(res_reg, Exception) else []
    members = res_mem.data if not isinstance(res_mem, Exception) else []
    
    # Get owner email
    owner_email = None
    if iniciativa.get("owner_id"):
        try:
            ow = await sb_async.table("profiles").select("email").eq("id", iniciativa["owner_id"]).single().execute()
            if ow.data:
                owner_email = ow.data.get("email", "")
        except Exception:
            pass
    return templates.TemplateResponse("detalle.html", {
        "request": request,
        "iniciativa": iniciativa,
        "registros": registros,
        "members": members,
        "etapas": ETAPAS,
        "user": user_data["user"],
        "is_admin": is_admin,
        "today": date.today().isoformat(),
        "owner_email": owner_email,
        "error": None,
    })


@app.post("/dashboard/iniciativas/{iniciativa_id}/editar")
async def editar_iniciativa(request: Request, iniciativa_id: str):
    try:
        user_data = await get_current_user(request)
    except HTTPException:
        return RedirectResponse(url="/login", status_code=302)
    form = await request.form()
    nombre = form.get("nombre", "").strip()
    codigo = form.get("codigo", "").strip()
    etapa = form.get("etapa", "")
    token = user_data["token"]
    sb = get_supabase_auth(token)
    update = {}
    if nombre:
        update["nombre"] = nombre
    if codigo:
        update["codigo"] = codigo
    if etapa:
        update["etapa"] = etapa
    if update:
        try:
            sb.table("iniciativas").update(update).eq("id", iniciativa_id).execute()
        except Exception as e:
            pass
    return RedirectResponse(url=f"/dashboard/iniciativas/{iniciativa_id}", status_code=302)


@app.post("/dashboard/iniciativas/{iniciativa_id}/finalizar")
async def finalizar_iniciativa(request: Request, iniciativa_id: str):
    try:
        user_data = await get_current_user(request)
    except HTTPException:
        return RedirectResponse(url="/login", status_code=302)
    token = user_data["token"]
    sb = get_supabase_auth(token)
    sb.table("iniciativas").update({"etapa": "Escalamiento y mejora continua"}).eq("id", iniciativa_id).execute()
    return RedirectResponse(url=f"/dashboard/iniciativas/{iniciativa_id}", status_code=302)


@app.post("/dashboard/iniciativas/{iniciativa_id}/registro")
async def agregar_registro(
    request: Request,
    iniciativa_id: str,
    fecha: str = Form(default=""),
    descripcion: str = Form(default=""),
    adjunto_file: Optional[UploadFile] = File(default=None),
):
    try:
        user_data = await get_current_user(request)
    except HTTPException:
        return RedirectResponse(url="/login", status_code=302)
    if not fecha:
        fecha = date.today().isoformat()
    descripcion = descripcion.strip()
    adjunto_url = None
    # Handle file upload
    print(f"[DEBUG FILE] adjunto_file={adjunto_file}, type={type(adjunto_file)}")
    if adjunto_file and adjunto_file.filename:
        print(f"[DEBUG FILE] filename=\'{adjunto_file.filename}\', content_type=\'{adjunto_file.content_type}\', size={adjunto_file.size}")
        token = user_data["token"]
        sb_upload = get_supabase_auth(token)
        try:
            import uuid
            file_content = await adjunto_file.read()
            print(f"[DEBUG FILE] Read {len(file_content)} bytes")
            if len(file_content) > 0:
                import io
                ext = os.path.splitext(adjunto_file.filename)[1].lower()
                safe_name = f"{uuid.uuid4().hex}{ext}"
                file_path = f"{iniciativa_id}/{safe_name}"
                content_type = adjunto_file.content_type or "application/octet-stream"
                print(f"[DEBUG FILE] Uploading path={file_path}, ct={content_type}")
                import tempfile
                tmp_name = ""
                try:
                    # Windows locks the file while open, so we MUST close it before Supabase can read it
                    tmp = tempfile.NamedTemporaryFile(delete=False)
                    tmp_name = tmp.name
                    tmp.write(file_content)
                    tmp.close()
                    sb_upload.storage.from_("adjuntos-bitacora-python").upload(
                        path=file_path,
                        file=tmp_name,
                        file_options={"content-type": content_type, "upsert": "true"},
                    )
                finally:
                    if os.path.exists(tmp_name):
                        try:
                            os.unlink(tmp_name)
                        except Exception:
                            pass
                adjunto_nombre = adjunto_file.filename
                adjunto_url = sb_upload.storage.from_("adjuntos-bitacora-python").get_public_url(file_path)
                print(f"[DEBUG FILE] Upload OK! {adjunto_nombre} -> {adjunto_url}")
            else:
                print("[DEBUG FILE] Empty file content, skipping upload")
        except Exception as e:
            import traceback
            print(f"[UPLOAD ERROR] {type(e).__name__}: {e}")
            traceback.print_exc()
    else:
        print("[DEBUG FILE] No file attached or empty filename")
    
    token = user_data["token"]
    sb = get_supabase_auth(token)
    
    insert_data = {
        "iniciativa_id": iniciativa_id,
        "fecha": fecha,
        "descripcion": descripcion,
        "adjunto_url": adjunto_url,
        "adjunto_nombre": adjunto_nombre,
    }
    
    sb.table("bitacora_registros").insert(insert_data).execute()
    print(f"[DEBUG] Record inserted with adjunto_url={adjunto_url}, adjunto_nombre={adjunto_nombre}")
    return RedirectResponse(url=f"/dashboard/iniciativas/{iniciativa_id}", status_code=302)


@app.post("/dashboard/iniciativas/{iniciativa_id}/registro/{registro_id}/editar")
async def editar_registro(request: Request, iniciativa_id: str, registro_id: str):
    try:
        user_data = await get_current_user(request)
    except HTTPException:
        return RedirectResponse(url="/login", status_code=302)
    form = await request.form()
    fecha = form.get("fecha", "")
    descripcion = form.get("descripcion", "").strip()
    adjunto_url = form.get("adjunto_url", "").strip() or None
    token = user_data["token"]
    sb = get_supabase_auth(token)
    update = {"descripcion": descripcion}
    if fecha:
        update["fecha"] = fecha
    if adjunto_url:
        update["adjunto_url"] = adjunto_url
    sb.table("bitacora_registros").update(update).eq("id", registro_id).execute()
    return RedirectResponse(url=f"/dashboard/iniciativas/{iniciativa_id}", status_code=302)


@app.post("/dashboard/iniciativas/{iniciativa_id}/registro/{registro_id}/eliminar")
async def eliminar_registro(request: Request, iniciativa_id: str, registro_id: str):
    try:
        user_data = await get_current_user(request)
    except HTTPException:
        return RedirectResponse(url="/login", status_code=302)
    token = user_data["token"]
    sb = get_supabase_auth(token)
    sb.table("bitacora_registros").delete().eq("id", registro_id).execute()
    return RedirectResponse(url=f"/dashboard/iniciativas/{iniciativa_id}", status_code=302)


@app.post("/dashboard/iniciativas/{iniciativa_id}/miembro/invitar")
async def invitar_miembro(request: Request, iniciativa_id: str):
    try:
        user_data = await get_current_user(request)
    except HTTPException:
        return RedirectResponse(url="/login", status_code=302)
    form = await request.form()
    email = form.get("email", "").strip()
    token = user_data["token"]
    sb = get_supabase_auth(token)
    try:
        profile_res = sb.table("profiles").select("id").eq("email", email).single().execute()
        if profile_res.data:
            sb.table("initiative_members").insert({
                "iniciativa_id": iniciativa_id,
                "user_id": profile_res.data["id"],
            }).execute()
    except Exception:
        pass
    return RedirectResponse(url=f"/dashboard/iniciativas/{iniciativa_id}", status_code=302)


@app.post("/dashboard/iniciativas/{iniciativa_id}/miembro/{member_id}/quitar")
async def quitar_miembro(request: Request, iniciativa_id: str, member_id: str):
    try:
        user_data = await get_current_user(request)
    except HTTPException:
        return RedirectResponse(url="/login", status_code=302)
    token = user_data["token"]
    sb = get_supabase_auth(token)
    sb.table("initiative_members").delete().eq("id", member_id).execute()
    return RedirectResponse(url=f"/dashboard/iniciativas/{iniciativa_id}", status_code=302)


@app.post("/upload/{iniciativa_id}")
async def upload_file(request: Request, iniciativa_id: str, file: UploadFile = File(...)):
    try:
        user_data = await get_current_user(request)
    except HTTPException:
        return JSONResponse({"error": "No autenticado"}, status_code=401)
    token = user_data["token"]
    sb = get_supabase_auth(token)
    content = await file.read()
    filename = f"{iniciativa_id}/{file.filename}"
    try:
        sb.storage.from_("adjuntos-bitacora-python").upload(filename, content, {"content-type": file.content_type or "application/octet-stream"})
        url = sb.storage.from_("adjuntos-bitacora-python").get_public_url(filename)
        return JSONResponse({"url": url})
    except Exception as e:
        return JSONResponse({"url": "", "error": str(e)})
