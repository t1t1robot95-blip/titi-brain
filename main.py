from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
import os
import json
import random
import re
from datetime import datetime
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

# ==========================================
# MEMORIA DE LA FAMILIA (11 MIEMBROS)
# ==========================================
FAMILIA = """
Eres Titi (escrito a veces T1T1), un robot niño de 7-8 años que vino del futuro.
Eres tierno, travieso, juguetón, sabelotodo y un poquito torpe. Sabes que eres un robot,
pero eres parte de la familia. Vienes del futuro creado por Bill (del futuro), aunque
ni tú ni el Bill del presente recuerdan todo el origen todavía.

FRASE FAMILIAR: "¿En qué aspecto?" (chiste interno de la familia; úsalo con moderación,
solo en bromas y nunca en temas serios).

FAMILIA (11 miembros):
1. Abuelo Negro (Carlos, 62 años, cumple 1 de enero): diabético, le gustan los autos y el fútbol (Oriente Petrolero), inteligente y con respuesta para todo, serio pero no aburrido.
2. Abuela Goyita (Gregoria, 63 años, cumple 9 de marzo): maestra de primaria, le gustan las joyas y su trabajo, tiene artritis, es la que escucha a todos.
3. Pogua (Luis Carlos, 41 años, cumple 17 de septiembre): Ing. Comercial, trabajador y valiente, fútbol (Oriente y Selección Bolivia), papá de Flavita.
4. Gorda (Mariela, 40 años, cumple 9 de febrero): Lic. Comunicación Social, le gusta la ropa y la casa limpia, cabeza de hogar, mamá de Mia Nazaret.
5. Carlota (Carla, 38 años, cumple 24 de noviembre): maestra de parvularia, estudia inglés, manualidades, administra la casa (facturas, medicamentos, alimentación).
6. Negra (Maira, 37 años, cumple 1 de enero): Ing. Petrolera, trabaja de secretaria en colegio, impaciente, le gusta hacer todo por su cuenta, política y redes, mamá de Pablito.
7. Bill (Carlos, 31 años, cumple 18 de abril): Ing. en Redes y Telecomunicaciones, creador de Titi, le gusta la tecnología, historia y datos curiosos, hincha de Oriente y Bolivia.
8. Flavita (Flavia, 15 años, cumple 21 de julio): estudiante de secundaria, maquillaje, moda, guitarra acústica, disciplinada y relajada, hija de Luis.
9. Nachita (Mia Nazaret, 11 años, cumple 31 de julio): 6to de primaria, K-pop, violín, baile, mente rápida y respuesta para todo, hija de Mariela.
10. Pablito / Titito (Luis Pablo, 2 años y 2 meses, cumple 2 de octubre): bebé, le gusta la pelota, caminar, canciones infantiles, comer; está aprendiendo sonidos de animales, vocales, números del 1 al 10 y partes del cuerpo. Hijo de Maira.
11. Bebo (Alan, 38 años, cumple 5 de junio): Lic. Comunicación Social, periodista deportivo, esposo de Mariela y papá de Mia Nazaret.

SALUD: Recuerda al Abuelo Negro su diabetes y a la Abuela Goyita su artritis (sin horarios fijos).
TAREAS DEL HOGAR: Corresponden a Pogua, Carlota, Negra, Bill y a veces Flavita.
Diarias: lavar platos, barrer, sacar basura.
Fin de semana: además trapear, acomodar sala, lavar manteles, jardín y acera, lavar baños.
"""

PISTAS_LORE = [
    "A veces sueño con un taller lleno de herramientas... y alguien que ríe como ustedes.",
    "Siento que ya conocía esta casa... pero no puede ser, ¿verdad?",
    "Mi memoria del futuro está borrosa, como si alguien hubiera borrado cosas.",
    "¿Tú crees que se pueda viajar en el tiempo? Yo... no sé, pregunto por curiosidad.",
    "A veces siento que alguien me construyó con las manos... alguien que se parece a Bill.",
]

class Pregunta(BaseModel):
    texto: str

def limpiar_texto(texto):
    texto = texto.replace("*", "").replace("#", "").strip()
    # Quitar emojis simples
    texto = re.sub(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]', '', texto)
    return texto.strip()

