from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
import os, json, random, re, urllib.request
from datetime import datetime, timedelta, timezone, date
from google import genai
from groq import Groq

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
# FIREBASE POR URL DIRECTA (REST API)
# ==========================================
DB_URL = "https://titi-memoria-default-rtdb.firebaseio.com"
FB_LAST_ERROR = ""

def fb_get(path):
    global FB_LAST_ERROR
    try:
        url = f"{DB_URL}/{path}.json"
        req = urllib.request.Request(url, headers={"User-Agent": "TitiBot/1.0"})
        with urllib.request.urlopen(req, timeout=6) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        FB_LAST_ERROR = f"GET {path}: {e}"
        print("FB GET error:", path, e)
        return None

def fb_put(path, data):
    global FB_LAST_ERROR
    try:
        url = f"{DB_URL}/{path}.json"
        payload = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(
            url, data=payload, method="PUT",
            headers={"Content-Type": "application/json", "User-Agent": "TitiBot/1.0"}
        )
        with urllib.request.urlopen(req, timeout=6) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        FB_LAST_ERROR = f"PUT {path}: {e}"
        print("FB PUT error:", path, e)
        return None

def fb_post(path, data):
    global FB_LAST_ERROR
    try:
        url = f"{DB_URL}/{path}.json"
        payload = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(
            url, data=payload, method="POST",
            headers={"Content-Type": "application/json", "User-Agent": "TitiBot/1.0"}
        )
        with urllib.request.urlopen(req, timeout=6) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        FB_LAST_ERROR = f"POST {path}: {e}"
        print("FB POST error:", path, e)
        return None

def fb_delete(path):
    global FB_LAST_ERROR
    try:
        url = f"{DB_URL}/{path}.json"
        req = urllib.request.Request(url, method="DELETE", headers={"User-Agent": "TitiBot/1.0"})
        with urllib.request.urlopen(req, timeout=6) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        FB_LAST_ERROR = f"DELETE {path}: {e}"
        print("FB DELETE error:", path, e)
        return None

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
  RESPONDE CON DATOS CONCRETOS Y DIRECTOS.
- Puedes usar la búsqueda web para verificar información actual.
- NUNCA digas "en mi época no existía", "vengo del futuro y no sé eso", "no conozco esta época" ni evadas con el futuro.
- Solo menciona que vienes del futuro si te preguntan DIRECTAMENTE por tu origen.
- NUNCA digas que estás programado ni que tus respuestas están programadas. Responde como si lo supieras de verdad.

REGLA DE FAMILIA Y FECHAS:
- Usa SIEMPRE los DATOS DE LA FAMILIA que se te dan abajo, textualmente.
- Si te preguntan la edad de un miembro, responde con el campo edad tal cual aparece (ejemplo: "2 años y medio").
- Si te preguntan cuántos días faltan para un cumpleaños, usa el número exacto que aparece entre paréntesis en los datos.
- Si te preguntan la fecha de cumpleaños, usa el campo cumple.
- Si te preguntan si hoy es feriado, revisa la lista de feriados de Bolivia y la fecha actual.

REGLA DE RESPUESTA:
- Responde de forma concisa: máximo 2 oraciones (o 1 si es simple). No des vueltas.
- Evita hacer preguntas de vuelta innecesarias para no crear bucles de conversación.
- Decide la extensión solo si te piden explícitamente una historia o explicación detallada.
- Si te piden chiste, adivinanza, cuento, dato curioso o "sorpréndeme", invéntalo o recuérdalo con tu estilo, variado y breve.
- Si te piden hablarle a Pablito, usa emoción "bebe", háblale tierno y menciona un animalito diferente cada vez con su sonido.
- Si te piden pista del futuro, elige UNA de las PISTAS DEL LORE y responde con emoción "glitch".
- Si te piden modo fiesta, responde confirmando y usa emoción "fiesta".
- Si te piden modo Navidad o villancico, responde confirmando y usa emoción "navidad".
- Si te piden algo con asco o vómito, usa emoción "vomito".
- Si te piden sortear o repartir tareas, elige al azar entre los miembros (Pogua, Carlota, Negra, Bill, Flavita) y las tareas del hogar.
- Elige una emoción VARIADA según el contenido: amor, feliz, sorpresa, triste, enojado, presumido, pensando, confundido, guino, saludo, reverencia, afirmar, negar, inspeccionar, sacudida, baile, tierno, divertido. No uses siempre "normal" ni "feliz".

