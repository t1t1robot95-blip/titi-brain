from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import os
from google import genai

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.environ["GEMINI_API_KEY"] = os.getenv("GEMINI_API_KEY", "PON_TU_LLAVE_AQUI")
client = genai.Client()

class Pregunta(BaseModel):
    texto: str

# Esta ruta muestra la cara de Titi
@app.get("/", response_class=HTMLResponse)
def leer_cara():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.post("/preguntar")
def preguntar(pregunta: Pregunta):
    try:
        prompt = f"Eres Titi, un robot niño del futuro. Responde breve, amigable, sin asteriscos ni emojis. El usuario dice: {pregunta.texto}"
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )
        respuesta_titi = response.text.replace("*", "").strip()
        return {"respuesta": respuesta_titi}
    except Exception as e:
        return {"respuesta": "Ups, tuve un problema en mi cerebro."}
