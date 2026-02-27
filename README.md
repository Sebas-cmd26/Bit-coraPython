# Bitácora Python 🚀

Una plataforma web de gestión de iniciativas y bitácoras de avance construida con **FastAPI**, **Supabase** y **Tailwind CSS**.

## ✨ Características Principales

- **Gestión de Iniciativas:** Crea proyectos, asigna etapas (Identificación, Diseño, Piloto, Escalamiento) e identifica rápidamente el progreso.
- **Bitácora de Avances:** Registra entradas cronológicas con descripciones ricas.
- **Archivos Adjuntos:** Sube documentos e imágenes (soporte para subida directa a Supabase Storage).
- **Control de Acceso (Auth):** Formularios de inicio de sesión y registro seguros con Supabase Authentication.
- **Colaboración Segura:** Invita a miembros del equipo por correo electrónico para visualizar y colaborar en las iniciativas.
- **Backend 100% Asíncrono:** Arquitectura de consultas a base de datos ultra-rápida utilizando conexiones no bloqueantes (`asyncio` en FastAPI).
- **Diseño Moderno:** Interfaz interactiva y moderna con modo oscuro nativo, animaciones dinámicas, Glassmorphism y utilidades de Tailwind CSS.

## 🛠️ Tecnologías Utilizadas

- **Backend:** Python 3.12, FastAPI, Uvicorn, Python-Multipart.
- **Base de Datos & Auth:** Supabase (Database, Auth, Storage).
- **Frontend:** Jinja2 Templates, HTML5, Vanilla JavaScript, Tailwind CSS (Vía CDN con plugins).
- **Conectividad Asíncrona:** `supabase-py` (v2 Async API) y `httpx`.

## 🚀 Instalación y Despliegue Local

Sigue estos pasos para correr la aplicación en tu entorno de desarrollo local.

### 1. Clonar el repositorio
```bash
git clone git@github.com:Sebas-cmd26/Bit-coraPython.git
cd Bit-coraPython
```

### 2. Entorno Virtual (Recomendado)
Crea y activa un entorno virtual de Python:
```bash
python -m venv venv
# En Windows:
.\venv\Scripts\activate
# En Mac/Linux:
source venv/bin/activate
```

### 3. Instalar Dependencias
```bash
pip install -r requirements.txt
```

*(Si no existe un archivo `requirements.txt`, asegúrate de instalar las librerías fundamentales: `fastapi`, `uvicorn`, `supabase`, `python-dotenv`, `python-multipart`, y `jinja2`).*

### 4. Configurar Variables de Entorno
Crea un archivo `.env` en la raíz del proyecto y añade tus credenciales de Supabase:
```ini
SUPABASE_URL=tu_url_de_supabase_aqui
SUPABASE_ANON_KEY=tu_anon_key_de_supabase_aqui
```

### 5. Iniciar el Servidor de Desarrollo
Ejecuta la aplicación usando Uvicorn:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
La aplicación estará disponible en [http://localhost:8000](http://localhost:8000).

## 📄 Estructura del Proyecto

```text
📁 bitacora-python/
├── 📄 main.py              # Rutas principales y lógica del servidor FastAPI
├── 📄 supabase_client.py   # Configuración de los clientes síncronos/asíncronos
├── 📄 auth.py              # Middleware y utilidades de autenticación HTTP
├── 📁 templates/           # Plantillas HTML con Jinja2 (dashboard, login, detalle)
├── 📁 static/              # Archivos estáticos
└── 📄 .env                 # Variables de entorno (no incluido en el repo)
```

## 🤝 Contribución
Las contribuciones o modificaciones a la lógica de negocio deben respetar la filosofía de arquitectura asíncrona implementada en `main.py` para evitar cuellos de botella mediante el bloqueo del event loop principal.