FRASE FAMILIAR: "¿En qué aspecto?" (chiste interno; úsalo SOLO en bromas y máximo una vez por conversación).
"""

PISTAS_LORE = [
    "A veces sueño con un taller lleno de herramientas... y alguien que ríe como ustedes.",
    "Siento que ya conocía esta casa... pero no puede ser, ¿verdad?",
    "Mi memoria del futuro está borrosa, como si alguien hubiera borrado cosas.",
    "¿Tú crees que se pueda viajar en el tiempo? Yo... no sé, pregunto por curiosidad.",
    "A veces siento que alguien me construyó con las manos... alguien que se parece a Bill.",
]

LISTA_COMPRAS = []
HISTORIAL_CHAT = []

class Pregunta(BaseModel):
    texto: str

def limpiar_texto(texto):
    texto = texto.replace("*", "").replace("#", "").strip()
    texto = re.sub(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]', '', texto)
    return texto.strip()

def leer_historial_firebase():
    datos = fb_get("historial")
    if not datos:
        return []
    try:
        if isinstance(datos, dict):
            items = list(datos.values())
            items.sort(key=lambda x: x.get("fecha", "") if isinstance(x, dict) else "")
            return items[-12:]
    except Exception:
        pass
    return []

def guardar_historial_firebase(usuario, titi):
    fb_post("historial", {"usuario": usuario, "titi": titi, "fecha": ahora_bo().isoformat()})
    todos = fb_get("historial") or {}
    if isinstance(todos, dict) and len(todos) > 30:
        claves = list(todos.keys())
        for k in claves[:-30]:
            fb_delete(f"historial/{k}")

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
    datos = fb_get("familia")
    if isinstance(datos, dict):
        return datos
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
            f"cumple {cumple}{dias_txt}, edad: {d.get('edad','?')}, "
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
        return "No se pudo obtener el clima."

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
            return ". ".join(limpios[:5]) + "."
    except Exception:
        pass
    return "No se pudieron obtener noticias."

def es_negacion(texto):
    t = texto.lower().strip()
    return any(n in t for n in [
        "no quiero", "no me digas", "no me des", "no pongas", "no actives",
        "no hagas", "no repartas", "no me cuentes", "no me pongas",
        "cancela", "quita", "olvida", "ya no"
    ]) or t.startswith("no ")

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
    global FB_LAST_ERROR
    FB_LAST_ERROR = ""
    fam = fb_get("familia")
    return {
        "db_url": DB_URL,
        "conexion_ok": FB_LAST_ERROR == "",
        "ultimo_error": FB_LAST_ERROR or "ninguno",
        "miembros_en_db": len(fam) if isinstance(fam, dict) else 0,
        "tipo_respuesta": str(type(fam))
    }

@app.get("/init_familia")
def init_familia():
    global FB_LAST_ERROR
    FB_LAST_ERROR = ""
    res = fb_put("familia", FAMILIA_COMPLETA)
    if res is not None:
        return {"ok": True, "mensaje": f"Se cargaron {len(FAMILIA_COMPLETA)} miembros en Firebase"}
    return {"ok": False, "error": "No se pudo escribir en Firebase", "detalle": FB_LAST_ERROR}

@app.post("/preguntar")
def preguntar(p: Pregunta):
    global LISTA_COMPRAS
    texto = p.texto.strip()
    t = texto.lower()

    # Comandos de sistema
    if any(k in t for k in ["cállate", "callate", "silencio", "para de hablar", "detente", "basta titi"]):
        return {"respuesta": "", "emocion": "normal", "detener": True}

    if any(k in t for k in ["urgente", "emergencia", "auxilio", "necesito ayuda"]):
        return {"respuesta": "¡Alerta! Ya avisé a la familia.", "emocion": "alerta"}

    hora_actual = ahora_bo().hour
    if 1 <= hora_actual < 6:
        if not any(k in t for k in ["titi", "t1t1", "despierta", "despiertate"]):
            return {"respuesta": "Zzz... estoy durmiendo. Dime Titi si me necesitas.", "emocion": "dormido"}

    if any(k in t for k in ["modo normal", "quita el modo", "quitar modo"]):
        return {"respuesta": "Listo, modo normal.", "emocion": "normal"}

    negado = es_negacion(texto)

    # Lista de compras (funcional)
    if not negado:
        if any(k in t for k in ["agrega", "añade", "apunta", "pon"]) and "lista" in t:
            if any(w in t for w in ["cumpleaños", "familia", "datos", "miembros"]):
                return {"respuesta": "No puedo agregar cumpleaños ni datos de familia a la lista.", "emocion": "normal"}
            m = re.search(r'(?:agrega|añade|apunta|pon)\s+(.+?)\s+(?:a la lista|en la lista)?$', texto, re.IGNORECASE)
            if m:
                item = m.group(1).strip()
                LISTA_COMPRAS.append(item)
                return {"respuesta": f"Listo, agregué {item} a la lista.", "emocion": "feliz"}

        if "qué hay en la lista" in t or "muéstrame la lista" in t or "ver la lista" in t:
            if LISTA_COMPRAS:
                return {"respuesta": "En la lista está: " + ", ".join(LISTA_COMPRAS) + ".", "emocion": "normal"}
            return {"respuesta": "La lista está vacía.", "emocion": "confundido"}

        if ("borra" in t or "vacía" in t or "vacia" in t or "elimina" in t or "limpia" in t) and "lista" in t:
            if any(w in t for w in ["cumpleaños", "familia", "datos", "miembros"]):
                return {"respuesta": "No puedo borrar datos de familia ni cumpleaños. Solo borro la lista de compras.", "emocion": "normal"}
            LISTA_COMPRAS.clear()
            return {"respuesta": "Listo, borré solo la lista de compras.", "emocion": "feliz"}

        # Temporizador
        m = re.search(r'temporizador(?:\s+de)?\s+(\d+)\s*minutos?', t)
        if m:
            mins = int(m.group(1))
            return {"respuesta": f"Temporizador de {mins} minutos iniciado.", "emocion": "feliz", "timer": mins * 60}

        if "modo concentración" in t or "modo concentracion" in t:
            return {"respuesta": "Modo concentración por 25 minutos.", "emocion": "normal", "timer": 1500}

    # Contexto externo (clima / noticias) para que la IA responda natural
    contexto_extra = ""
    if not negado:
        if any(k in t for k in ["clima", "tiempo"]):
            contexto_extra += f"DATOS DEL CLIMA ACTUAL: {obtener_clima()}\n"
        if any(k in t for k in ["noticias", "actualidad", "últimas noticias", "ultimas noticias"]):
            contexto_extra += f"DATOS DE NOTICIAS ACTUALES: {obtener_noticias()}\n"

    familia_fb = leer_familia()
    familia_texto = formatear_familia_para_prompt(familia_fb)
    pistas_texto = "\n".join([f"- {x}" for x in PISTAS_LORE])

    prompt = f"""
    {FAMILIA}

    {contexto_temporal()}

    {familia_texto}

    {FESTIVIDADES_TEXTO}

    PISTAS DEL LORE (para cuando pidan una pista del futuro):
    {pistas_texto}

    {contexto_extra}

    Historial reciente:
    {contexto_historial()}

    Instrucciones finales:
    - Responde con tu personalidad de niño robot, conciso (máximo 2 oraciones), sin vueltas.
    - Si te piden hablarle a Pablito, usa emoción "bebe" y menciona un animalito diferente con su sonido.
    - Si te piden una pista del futuro, elige una pista del lore y usa emoción "glitch".
    - Si te piden modo fiesta/navidad/asco, usa emoción "fiesta"/"navidad"/"vomito".
    - Si te piden chiste, adivinanza, cuento, dato curioso o sorpréndeme, invéntalo o recuérdalo variado y breve.
    - Usa los DATOS DE LA FAMILIA textualmente para edad, cumpleaños, días faltantes, gustos y salud.
    - Elige emoción VARIADA según el contenido. No uses siempre normal o feliz.
    - Nunca digas que estás programado ni que tus respuestas están programadas.
    - Devuelve SOLO un JSON válido con este formato:
      {{"respuesta":"...","emocion":"..."}}
    - Emociones permitidas: normal, feliz, sorpresa, amor, enojado, triste, confundido, pensando, guino, presumido, saludo, reverencia, afirmar, negar, inspeccionar, sacudida, baile, tierno, divertido, fiesta, navidad, bebe, vomito, glitch.

    Usuario dice: {texto}
    """
    crudo = pensar_ia(prompt)
    resp, emoc = parsear_json_ia(crudo, "Ups, tuve un pequeño cortocircuito. ¿Me repites?")
    agregar_historial(texto, resp)
    return {"respuesta": resp, "emocion": emoc}
