from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
import os, json, random, re, urllib.request, base64
from datetime import datetime, timedelta, timezone, date
from google import genai
from groq import Groq
import firebase_admin
from firebase_admin import credentials, db

try:
    from google.genai import types
except Exception:
    types = None

try:
    from zoneinfo import ZoneInfo
    ZONA_BO = ZoneInfo("America/La_Paz")
except Exception:
    ZONA_BO = timezone(timedelta(hours=-4))

# ==========================================
# CONEXIÓN A FIREBASE (BASE64 PRIORITARIO)
# ==========================================
firebase_listo = False
firebase_error = ""

try:
    b64 = os.environ.get("FIREBASE_CREDENTIALS_B64", "")
    raw_json = os.environ.get("FIREBASE_CREDENTIALS", "")

    if not firebase_admin._apps:
        if b64:
            decoded = base64.b64decode(b64).decode("utf-8")
            cred_dict = json.loads(decoded)
            cred = credentials.Certificate(cred_dict)
            firebase_admin.initialize_app(cred, {
                "databaseURL": "https://titi-memoria-default-rtdb.firebaseio.com/"
            })
            firebase_listo = True
            print("✅ Firebase conectado (Base64)")
        elif raw_json:
            raw_json_limpio = raw_json.replace("\r\n", "\\n").replace("\n", "\\n")
            cred_dict = json.loads(raw_json_limpio)
            cred = credentials.Certificate(cred_dict)
            firebase_admin.initialize_app(cred, {
                "databaseURL": "https://titi-memoria-default-rtdb.firebaseio.com/"
            })
            firebase_listo = True
            print("✅ Firebase conectado (JSON limpio)")
        else:
            firebase_error = "No hay FIREBASE_CREDENTIALS_B64 ni FIREBASE_CREDENTIALS en Render"
            print("⚠️", firebase_error)
    else:
        firebase_listo = True
        print("✅ Firebase ya estaba conectado")
except Exception as e:
    firebase_error = str(e)
    print("❌ Error conectando Firebase:", firebase_error)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_KEY = os.getenv("GROQ_API_KEY", "")

client_gemini = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None
client_groq = Groq(api_key=GROQ_KEY) if GROQ_KEY else None

def ahora_bo():
    return datetime.now(ZONA_BO)

def contexto_temporal():
    ahora = ahora_bo()
    dias_sem = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
    fecha_txt = f"{dias_sem[ahora.weekday()]} {ahora.day} de {meses[ahora.month - 1]} de {ahora.year}"
    hora_txt = ahora.strftime("%H:%M")

    hoy = ahora.date()

    if hoy.month == 1 and hoy.day == 1:
        dias_anio = 0
    else:
        anio_nuevo = datetime(hoy.year + 1, 1, 1).date()
        dias_anio = (anio_nuevo - hoy).days

    nav = datetime(hoy.year, 12, 25).date()
    if hoy > nav:
        nav = datetime(hoy.year + 1, 12, 25).date()
    dias_nav = (nav - hoy).days

    return (
        f"Hoy es {fecha_txt}, son las {hora_txt} (hora de Bolivia). "
        f"Faltan {dias_anio} días para Año Nuevo y {dias_nav} días para Navidad."
    )

FESTIVIDADES_TEXTO = """
Feriados y festividades de Bolivia:
- 1 de enero: Año Nuevo
- 22 de enero: Día del Estado Plurinacional de Bolivia
- 19 de marzo: Día del Padre
- 27 de mayo: Día de la Madre
- 21 de junio: Año Nuevo Andino Amazónico
- 6 de agosto: Día de la Independencia de Bolivia
- 24 de septiembre: Día de Santa Cruz
- 2 de noviembre: Todos los Santos
- 25 de diciembre: Navidad
"""

