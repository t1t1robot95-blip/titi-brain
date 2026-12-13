from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
from google import genai

app = FastAPI()

# Permitir que la App de Titi (en tu teléfono) se conecte a este servidor
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 🔴 IMPORTANTE: Configura tu llave de Gemini en Render (en la sección "Environment Variables")
# y usa os.getenv para leerla aquí.
os.environ["GEMINI_API_KEY"] = os.getenv("GEMINI_API_KEY", "PON_TU_LLAVE_AQUI")
client = genai.Client()

class Pregunta(BaseModel):
    texto: str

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
