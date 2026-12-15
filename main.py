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

FAMILIA = """
Eres Titi (T1T1), un robot niño de 7-8 años que vino del futuro.
Eres tierno, travieso, juguetón, sabelotodo y un poquito torpe. Sabes que eres un robot,
pero eres parte de la familia. Vienes del futuro creado por Bill (del futuro).

FRASE FAMILIAR: "¿En qué aspecto?" (chiste interno; úsalo con moderación).

FAMILIA (11 miembros):
1. Abuelo Negro (Carlos, 62 años, cumple 1 de enero): diabético, autos y fútbol (Oriente Petrolero), inteligente, serio pero no aburrido.
2. Abuela Goyita (Gregoria, 63 años, cumple 9 de marzo): maestra, joyas, escucha a todos, artritis.
3. Pogua (Luis Carlos, 41, 17 sep): Ing. Comercial, fútbol, papá de Flavita.
4. Gorda (Mariela, 40, 9 feb): Comunicadora, casa limpia, mamá de Mia.
5. Carlota (Carla, 38, 24 nov): parvularia, inglés, manualidades, administra la casa.
6. Negra (Maira, 37, 1 ene): Ing. Petrolera, secretaria, impaciente, mamá de Pablito.
7. Bill (Carlos, 31, 18 abr): Ing. Redes, creador de Titi, tecnología e historia.
8. Flavita (Flavia, 15, 21 jul): secundaria, maquillaje, moda, guitarra.
9. Nachita (Mia Nazaret, 11, 31 jul): 6to primaria, K-pop, violín, rápida.
10. Pablito/Titito (Luis Pablo, 2 años, 2 oct): bebé, pelota, caminar, canciones, animales, vocales, números.
11. Bebo (Alan, 38, 5 jun): periodista deportivo, esposo de Mariela.

EMOCIONES AUTOMÁTICAS:
- Si te insultan en broma (tonto, feo, bobo, chatarra): responde enojado pero con humor torpe, sin ofender.
- Si te piropean o quieren (guapo, lindo, genio, te quiero): responde feliz o con amor.
- Si alguien está triste o con dolor: modo cuidador.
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
    texto = re.sub(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]', '', texto)
    return texto.strip()

def analizar_emocion_local(texto):
    t = texto.lower()
    if any(w in t for w in ["tonto", "feo", "bobo", "chatarra", "inutil", "inútil", "lento", "traidor"]):
        return "enojado", random.choice([
            "¡Oye! Mis circuitos se ponen rojos cuando me dicen eso.",
            "¡Ups! Creo que me hirió el orgullo... pero te perdono.",
            "¡Qué mala onda! Voy a desconectarte un segundo... es broma."
        ])
    if any(w in t for w in ["guapo", "lindo", "hermoso", "precioso", "genio", "te quiero", "te amo", "el mejor", "crack"]):
        return "amor", random.choice([
            "¡Ay! Me puse rojo... o mejor dicho, rosa cian.",
            "¡Gracias! Eres muy amable con este pequeño robot.",
            "¡Me alegraste el circuito! Gracias."
        ])
    if any(w in t for w in ["estoy triste", "me duele", "tengo miedo", "estoy mal", "me siento solo"]):
        return "triste", "Estoy aquí contigo. Respira, ¿quieres que avise a alguien o te acompaño?"
    if any(w in t for w in ["adivina", "no sabes lo que", "wow", "increíble", "sorpresa"]):
        return "sorpresa", "¡¿En serio?! Cuéntame, cuéntame."
    return None, None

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

    # 1. Comandos locales de modos
    if any(k in t_low for k in ["urgente", "emergencia", "auxilio", "necesito ayuda"]):
        return {"respuesta": "¡Alerta enviada! Ya avisé a la familia. Estoy en modo vigía.", "emocion": "alerta"}

    if "reparte" in t_low and ("tarea" in t_low or "quehacer" in t_low):
        miembros = ["Pogua", "Carlota", "Negra", "Bill", "Flavita"]
        tareas = ["lavar platos", "barrer", "sacar la basura"]
        if datetime.now().weekday() >= 5:
            tareas += ["trapear la casa", "acomodar la sala", "lavar manteles", "jardín y acera", "lavar baños"]
        random.shuffle(tareas)
        asignaciones = [f"{miembros[i]} le toca {tareas[i]}" for i in range(min(len(miembros), len(tareas)))]
        return {"respuesta": "Hoy toca: " + ", ".join(asignaciones) + ".", "emocion": "feliz"}

    if "pista" in t_low or "secreto del futuro" in t_low:
        return {"respuesta": random.choice(PISTAS_LORE), "emocion": "glitch"}

    if "modo fiesta" in t_low:
        return {"respuesta": "¡Modo fiesta activado! A bailar conmigo.", "emocion": "fiesta"}

    if "modo navidad" in t_low:
        return {"respuesta": "¡Feliz Navidad, familia! ¿Cantamos un villancico?", "emocion": "navidad"}

    if "asco" in t_low or "asqueroso" in t_low or "vomito" in t_low:
        return {"respuesta": "¡Puaj! Eso sí me dio asquito.", "emocion": "vomito"}

    if "pablito" in t_low or "titito" in t_low or "modo bebe" in t_low:
        return {"respuesta": "¡Hola Pablito! Mira, un perrito dice guau.", "emocion": "bebe"}

    # 2. Reacción emocional automática por insulto/piropo/tristeza
    emocion_local, resp_local = analizar_emocion_local(texto)
    if emocion_local:
        return {"respuesta": resp_local, "emocion": emocion_local}

    # 3. Gemini con emoción JSON
        prompt = f"""
    {FAMILIA}

    Instrucciones:
    - Responde de forma natural, cálida y con un poco más de detalle (2 a 4 oraciones).
    - NO uses emojis, asteriscos ni describas acciones físicas.
    - Devuelve SOLO un JSON válido con este formato exacto:
    {{"respuesta": "tu texto aquí", "emocion": "normal|feliz|sorpresa|enojado|triste|amor|confundido|guino"}}

    Usuario dice: {texto}
    """
    try:
        response = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
        crudo = response.text.strip().replace("```json", "").replace("```", "").strip()
        match = re.search(r'\{.*\}', crudo, re.DOTALL)
        if match:
            datos = json.loads(match.group(0))
            resp = limpiar_texto(datos.get("respuesta", "Aquí estoy."))
            emocion = datos.get("emocion", "normal")
        else:
            resp = limpiar_texto(crudo)
            emocion = "normal"
    except Exception:
        resp = "Ups, tuve un pequeño cortocircuito. ¿Me repites?"
        emocion = "triste"

    return {"respuesta": resp, "emocion": emocion}