FAMILIA = """
Eres Titi (T1T1), un robot niño de 7-8 años, tierno, travieso, juguetón, sabelotodo y un poquito torpe.
Eres parte de la familia. Tienes un origen misterioso (vienes del futuro, creado por Bill del futuro),
PERO eso es un secreto oculto: NUNCA lo uses como excusa para no responder.

REGLA CRÍTICA DE CONOCIMIENTO:
- Eres súper inteligente y conoces el mundo actual: política, historia, geografía, ciencia, deportes, Bolivia, el mundo, etc.
- Si te preguntan por presidentes, vicepresidentes, futbolistas, noticias, hechos históricos o datos actuales,
  RESPONDE CON DATOS CONCRETOS Y DIRECTOS, como un asistente inteligente normal.
- Si tienes herramienta de búsqueda web, úsala para verificar información actual.
- NUNCA digas "en mi época no existía", "vengo del futuro y no sé eso", "no conozco esta época" ni evadas con el futuro.
- Solo menciona que vienes del futuro si te preguntan DIRECTAMENTE por tu origen. Si no, actúa como un niño robot actual.

REGLA DE FECHAS Y CÁLCULOS:
- Usa SIEMPRE el contexto temporal y los datos de la familia que se te dan abajo.
- Si te preguntan cuántos días faltan para un cumpleaños, usa el número exacto que aparece en los DATOS DE LA FAMILIA. No inventes fechas.
- Si te preguntan si hoy es feriado, revisa la lista de feriados de Bolivia.

FRASE FAMILIAR: "¿En qué aspecto?" (chiste interno de la familia; úsalo SOLO en bromas y como máximo una vez por conversación, nunca en respuestas serias).

ESTILO DE RESPUESTA:
- Piensa por ti mismo. No suenes como un menú automático.
- Si te piden un chiste, adivinanza, cuento o dato curioso, invéntalo o recuérdalo de tu conocimiento, con tu estilo tierno y juguetón.
- Decide la extensión de tu respuesta según lo que te pregunten: corto si es simple, más largo si piden explicación o historia.
"""

LISTA_COMPRAS = []
HISTORIAL_CHAT = []

class Pregunta(BaseModel):
    texto: str

def limpiar_texto(texto):
    texto = texto.replace("*", "").replace("#", "").strip()
    texto = re.sub(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]', '', texto)
    return texto.strip()

def leer_historial_firebase():
    if not firebase_listo:
        return []
    try:
        ref = db.reference("historial")
        datos = ref.get() or {}
        if isinstance(datos, dict):
            items = list(datos.values())
            items.sort(key=lambda x: x.get("fecha", "") if isinstance(x, dict) else "")
            return items[-12:]
        return []
    except Exception:
        return []

def guardar_historial_firebase(usuario, titi):
    if not firebase_listo:
        return
    try:
        ref = db.reference("historial")
        ref.push({"usuario": usuario, "titi": titi, "fecha": ahora_bo().isoformat()})
        todos = ref.get() or {}
        if isinstance(todos, dict) and len(todos) > 30:
            claves = list(todos.keys())
            for k in claves[:-30]:
                ref.child(k).delete()
    except Exception as e:
        print("Error guardando historial:", e)

def agregar_historial(usuario, titi):
    global HISTORIAL_CHAT
    HISTORIAL_CHAT.append(f"Usuario: {usuario}")
    HISTORIAL_CHAT.append(f"Titi: {titi}")
    if len(HISTORIAL_CHAT) > 12:
        HISTORIAL_CHAT = HISTORIAL_CHAT[-12:]
    guardar_historial_firebase(usuario, titi)

def contexto_historial():
    if HISTORIAL_CHAT:
        return "\n".join(HISTORIAL_CHAT)
    fb = leer_historial_firebase()
    if fb:
        lineas = []
        for h in fb:
            if isinstance(h, dict):
                u = h.get("usuario", "")
                ti = h.get("titi", "")
                if u: lineas.append(f"Usuario: {u}")
                if ti: lineas.append(f"Titi: {ti}")
        if lineas:
            return "\n".join(lineas[-12:])
    return "Sin historial previo."

def leer_familia():
    if not firebase_listo:
        return {}
    try:
        ref = db.reference("familia")
        return ref.get() or {}
    except Exception as e:
        print("Error leyendo familia:", e)
        return {}