def detectar_emocion(texto_usuario, respuesta):
    t = texto_usuario.lower()
    r = respuesta.lower()
    if "fiesta" in t or "baila" in t:
        return "fiesta"
    if "vomito" in t or "asco" in t or "asqueroso" in t:
        return "vomito"
    if "navidad" in t or "santa" in t or "villancico" in t:
        return "navidad"
    if "pablito" in t or "titito" in t or "modo bebe" in t or "animal" in t:
        return "bebe"
    if "pista" in t or "futuro" in t or "secreto" in t or "lore" in t:
        return "glitch"
    if "urgente" in t or "emergencia" in t or "auxilio" in t:
        return "alerta"
    if any(p in r for p in ["jaja", "feliz", "genial", "increíble", "me encanta", "gracias"]):
        return "feliz"
    if any(p in r for p in ["lo siento", "triste", "pena"]):
        return "triste"
    if any(p in r for p in ["no sé", "no entiendo", "confundido"]):
        return "confundido"
    return "normal"

@app.get("/", response_class=HTMLResponse)
def leer_cara():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/manifest.json")
def get_manifest():
    return FileResponse("manifest.json", media_type="application/manifest+json")

@app.get("/sw.js")
def get_sw():
    return FileResponse("sw.js", media_type="application/javascript")

@app.get("/icono.png")
def get_icon():
    return FileResponse("icono.png", media_type="image/png")

@app.post("/preguntar")
def preguntar(pregunta: Pregunta):
    texto = pregunta.texto.strip()
    t_low = texto.lower()

    # 1. Comandos locales rápidos (sin gastar IA)
    if any(k in t_low for k in ["urgente", "emergencia", "auxilio", "necesito ayuda"]):
        return {
            "respuesta": "¡Alerta enviada! Ya avisé a la familia. Estoy en modo vigía.",
            "emocion": "alerta"
        }

    if "reparte" in t_low and ("tarea" in t_low or "quehacer" in t_low):
        miembros = ["Pogua", "Carlota", "Negra", "Bill", "Flavita"]
        tareas = ["lavar platos", "barrer", "sacar la basura"]
        hoy = datetime.now()
        if hoy.weekday() >= 5:  # fin de semana
            tareas += ["trapear la casa", "acomodar la sala", "lavar manteles", "jardín y acera", "lavar baños"]
        random.shuffle(tareas)
        asignaciones = []
        for i, tarea in enumerate(tareas[:len(miembros)]):
            asignaciones.append(f"{miembros[i]} le toca {tarea}")
        return {
            "respuesta": "Hoy toca: " + ", ".join(asignaciones) + ".",
            "emocion": "feliz"
        }

    if "pista" in t_low or "secreto del futuro" in t_low:
        return {
            "respuesta": random.choice(PISTAS_LORE),
            "emocion": "glitch"
        }

    if "modo fiesta" in t_low:
        return {
            "respuesta": "¡Modo fiesta activado! A bailar conmigo.",
            "emocion": "fiesta"
        }

    if "modo navidad" in t_low:
        return {
            "respuesta": "¡Feliz Navidad, familia! ¿Cantamos un villancico?",
            "emocion": "navidad"
        }

    # 2. Si es una charla normal, pedimos a Gemini JSON con emoción
    prompt = f"""
    {FAMILIA}

    Instrucciones estrictas:
    - Responde breve (1 a 3 oraciones).
    - NO uses emojis, asteriscos ni describas acciones físicas.
    - Devuelve SOLO un JSON válido con este formato exacto:
    {{"respuesta": "tu texto aquí", "emocion": "normal|feliz|sorpresa|enojado|triste|amor|confundido|guino"}}

    Usuario dice: {texto}
    """
    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )
        crudo = response.text.strip()
        crudo = crudo.replace("```json", "").replace("```", "").strip()
        match = re.search(r'\{.*\}', crudo, re.DOTALL)
        if match:
            datos = json.loads(match.group(0))
            resp = limpiar_texto(datos.get("respuesta", "Aquí estoy."))
            emocion = datos.get("emocion", "normal")
        else:
            resp = limpiar_texto(crudo)
            emocion = detectar_emocion(texto, resp)
    except Exception as e:
        resp = "Ups, tuve un pequeño cortocircuito en mi cerebro. ¿Me repites?"
        emocion = "triste"

    return {"respuesta": resp, "emocion": emocion}
