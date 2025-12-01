import os
from typing import Dict, Any, Optional

from fastapi import FastAPI, Request, Depends, HTTPException, Header, Form
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy.orm import Session
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

# Importar componentes locales
import models
import classifiers
from database import SessionLocal, engine, create_database, get_db

# --- Creación de la base de datos y tablas ---
# Esto asegura que la base de datos y las tablas se creen al iniciar la aplicación
create_database()

# --- Configuración de la aplicación FastAPI ---
app = FastAPI(
    title="SmartInbox",
    description="Un sistema para recibir, clasificar y visualizar mensajes de múltiples canales.",
    version="1.0.0"
)

# Montar directorio de archivos estáticos
app.mount("/static", StaticFiles(directory="static"), name="static")

# Configurar plantillas de Jinja2
templates = Jinja2Templates(directory="templates")

# --- Modelos de Pydantic para la validación de datos ---
class WebhookPayload(BaseModel):
    canal: str
    usuario: str
    mensaje: str
    metadata: Optional[Dict[str, Any]] = None

# --- Rutas de la API ---

@app.on_event("startup")
async def startup_event():
    """Al iniciar, asegúrate de que la base de datos esté lista."""
    create_database()

@app.get("/", include_in_schema=False)
async def root():
    """Redirige la ruta raíz al dashboard."""
    return RedirectResponse(url="/dashboard")

@app.get("/dashboard", response_class=HTMLResponse, name="ver_dashboard")
async def get_dashboard(request: Request, db: Session = Depends(get_db)):
    """Muestra el dashboard con todos los mensajes recibidos."""
    messages = db.query(models.Message).order_by(models.Message.fecha.desc()).all()
    return templates.TemplateResponse("dashboard.html", {"request": request, "messages": messages})

@app.get("/formulario", response_class=HTMLResponse, name="ver_formulario")
async def get_form(request: Request):
    """Muestra el formulario para enviar un mensaje."""
    return templates.TemplateResponse("form.html", {"request": request})

@app.post("/webhook", status_code=201, name="recibir_webhook")
async def handle_webhook(
    payload: WebhookPayload,
    x_webhook_secret: str = Header(...),
    db: Session = Depends(get_db)
):
    """
    Endpoint para recibir webhooks. Valida el secreto, clasifica
    el mensaje y lo guarda en la base de datos.
    """
    # 1. Validar el secreto del webhook
    expected_secret = os.getenv("WEBHOOK_SECRET")
    if not expected_secret or x_webhook_secret != expected_secret:
        raise HTTPException(status_code=403, detail="X-Webhook-Secret inválido.")

    # 2. Clasificar el mensaje
    categoria = classifiers.classify_message(payload.mensaje)

    # 3. Crear y guardar el mensaje en la base de datos
    new_message = models.Message(
        canal=payload.canal,
        usuario=payload.usuario,
        mensaje=payload.mensaje,
        categoria=categoria,
        message_metadata=payload.metadata
    )
    
    db.add(new_message)
    db.commit()
    db.refresh(new_message)

    return {"status": "ok", "message_id": new_message.id, "categoria": categoria}

@app.post("/enviar-form", include_in_schema=False)
async def handle_form_submission(
    canal: str = Form(...),
    usuario: str = Form(...),
    mensaje: str = Form(...),
    db: Session = Depends(get_db)
):
    """
    Procesa los datos enviados desde el formulario HTML simple,
    clasifica el mensaje y lo guarda en la base de datos.
    Luego redirige al dashboard.
    """
    # 1. Clasificar el mensaje
    categoria = classifiers.classify_message(mensaje)

    # 2. Crear y guardar el mensaje
    new_message = models.Message(
        canal=canal,
        usuario=usuario,
        mensaje=mensaje,
        categoria=categoria
    )
    
    db.add(new_message)
    db.commit()

    # 3. Redirigir al dashboard para ver el nuevo mensaje
    return RedirectResponse(url="/dashboard", status_code=303)