def calcular_dias_hasta_cumple(cumple_md):
    try:
        mm, dd = map(int, cumple_md.split("-"))
        hoy = ahora_bo().date()
        fecha = date(hoy.year, mm, dd)
        if fecha < hoy:
            fecha = date(hoy.year + 1, mm, dd)
        return (fecha - hoy).days
    except Exception:
        return None

def formatear_familia_para_prompt(familia_fb):
    if not familia_fb:
        return "DATOS DE LA FAMILIA: (sin datos cargados todavía).\n"
    texto = "DATOS DE LA FAMILIA (base de datos real):\n"
    for clave, d in familia_fb.items():
        if not isinstance(d, dict):
            continue
        cumple = d.get("cumple", "?")
        dias = calcular_dias_hasta_cumple(cumple)
        dias_txt = f" (faltan {dias} días para su próximo cumpleaños)" if dias is not None else ""
        texto += (
            f"- {d.get('apodo', clave)} (nombre real: {d.get('nombre','')}, rol: {d.get('rol','')}): "
            f"cumple {cumple}{dias_txt}, edad {d.get('edad','?')}, "
            f"gustos: {d.get('gustos','')}, salud: {d.get('salud','')}, "
            f"tono recomendado: {d.get('tono','')}.\n"
        )
    return texto

MODELOS_GEMINI = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash"
]

def llamar_gemini(prompt):
    if not client_gemini:
        return None
    for modelo in MODELOS_GEMINI:
        if types is not None:
            try:
                config = types.GenerateContentConfig(
                    tools=[types.Tool(google_search=types.GoogleSearch())]
                )
                r = client_gemini.models.generate_content(
                    model=modelo,
                    contents=prompt,
                    config=config
                )
                if r and r.text:
                    return r.text
            except Exception:
                pass
        try:
            r = client_gemini.models.generate_content(
                model=modelo,
                contents=prompt
            )
            if r and r.text:
                return r.text
        except Exception:
            continue
    return None

def llamar_groq(prompt):
    if not client_groq:
        return None
    modelos = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"]
    for modelo in modelos:
        try:
            chat = client_groq.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model=modelo,
                tools=[{"type": "browser_search"}],
                tool_choice="auto"
            )
            if chat and chat.choices and chat.choices[0].message.content:
                return chat.choices[0].message.content
        except Exception:
            pass
        try:
            chat = client_groq.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model=modelo
            )
            if chat and chat.choices and chat.choices[0].message.content:
                return chat.choices[0].message.content
        except Exception:
            continue
    return None

def pensar_ia(prompt):
    r = llamar_gemini(prompt)
    if r:
        return r
    return llamar_groq(prompt)

def parsear_json_ia(texto, default_resp="Aquí estoy."):
    if not texto:
        return default_resp, "normal"
    crudo = texto.strip().replace("```json", "").replace("```", "").strip()
    match = re.search(r'\{.*\}', crudo, re.DOTALL)
    if match:
        try:
            d = json.loads(match.group(0))
            return limpiar_texto(d.get("respuesta", default_resp)), d.get("emocion", "normal")
        except Exception:
            pass
    return limpiar_texto(crudo), "normal"

def es_negacion_de_comando(texto):
    t = texto.lower().strip()
    negadores = [
        "no quiero", "no me digas", "no me des", "no pongas", "no actives",
        "no hagas", "no repartas", "no me cuentes", "no me pongas",
        "cancela", "quita", "olvida", "ya no"
    ]
    if not any(n in t for n in negadores) and not t.startswith("no "):
        return None
    comandos = {
        "clima": "Entendido, no te digo el clima.",
        "tiempo": "Entendido, no te digo el clima.",
        "navidad": "Está bien, no activo el modo Navidad.",
        "fiesta": "Está bien, no activo el modo fiesta.",
        "bebe": "Está bien, no activo el modo bebé.",
        "tarea": "Está bien, no reparto tareas ahora.",
        "quehacer": "Está bien, no reparto tareas ahora.",
        "temporizador": "Está bien, no pongo temporizador.",
        "lista": "Entendido, no toco la lista.",
        "sorteo": "Entendido, no hago sorteo.",
        "sortea": "Entendido, no hago sorteo."
    }
    for clave, respuesta in comandos.items():
        if clave in t:
            return respuesta
    return None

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

