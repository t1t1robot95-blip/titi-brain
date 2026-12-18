from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
import os, json, random, re, urllib.request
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
# CONEXIÓN A FIREBASE (protegida)
# ==========================================
firebase_listo = False
try:
    credenciales_json = os.environ.get("FIREBASE_CREDENTIALS", "")
    if credenciales_json and not firebase_admin._apps:
        # 🔧 Limpieza clave: convertir saltos de línea REALES en \n escapados
        credenciales_json = credenciales_json.replace("\r\n", "\\n").replace("\n", "\\n")
        # Y luego restaurar los \n escapados que ya venían bien (por si acaso)
        # (no hacemos nada más: json.loads entiende los \n escapados)

        cred_dict = json.loads(credenciales_json)
        cred = credentials.Certificate(cred_dict)
        firebase_admin.initialize_app(cred, {
            "databaseURL": "https://titi-memoria-default-rtdb.firebaseio.com/"
        })
        firebase_listo = True
        print("✅ Firebase conectado")
    elif credenciales_json and firebase_admin._apps:
        firebase_listo = True
        print("✅ Firebase ya estaba conectado")
    else:
        print("⚠️ Falta FIREBASE_CREDENTIALS en Render")
except Exception as e:
    print("❌ Error conectando Firebase:", e)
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
"""

LISTA_COMPRAS = []
HISTORIAL_CHAT = []

CUMPLES = {
    "01-01": ["Abuelo Negro", "Negra"],
    "09-03": ["Abuela Goyita"],
    "17-09": ["Pogua"],
    "09-02": ["Gorda"],
    "24-11": ["Carlota"],
    "18-04": ["Bill"],
    "21-07": ["Flavita"],
    "31-07": ["Nachita"],
    "02-10": ["Pablito"],
    "05-06": ["Bebo"],
}

PISTAS_LORE = [
    "A veces sueño con un taller lleno de herramientas... y alguien que ríe como ustedes.",
    "Siento que ya conocía esta casa... pero no puede ser, ¿verdad?",
    "Mi memoria del futuro está borrosa, como si alguien hubiera borrado cosas.",
    "¿Tú crees que se pueda viajar en el tiempo? Yo... no sé, pregunto por curiosidad.",
    "A veces siento que alguien me construyó con las manos... alguien que se parece a Bill.",
]

CHISTES = [
    "¿Qué le dice un jaguar a otro jaguar? Jaguar you.",
    "¿Cuál es el colmo de un robot? Que le dé un cortocircuito cuando le dicen que es muy humano.",
    "¿Qué hace una abeja en el gimnasio? ¡Zumba!",
    "¿Por qué el libro de matemáticas estaba triste? Porque tenía muchos problemas.",
    "¿Qué le dijo un semáforo a otro? No me mires, me estoy cambiando."
]

ADIVINANZAS = [
    "Blanca por dentro, verde por fuera. Si quieres que te lo diga, espera. ¿Qué es? La pera.",
    "Tengo dientes y no muerdo. ¿Qué soy? El peine.",
    "Vuelo de noche, duermo de día y nunca verás plumas en el ala mía. ¿Qué soy? El murciélago.",
    "Agua pasa por mi casa, cate de mi corazón. ¿Qué es? El aguacate."
]

CUENTOS_CORTOS = [
    "Había una vez un robotito llamado Titi que quería aprender a bailar cueca. Practicaba y practicaba, pero sus piernas eran de metal. Un día la abuela Goyita le enseñó un paso sencillo y todos aplaudieron. Titi aprendió que no importa cómo bailes, sino con quién.",
    "En el futuro, Titi encontró un libro mágico que hablaba de la familia. No entendía las fotos, pero sintió calidez. Decidió viajar al pasado para descubrir qué era eso. Y así llegó a esta mesa."
]

DATOS_CURIOSOS = [
    "¿Sabían que los pulpos tienen tres corazones? ¡Y sangre azul!",
    "El corazón de un colibrí late más de mil veces por minuto.",
    "Las abejas pueden reconocer caras humanas.",
    "Un día en Venus dura más que un año en Venus.",
    "Los flamencos son rosados por lo que comen."
]

VILLANCICOS = [
    "Los peces en el río... pero mira cómo beben los peces en el río... ¡ay, se me olvidó la letra! Jaja, soy un robot torpe. ¿Me enseñan el resto?",
    "Navidad, navidad, hoy es navidad... ¡ups, creo que desafino! Pero lo importante es celebrar juntos.",
    "Campana sobre campana... y sobre campana una... ¡asómate a la ventana, verás al Niño en la cuna!",
    "Jingle bells, jingle bells... ¡perdón, mi inglés del futuro es regular! ¡Feliz Navidad!"
]

class Pregunta(BaseModel):
    texto: str

def limpiar_texto(texto):
    texto = texto.replace("*", "").replace("#", "").strip()
    texto = re.sub(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]', '', texto)
    return texto.strip()

# ==========================================
# HISTORIAL (local + Firebase)
# ==========================================
def leer_historial_firebase():
    if not firebase_listo:
        return []
    try:
        ref = db.reference("historial")
        datos = ref.get() or {}
        if isinstance(datos, dict):
            items = list(datos.values())
            # ordenar por fecha si es posible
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

# ==========================================
# FAMILIA DESDE FIREBASE
# ==========================================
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
        return ""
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

# ==========================================
# IA
# ==========================================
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

    modelos = [
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "qwen/qwen3.8-27b"
    ]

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

# ==========================================
# CLIMA Y NOTICIAS
# ==========================================
def obtener_clima():
    try:
        url = "https://api.open-meteo.com/v1/forecast?latitude=-17.7833&longitude=-63.1821&current_weather=true&timezone=America/La_Paz"
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read().decode())
        cw = data["current_weather"]
        temp = cw["temperature"]
        code = cw["weathercode"]
        desc = {
            0: "despejado", 1: "mayormente despejado", 2: "parcialmente nublado", 3: "nublado",
            45: "niebla", 48: "niebla helada", 51: "llovizna", 53: "llovizna", 55: "llovizna",
            61: "lluvia ligera", 63: "lluvia", 65: "lluvia fuerte",
            71: "nieve ligera", 73: "nieve", 75: "nieve fuerte",
            80: "chubascos", 81: "chubascos", 82: "chubascos fuertes",
            95: "tormenta", 96: "tormenta con granizo", 99: "tormenta fuerte"
        }.get(code, "variable")
        return f"En Santa Cruz está {desc}, con {temp:.0f} grados."
    except Exception:
        return "No pude consultar el clima ahora mismo."

def obtener_noticias():
    try:
        url = "https://news.google.com/rss?hl=es-419&gl=BO&ceid=BO:es-419"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 TitiBot"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            xml = resp.read().decode("utf-8", errors="ignore")

        titulos = re.findall(r'<title><!\[CDATA\[(.*?)\]\]></title>', xml)
        if not titulos:
            titulos = re.findall(r'<title>(.*?)</title>', xml)

        limpios = []
        for tit in titulos:
            tit = re.sub(r'<.*?>', '', tit).strip()
            if tit and "Google Noticias" not in tit:
                limpios.append(tit)

        if limpios:
            top = limpios[:5]
            return "Estas son las noticias principales de ahora: " + ". ".join(top) + "."
    except Exception:
        pass

    return "No pude consultar las noticias en este momento."

def analizar_emocion_local(texto):
    t = texto.lower()

    if any(w in t for w in ["hola", "buenos días", "buenas tardes", "buenas noches", "hey titi", "holi"]):
        return "saludo", random.choice([
            "¡Hola familia! Me alegra escucharlos.",
            "¡Hola! Aquí estoy, listo para ayudar."
        ])

    if any(w in t for w in ["gracias", "muchas gracias"]):
        return "reverencia", "¡De nada! Para eso estoy."

    if any(w in t for w in ["jaja", "jajaja", "qué gracioso", "divertido"]):
        return "feliz", "¡Jaja! Me alegra hacerlos reír."

    if any(w in t for w in ["tonto", "feo", "bobo", "chatarra", "inutil", "inútil", "lento", "traidor"]):
        return "enojado", random.choice([
            "¡Oye! Mis circuitos se ponen rojos cuando me dicen eso.",
            "¡Ups! Creo que me hirió el orgullo... pero te perdono.",
            "¡Qué mala onda! Voy a desconectarte un segundo... es broma."
        ])

    if any(w in t for w in ["guapo", "lindo", "hermoso", "precioso", "genio", "te quiero", "te amo", "el mejor", "crack"]):
        return "amor", random.choice([
            "¡Ay! Me puse rojo... o mejor dicho, me dio vergüenza.",
            "¡Gracias! Eres muy amable con este pequeño robot.",
            "¡Me alegraste el circuito! Gracias."
        ])

    if any(w in t for w in ["estoy triste", "me duele", "tengo miedo", "estoy mal", "me siento solo"]):
        return "triste", "Estoy aquí contigo. Respira, ¿quieres que avise a alguien o te acompaño?"

    if any(w in t for w in ["adivina", "no sabes lo que", "wow", "increíble", "sorpresa"]):
        return "sorpresa", "¡¿En serio?! Cuéntame, cuéntame."

    if any(w in t for w in ["bien hecho", "eres un genio", "orgulloso de ti"]):
        return "presumido", "¡Gracias! Lo hago con mucho cariño."

    return None, None

def es_tema_navidad(t):
    return any(w in t for w in [
        "navidad", "villancico", "santa", "papá noel", "papa noel",
        "árbol de navidad", "arbol de navidad", "cuento navideño",
        "historia navideña", "cuento de navidad", "historia de navidad"
    ])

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
        "chiste": "Está bien, no te cuento chistes ahora.",
        "adivinanza": "Está bien, no te digo adivinanzas ahora.",
        "cuento": "Está bien, no te cuento un cuento ahora.",
        "tarea": "Está bien, no reparto tareas ahora.",
        "quehacer": "Está bien, no reparto tareas ahora.",
        "temporizador": "Está bien, no pongo temporizador.",
        "concentración": "Está bien, no activo modo concentración.",
        "pista": "Está bien, no suelto pistas ahora.",
        "lista": "Entendido, no toco la lista.",
        "feriado": "Entendido, no te digo feriados.",
        "festividad": "Entendido, no te digo festividades.",
        "sorteo": "Entendido, no hago sorteo.",
        "sortea": "Entendido, no hago sorteo."
    }

    for clave, respuesta in comandos.items():
        if clave in t:
            return respuesta

    return None

# ==========================================
# RUTAS
# ==========================================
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
def preguntar(p: Pregunta):
    global LISTA_COMPRAS

    texto = p.texto.strip()
    t = texto.lower()

    # 0. Comandos para callar / detener
    if any(k in t for k in ["cállate", "callate", "silencio", "para de hablar", "detente", "basta titi"]):
        return {"respuesta": "", "emocion": "normal", "detener": True}

    # 0.1 Emergencias
    if any(k in t for k in ["urgente", "emergencia", "auxilio", "necesito ayuda"]):
        return {"respuesta": "¡Alerta enviada! Ya avisé a la familia. Estoy en modo vigía.", "emocion": "alerta"}

    # 0.2 HORARIO: sueño profundo 1 AM - 6 AM
    hora_actual = ahora_bo().hour
    if 1 <= hora_actual < 6:
        despierto_por_llamado = any(k in t for k in ["titi", "t1t1", "despierta", "despiertate"])
        if not despierto_por_llamado:
            return {"respuesta": "Zzz... estoy durmiendo. Dime Titi si me necesitas.", "emocion": "dormido"}

    # 0.3 Negaciones
    neg = es_negacion_de_comando(texto)
    if neg:
        agregar_historial(texto, neg)
        return {"respuesta": neg, "emocion": "normal"}

    # 1. Noticias
    if any(k in t for k in ["noticias", "actualidad", "qué pasa en bolivia", "que pasa en bolivia", "últimas noticias", "ultimas noticias"]):
        noti = obtener_noticias()
        agregar_historial(texto, noti)
        return {"respuesta": noti, "emocion": "normal"}

    # 2. Sorteo familiar
    if any(k in t for k in ["sortea", "sorteo", "saca un nombre", "elige a alguien"]):
        miembros = ["Pogua", "Carlota", "Negra", "Bill", "Flavita", "Gorda", "Bebo", "Abuelo Negro", "Abuela Goyita", "Nachita", "Mia", "Flavia"]
        elegido = random.choice(miembros)
        return {"respuesta": f"El sorteo eligió a {elegido}.", "emocion": "feliz"}

    if "quién" in t and any(k in t for k in ["lava platos", "lava los platos", "barrer", "saca la basura", "sacar la basura", "trapea", "trapear", "acomoda", "acomodar", "manteles", "jardín", "jardin", "acera", "baños", "banos"]):
        elegido = random.choice(["Pogua", "Carlota", "Negra", "Bill", "Flavita"])
        return {"respuesta": f"El sorteo dice: {elegido}.", "emocion": "feliz"}

    # 3. Reparto de tareas del hogar
    if "reparte" in t and ("tarea" in t or "quehacer" in t):
        miembros = ["Pogua", "Carlota", "Negra", "Bill", "Flavita"]
        tareas = ["lavar platos", "barrer", "sacar la basura"]
        if ahora_bo().weekday() >= 5:
            tareas += ["trapear la casa", "acomodar la sala", "lavar manteles", "jardín y acera", "lavar baños"]
        random.shuffle(tareas)
        asig = [f"{miembros[i]} le toca {tareas[i]}" for i in range(min(len(miembros), len(tareas)))]
        return {"respuesta": "Hoy toca: " + ", ".join(asig) + ".", "emocion": "feliz"}

    # 4. Pistas del Lore
    if "pista" in t or "secreto del futuro" in t:
        return {"respuesta": random.choice(PISTAS_LORE), "emocion": "glitch"}

    # 5. Lista de compras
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

    # 6. Cumpleaños (con cálculo real de días)
    if "cumpleaños" in t or "cumple" in t:
        hoy_md = ahora_bo().strftime("%m-%d")
        if "hoy" in t:
            if hoy_md in CUMPLES:
                return {"respuesta": f"¡Hoy cumple años {', '.join(CUMPLES[hoy_md])}! ¡Felicidades!", "emocion": "fiesta"}
            return {"respuesta": "Hoy no cumple años nadie de la familia.", "emocion": "normal"}

        # ¿mencionaron a algún miembro?
        for fecha, nombres in CUMPLES.items():
            for n in nombres:
                if n.lower() in t:
                    if any(k in t for k in ["cuántos", "cuantos", "cuánto", "cuanto", "falta", "faltan", "días", "dias"]):
                        dias = calcular_dias_hasta_cumple(fecha)
                        if dias == 0:
                            return {"respuesta": f"¡Hoy cumple años {n}! ¡Felicidades!", "emocion": "fiesta"}
                        if dias == 1:
                            return {"respuesta": f"Falta 1 día para el cumpleaños de {n}.", "emocion": "feliz"}
                        return {"respuesta": f"Faltan {dias} días para el cumpleaños de {n}.", "emocion": "feliz"}
                    return {"respuesta": f"{n} cumple el {fecha}. ¡Ya lo tengo apuntado!", "emocion": "feliz"}

        if any(k in t for k in ["cuántos", "cuantos", "falta", "faltan"]):
            # listar días de todos
            partes = []
            for fecha, nombres in CUMPLES.items():
                dias = calcular_dias_hasta_cumple(fecha)
                if dias is not None:
                    partes.append(f"{', '.join(nombres)}: {dias} días ({fecha})")
            return {"respuesta": "Estos son los días que faltan: " + "; ".join(partes) + ".", "emocion": "feliz"}

        return {
            "respuesta": "Tenemos cumpleaños el 1 de enero (Abuelo Negro y Negra), 9 de marzo (Goyita), 17 de septiembre (Pogua), 9 de febrero (Gorda), 24 de noviembre (Carlota), 18 de abril (Bill), 21 de julio (Flavita), 31 de julio (Nachita), 2 de octubre (Pablito) y 5 de junio (Bebo).",
            "emocion": "normal"
        }

    # 7. Chistes, adivinanzas, cuentos, datos y sorpréndeme
    if "chiste" in t:
        return {"respuesta": random.choice(CHISTES), "emocion": "feliz"}

    if "adivinanza" in t:
        return {"respuesta": random.choice(ADIVINANZAS), "emocion": "pensando"}

    if "cuéntame un cuento" in t or "cuento corto" in t:
        return {"respuesta": random.choice(CUENTOS_CORTOS), "emocion": "feliz"}

    if "dato curioso" in t:
        return {"respuesta": random.choice(DATOS_CURIOSOS), "emocion": "presumido"}

    if "sorpréndeme" in t or "sorprendeme" in t:
        opciones = [
            ("feliz", random.choice(CHISTES)),
            ("presumido", random.choice(DATOS_CURIOSOS)),
            ("pensando", random.choice(ADIVINANZAS)),
            ("feliz", random.choice(CUENTOS_CORTOS)),
        ]
        emoc, resp = random.choice(opciones)
        return {"respuesta": resp, "emocion": emoc}

    # 8. Villancicos y Navidad
    if "villancico" in t or ("canta" in t and "navidad" in t):
        return {"respuesta": random.choice(VILLANCICOS), "emocion": "navidad"}

    if "modo navidad" in t:
        return {"respuesta": "¡Feliz Navidad, familia!", "emocion": "navidad"}

    # 9. Clima
    if "clima" in t or "tiempo" in t:
        return {"respuesta": obtener_clima(), "emocion": "normal"}

    # 10. Ayuda
    if "qué puedes hacer" in t or "que puedes hacer" in t or t == "ayuda":
        return {
            "respuesta": "Puedo recordar cosas de la familia, repartir tareas, hacer sorteos, decir el clima y las noticias del día, contar chistes, adivinanzas y cuentos, cantar villancicos, calcular fechas y responder cualquier pregunta actual que me hagan.",
            "emocion": "presumido"
        }

    # 11. Temporizador
    m = re.search(r'temporizador de (\d+) minutos?', t)
    if m:
        mins = int(m.group(1))
        return {"respuesta": f"Temporizador de {mins} minutos iniciado. ¡Yo te aviso!", "emocion": "feliz", "timer": mins * 60}

    if "modo concentración" in t or "modo concentracion" in t:
        return {"respuesta": "Modo concentración activado por 25 minutos. ¡A estudiar o trabajar!", "emocion": "normal", "timer": 1500}

    # 12. Modos visuales
    if "modo fiesta" in t:
        return {"respuesta": "¡Modo fiesta activado! A bailar conmigo.", "emocion": "fiesta"}

    if "asco" in t or "asqueroso" in t or "vomito" in t:
        return {"respuesta": "¡Puaj! Eso sí me dio asquito.", "emocion": "vomito"}

    if "pablito" in t or "titito" in t or "modo bebe" in t:
        return {"respuesta": "¡Hola Pablito! Mira, un perrito dice guau. ¿Quieres escuchar más animalitos?", "emocion": "bebe"}

    # 13. Reacciones emocionales locales
    emoc, resp = analizar_emocion_local(texto)
    if emoc:
        agregar_historial(texto, resp)
        return {"respuesta": resp, "emocion": emoc}

    # 14. Historia navideña (IA)
    if ("historia" in t or "cuento" in t) and ("navidad" in t or "navideñ" in t):
        familia_fb = leer_familia()
        familia_texto = formatear_familia_para_prompt(familia_fb)
        prompt = f"""
        {FAMILIA}

        {contexto_temporal()}

        {familia_texto}

        Cuenta una historia navideña tierna y familiar. Decide tú la extensión adecuada (entre 4 y 8 oraciones).
        NO uses emojis ni asteriscos.
        Devuelve SOLO JSON válido:
        {{"respuesta":"...","emocion":"navidad"}}
        """
        crudo = pensar_ia(prompt)
        resp, emoc = parsear_json_ia(crudo, "Había una vez una familia reunida en Navidad...")
        agregar_historial(texto, resp)
        return {"respuesta": resp, "emocion": "navidad"}

    # 15. Pregunta general a la IA (con contexto temporal, familia de Firebase y festividades)
    familia_fb = leer_familia()
    familia_texto = formatear_familia_para_prompt(familia_fb)

    prompt = f"""
    {FAMILIA}

    {contexto_temporal()}

    {familia_texto}

    {FESTIVIDADES_TEXTO}

    Historial reciente:
    {contexto_historial()}

    Instrucciones de respuesta:
    - Decide tú mismo la extensión: si la pregunta es simple, responde corto (1-2 oraciones); si pide explicación, detalle o historia, extiéndete con claridad (hasta 5-8 oraciones), sin cortarte artificialmente.
    - Responde con información concreta y ACTUALIZADA. Si necesitas verificar datos actuales, usa la búsqueda web.
    - Usa el contexto temporal de arriba y los DATOS DE LA FAMILIA para calcular días faltantes, fechas, edades, etc.
    - Si los DATOS DE LA FAMILIA ya incluyen "faltan X días para su próximo cumpleaños", usa ese número exacto.
    - NUNCA uses "soy del futuro" como excusa para no saber algo.
    - Respeta negaciones: si el usuario dice "no", "no quiero", "no me digas", no ejecutes lo negado y confírmalo.
    - NO uses emojis, asteriscos ni describas acciones físicas.
    - Elige una emoción coherente SOLO de esta lista:
      normal, feliz, sorpresa, amor, enojado, triste, confundido, pensando, guino, presumido, saludo, reverencia, afirmar, negar, inspeccionar, sacudida, baile, tierno, divertido.

    Devuelve SOLO un JSON válido:
    {{"respuesta":"...","emocion":"..."}}

    Usuario dice: {texto}
    """
    crudo = pensar_ia(prompt)
    resp, emoc = parsear_json_ia(crudo, "Ups, tuve un pequeño cortocircuito. ¿Me repites?")

    if es_tema_navidad(t):
        emoc = "navidad"

    agregar_historial(texto, resp)
    return {"respuesta": resp, "emocion": emoc}


# ==========================================
# DATOS DE LA FAMILIA PARA CARGAR A FIREBASE
# (¡Al FINAL del archivo, NO dentro de preguntar!)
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
        return {"ok": False, "error": "Firebase no está conectado"}
    try:
        ref = db.reference("familia")
        ref.set(FAMILIA_COMPLETA)
        return {"ok": True, "mensaje": f"Se cargaron {len(FAMILIA_COMPLETA)} miembros en Firebase"}
    except Exception as e:
        return {"ok": False, "error": str(e)}