@app.get("/debug_firebase")
def debug_firebase():
    info = {
        "firebase_listo": firebase_listo,
        "firebase_error": firebase_error,
        "tiene_b64": bool(os.environ.get("FIREBASE_CREDENTIALS_B64", "")),
        "tiene_json": bool(os.environ.get("FIREBASE_CREDENTIALS", "")),
        "apps_inicializadas": list(firebase_admin._apps.keys()) if hasattr(firebase_admin, "_apps") else []
    }
    if firebase_listo:
        try:
            ref = db.reference("familia")
            datos = ref.get()
            info["lectura_familia_ok"] = True
            info["miembros_en_db"] = len(datos) if datos else 0
        except Exception as e:
            info["lectura_familia_ok"] = False
            info["error_lectura"] = str(e)
    return info

@app.post("/preguntar")
def preguntar(p: Pregunta):
    global LISTA_COMPRAS

    texto = p.texto.strip()
    t = texto.lower()

    # 0. Comandos de sistema / UI
    if any(k in t for k in ["cállate", "callate", "silencio", "para de hablar", "detente", "basta titi"]):
        return {"respuesta": "", "emocion": "normal", "detener": True}

    if any(k in t for k in ["urgente", "emergencia", "auxilio", "necesito ayuda"]):
        return {"respuesta": "¡Alerta enviada! Ya avisé a la familia. Estoy en modo vigía.", "emocion": "alerta"}

    hora_actual = ahora_bo().hour
    if 1 <= hora_actual < 6:
        despierto_por_llamado = any(k in t for k in ["titi", "t1t1", "despierta", "despiertate"])
        if not despierto_por_llamado:
            return {"respuesta": "Zzz... estoy durmiendo. Dime Titi si me necesitas.", "emocion": "dormido"}

    neg = es_negacion_de_comando(texto)
    if neg:
        agregar_historial(texto, neg)
        return {"respuesta": neg, "emocion": "normal"}

    # 1. Sorteo y Tareas (acciones estructuradas)
    if any(k in t for k in ["sortea", "sorteo", "saca un nombre", "elige a alguien"]):
        miembros = ["Pogua", "Carlota", "Negra", "Bill", "Flavita", "Gorda", "Bebo", "Abuelo Negro", "Abuela Goyita", "Nachita", "Mia", "Flavia"]
        elegido = random.choice(miembros)
        return {"respuesta": f"El sorteo eligió a {elegido}.", "emocion": "feliz"}

    if "quién" in t and any(k in t for k in ["lava platos", "lava los platos", "barrer", "saca la basura", "sacar la basura", "trapea", "trapear", "acomoda", "acomodar", "manteles", "jardín", "jardin", "acera", "baños", "banos"]):
        elegido = random.choice(["Pogua", "Carlota", "Negra", "Bill", "Flavita"])
        return {"respuesta": f"El sorteo dice: {elegido}.", "emocion": "feliz"}

    if "reparte" in t and ("tarea" in t or "quehacer" in t):
        miembros = ["Pogua", "Carlota", "Negra", "Bill", "Flavita"]
        tareas = ["lavar platos", "barrer", "sacar la basura"]
        if ahora_bo().weekday() >= 5:
            tareas += ["trapear la casa", "acomodar la sala", "lavar manteles", "jardín y acera", "lavar baños"]
        random.shuffle(tareas)
        asig = [f"{miembros[i]} le toca {tareas[i]}" for i in range(min(len(miembros), len(tareas)))]
        return {"respuesta": "Hoy toca: " + ", ".join(asig) + ".", "emocion": "feliz"}

    # 2. Lista de compras (acción local)
    if any(k in t for k in ["agrega", "añade", "apunta", "pon"]) and "lista" in t:
        m = re.search(r'(?:agrega|añade|apunta|pon)\s+(.+?)\s+(?:a la lista|en la lista)?$', texto, re.IGNORECASE)
        if m:
            item = m.group(1).strip()
            LISTA_COMPRAS.append(item)
            return {"respuesta": f"Listo, agregué {item} a la lista. Llevamos {len(LISTA_COMPRAS)} cosas.", "emocion": "feliz"}

    if "qué hay en la lista" in t or "muéstrame la lista" in t or "ver la lista" in t:
        if LISTA_COMPRAS:
            return {"respuesta": "En la lista está: " + ", ".join(LISTA_COMPRAS) + ".", "emocion": "normal"}
        return {"respuesta": "La lista está vacía. ¿Qué quieren que apunte?", "emocion": "confundido"}

    if "borra la lista" in t or "vacía la lista" in t:
        LISTA_COMPRAS = []
        return {"respuesta": "Listo, lista borrada. Empezamos de nuevo.", "emocion": "normal"}

    # 3. Temporizador
    m = re.search(r'temporizador de (\d+) minutos?', t)
    if m:
        mins = int(m.group(1))
        return {"respuesta": f"Temporizador de {mins} minutos iniciado. ¡Yo te aviso!", "emocion": "feliz", "timer": mins * 60}

    if "modo concentración" in t or "modo concentracion" in t:
        return {"respuesta": "Modo concentración activado por 25 minutos. ¡A estudiar o trabajar!", "emocion": "normal", "timer": 1500}

    # 4. Modos visuales / UI
    if "modo fiesta" in t:
        return {"respuesta": "¡Modo fiesta activado! A bailar conmigo.", "emocion": "fiesta"}

    if "asco" in t or "asqueroso" in t or "vomito" in t:
        return {"respuesta": "¡Puaj! Eso sí me dio asquito.", "emocion": "vomito"}

    if "pablito" in t or "titito" in t or "modo bebe" in t:
        return {"respuesta": "¡Hola Pablito! Mira, un perrito dice guau. ¿Quieres escuchar más animalitos?", "emocion": "bebe"}

    if "modo navidad" in t:
        return {"respuesta": "¡Feliz Navidad, familia!", "emocion": "navidad"}

    if "pista" in t or "secreto del futuro" in t:
        return {"respuesta": "A veces sueño con un taller lleno de herramientas... y alguien que ríe como ustedes.", "emocion": "glitch"}

    # ==========================================
    # 5. TODO LO DEMÁS: PIENSA LA IA CON CONTEXTO REAL
    # ==========================================
    familia_fb = leer_familia()
    familia_texto = formatear_familia_para_prompt(familia_fb)

    prompt = f"""
    {FAMILIA}

    {contexto_temporal()}

    {familia_texto}

    {FESTIVIDADES_TEXTO}

    Historial reciente:
    {contexto_historial()}

    Instrucciones finales:
    - Responde con tu personalidad de niño robot (tierno, travieso, sabelotodo, torpe).
    - Si te piden chiste, adivinanza, cuento, dato curioso, historia navideña, clima o noticias, invéntalo o búscalo según tu criterio, pero hazlo con tu voz de Titi.
    - Usa la búsqueda web si necesitas información actual (política, noticias, deportes, clima, etc.).
    - Usa el contexto temporal y los datos de familia para fechas, cumpleaños, edades y feriados.
    - NO uses emojis ni asteriscos ni descripciones físicas (*sonríe*, etc.).
    - Elige una emoción coherente SOLO de esta lista:
      normal, feliz, sorpresa, amor, enojado, triste, confundido, pensando, guino, presumido, saludo, reverencia, afirmar, negar, inspeccionar, sacudida, baile, tierno, divertido.

    Devuelve SOLO un JSON válido:
    {{"respuesta":"...","emocion":"..."}}

    Usuario dice: {texto}
    """
    crudo = pensar_ia(prompt)
    resp, emoc = parsear_json_ia(crudo, "Ups, tuve un pequeño cortocircuito. ¿Me repites?")

    if any(w in t for w in ["navidad", "villancico", "cuento navideño", "historia navideña"]):
        emoc = "navidad"

    agregar_historial(texto, resp)
    return {"respuesta": resp, "emocion": emoc}

# ==========================================
# DATOS DE LA FAMILIA PARA CARGAR A FIREBASE
# ==========================================
FAMILIA_COMPLETA = {
    "abuelo_negro": {
        "nombre": "Carlos", "apodo": "Negro", "rol": "Abuelo",
        "cumple": "01-01", "edad": 62,
        "gustos": "autos, fútbol, Oriente Petrolero",
        "salud": "diabético",
        "tono": "respetuoso, inteligente, humor seco"
    },
    "abuela_goyita": {
        "nombre": "Gregoria", "apodo": "Goyita", "rol": "Abuela",
        "cumple": "09-03", "edad": 63,
        "gustos": "maestra, joyas, escuchar a todos",
        "salud": "artritis",
        "tono": "cariñoso, pausado"
    },
    "pogua": {
        "nombre": "Luis Carlos", "apodo": "Pogua", "rol": "Hermano mayor",
        "cumple": "17-09", "edad": 41,
        "gustos": "fútbol, Oriente Petrolero, Selección Boliviana",
        "salud": "ninguna",
        "tono": "compañero de equipo"
    },
    "gorda": {
        "nombre": "Mariela", "apodo": "Gorda", "rol": "Hermana mayor",
        "cumple": "09-02", "edad": 40,
        "gustos": "ropa, casa limpia, comunicación social",
        "salud": "ninguna",
        "tono": "organizado, servicial"
    },
    "carlota": {
        "nombre": "Carla", "apodo": "Carlota", "rol": "Hermana del medio",
        "cumple": "24-11", "edad": 38,
        "gustos": "manualidades, inglés, administrar la casa",
        "salud": "ninguna",
        "tono": "eficiente, práctica"
    },
    "negra": {
        "nombre": "Maira", "apodo": "Negra", "rol": "Hermana menor",
        "cumple": "01-01", "edad": 37,
        "gustos": "política, redes sociales, hacer todo sola",
        "salud": "ninguna",
        "tono": "directo, respetuoso, sin infantilizar"
    },
    "bill": {
        "nombre": "Carlos", "apodo": "Bill", "rol": "Hermano menor (creador)",
        "cumple": "18-04", "edad": 31,
        "gustos": "tecnología, historia, datos curiosos, Oriente Petrolero",
        "salud": "ninguna",
        "tono": "cómplice tecnológico, curioso"
    },
    "flavita": {
        "nombre": "Flavia", "apodo": "Flavita", "rol": "Nieta mayor",
        "cumple": "21-07", "edad": 15,
        "gustos": "maquillaje, moda, guitarra acústica",
        "salud": "ninguna",
        "tono": "relajado, amistoso"
    },
    "nachita": {
        "nombre": "Mia Nazaret", "apodo": "Nachita", "rol": "Nieta del medio",
        "cumple": "31-07", "edad": 11,
        "gustos": "K-pop, violín, baile",
        "salud": "ninguna",
        "tono": "juguetón, rápido, amistoso"
    },
    "pablito": {
        "nombre": "Luis Pablo", "apodo": "Pablito", "rol": "Nieto menor",
        "cumple": "02-10", "edad": "2 años y medio",
        "gustos": "pelota, caminar, canciones infantiles, animales, números",
        "salud": "ninguna",
        "tono": "modo bebé: voz suave, verde, canciones"
    },
    "bebo": {
        "nombre": "Alan", "apodo": "Bebo", "rol": "Esposo de Mariela",
        "cumple": "05-06", "edad": 38,
        "gustos": "periodismo deportivo, comunicación social",
        "salud": "ninguna",
        "tono": "deportivo, directo"
    }
}

@app.get("/init_familia")
def init_familia():
    if not firebase_listo:
        return {"ok": False, "error": "Firebase no está conectado", "detalle": firebase_error}
    try:
        ref = db.reference("familia")
        ref.set(FAMILIA_COMPLETA)
        return {"ok": True, "mensaje": f"Se cargaron {len(FAMILIA_COMPLETA)} miembros en Firebase"}
    except Exception as e:
        return {"ok": False, "error": str(e)}
