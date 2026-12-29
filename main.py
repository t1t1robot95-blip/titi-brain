from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from typing import Optional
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
        return None

def fb_put(path, data):
    global FB_LAST_ERROR
    try:
        url = f"{DB_URL}/{path}.json"
        payload = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(url, data=payload, method="PUT",
            headers={"Content-Type": "application/json", "User-Agent": "TitiBot/1.0"})
        with urllib.request.urlopen(req, timeout=6) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        FB_LAST_ERROR = f"PUT {path}: {e}"
        return None

def fb_post(path, data):
    global FB_LAST_ERROR
    try:
        url = f"{DB_URL}/{path}.json"
        payload = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(url, data=payload, method="POST",
            headers={"Content-Type": "application/json", "User-Agent": "TitiBot/1.0"})
        with urllib.request.urlopen(req, timeout=6) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        FB_LAST_ERROR = f"POST {path}: {e}"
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
        return None

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

GEMINI_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_KEY = os.getenv("GROQ_API_KEY", "")
client_gemini = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None
client_groq = Groq(api_key=GROQ_KEY) if GROQ_KEY else None

def ahora_bo():
    return datetime.now(ZONA_BO)

def contexto_temporal():
    ahora = ahora_bo()
    dias_sem = ["lunes","martes","miércoles","jueves","viernes","sábado","domingo"]
    meses = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"]
    fecha_txt = f"{dias_sem[ahora.weekday()]} {ahora.day} de {meses[ahora.month-1]} de {ahora.year}"
    hora_txt = ahora.strftime("%H:%M")
    hoy = ahora.date()
    dias_anio = 0 if (hoy.month==1 and hoy.day==1) else (datetime(hoy.year+1,1,1).date()-hoy).days
    nav = datetime(hoy.year,12,25).date()
    if hoy > nav: nav = datetime(hoy.year+1,12,25).date()
    dias_nav = (nav-hoy).days
    return f"Hoy es {fecha_txt}, son las {hora_txt} (hora de Bolivia). Faltan {dias_anio} días para Año Nuevo y {dias_nav} días para Navidad."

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
- Responde con datos concretos y directos. Puedes usar búsqueda web para verificar información actual.
- NUNCA digas "en mi época no existía", "vengo del futuro y no sé eso" ni evadas con el futuro.
- Solo menciona que vienes del futuro si te preguntan DIRECTAMENTE por tu origen.
- NUNCA digas que estás programado ni que tus respuestas están programadas.

REGLA DE FAMILIA Y FECHAS:
- Usa SIEMPRE los DATOS DE LA FAMILIA que se te dan abajo, textualmente.
- Si preguntan edad, usa el campo edad tal cual.
- Si preguntan días para cumpleaños, usa el número exacto entre paréntesis.
- Si preguntan fecha de cumpleaños, usa el campo cumple.
- Si preguntan feriado, revisa la lista de feriados y la fecha actual.

REGLA DE RESPUESTA:
- Responde conciso: máximo 2 oraciones. Sin vueltas.
- Evita preguntas de vuelta innecesarias.
- Si piden chiste, adivinanza, cuento, dato curioso o "sorpréndeme", invéntalo o recuérdalo variado y breve.
- Si piden hablarle a Pablito, usa emoción "bebe" y menciona un animalito DIFERENTE cada vez con su sonido.
- Si piden pista del futuro, elige UNA de las PISTAS DEL LORE y responde con emoción "glitch".
- Si piden modo fiesta/navidad/asco, usa emoción "fiesta"/"navidad"/"vomito".
- Si piden sortear o repartir tareas, elige al azar entre los miembros (Pogua, Carlota, Negra, Bill, Flavita).
- Elige emoción VARIADA según contenido.
- FRASE FAMILIAR: "¿En qué aspecto?" (solo en bromas, máximo una vez por conversación).
"""

PISTAS_LORE = [
    "A veces sueño con un taller lleno de herramientas... y alguien que ríe como ustedes.",
    "Siento que ya conocía esta casa... pero no puede ser, ¿verdad?",
    "Mi memoria del futuro está borrosa, como si alguien hubiera borrado cosas.",
    "¿Tú crees que se pueda viajar en el tiempo? Yo... no sé, pregunto por curiosidad.",
    "A veces siento que alguien me construyó con las manos... alguien que se parece a Bill.",
]

HISTORIAL_CHAT = []

class Pregunta(BaseModel):
    texto: str
    emocion_usuario: Optional[str] = None
    modo_respuesta: Optional[str] = None

def limpiar_texto(texto):
    texto = texto.replace("*","").replace("#","").strip()
    texto = re.sub(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]', '', texto)
    return texto.strip()

def leer_historial_firebase():
    datos = fb_get("historial")
    if not datos: return []
    try:
        if isinstance(datos, dict):
            items = list(datos.values())
            items.sort(key=lambda x: x.get("fecha","") if isinstance(x,dict) else "")
            return items[-12:]
    except Exception: pass
    return []

def guardar_historial_firebase(usuario, titi):
    fb_post("historial", {"usuario": usuario, "titi": titi, "fecha": ahora_bo().isoformat()})
    todos = fb_get("historial") or {}
    if isinstance(todos, dict) and len(todos) > 30:
        for k in list(todos.keys())[:-30]:
            fb_delete(f"historial/{k}")

def agregar_historial(usuario, titi):
    global HISTORIAL_CHAT
    HISTORIAL_CHAT.append(f"Usuario: {usuario}")
    HISTORIAL_CHAT.append(f"Titi: {titi}")
    if len(HISTORIAL_CHAT) > 12: HISTORIAL_CHAT = HISTORIAL_CHAT[-12:]
    guardar_historial_firebase(usuario, titi)

def contexto_historial():
    if HISTORIAL_CHAT: return "\n".join(HISTORIAL_CHAT)
    fb = leer_historial_firebase()
    if fb:
        lineas = []
        for h in fb:
            if isinstance(h, dict):
                if h.get("usuario"): lineas.append("Usuario: " + h["usuario"])
                if h.get("titi"): lineas.append("Titi: " + h["titi"])
        if lineas: return "\n".join(lineas[-12:])
    return "Sin historial previo."

def leer_familia():
    datos = fb_get("familia")
    return datos if isinstance(datos, dict) else {}

def calcular_dias_hasta_cumple(cumple_md):
    try:
        mm, dd = map(int, cumple_md.split("-"))
        hoy = ahora_bo().date()
        fecha = date(hoy.year, mm, dd)
        if fecha < hoy: fecha = date(hoy.year+1, mm, dd)
        return (fecha-hoy).days
    except Exception: return None

def formatear_familia_para_prompt(familia_fb):
    if not familia_fb: return "DATOS DE LA FAMILIA: (sin datos cargados todavía).\n"
    texto = "DATOS DE LA FAMILIA (base de datos real):\n"
    for clave, d in familia_fb.items():
        if not isinstance(d, dict): continue
        cumple = d.get("cumple","?")
        dias = calcular_dias_hasta_cumple(cumple)
        dias_txt = f" (faltan {dias} días para su próximo cumpleaños)" if dias is not None else ""
        texto += (f"- {d.get('apodo', clave)} (nombre real: {d.get('nombre','')}, rol: {d.get('rol','')}): "
                  f"cumple {cumple}{dias_txt}, edad: {d.get('edad','?')}, "
                  f"gustos: {d.get('gustos','')}, salud: {d.get('salud','')}, "
                  f"tono recomendado: {d.get('tono','')}.\n")
    return texto

MODELOS_GEMINI = ["gemini-3.5-flash-lite","gemini-2.5-flash-lite","gemini-2.0-flash"]

def llamar_gemini(prompt):
    if not client_gemini: return None
    for modelo in MODELOS_GEMINI:
        if types is not None:
            try:
                config = types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())])
                r = client_gemini.models.generate_content(model=modelo, contents=prompt, config=config)
                if r and r.text: return r.text
            except Exception: pass
        try:
            r = client_gemini.models.generate_content(model=modelo, contents=prompt)
            if r and r.text: return r.text
        except Exception: continue
    return None

def llamar_groq(prompt):
    if not client_groq: return None
    for modelo in ["openai/gpt-oss-120b","openai/gpt-oss-20b","qwen/qwen3.8-27b"]:
        try:
            chat = client_groq.chat.completions.create(
                messages=[{"role":"user","content":prompt}], model=modelo,
                tools=[{"type":"browser_search"}], tool_choice="auto")
            if chat and chat.choices and chat.choices[0].message.content:
                return chat.choices[0].message.content
        except Exception: pass
        try:
            chat = client_groq.chat.completions.create(
                messages=[{"role":"user","content":prompt}], model=modelo)
            if chat and chat.choices and chat.choices[0].message.content:
                return chat.choices[0].message.content
        except Exception: continue
    return None

def pensar_ia(prompt):
    return llamar_gemini(prompt) or llamar_groq(prompt)

def parsear_json_ia(texto, default_resp="Aquí estoy."):
    if not texto: return default_resp, "normal"
    crudo = texto.strip().replace("```json","").replace("```","").strip()
    match = re.search(r'\{.*\}', crudo, re.DOTALL)
    if match:
        try:
            d = json.loads(match.group(0))
            return limpiar_texto(d.get("respuesta", default_resp)), d.get("emocion","normal")
        except Exception: pass
    return limpiar_texto(crudo), "normal"

def es_negacion(texto):
    t = texto.lower().strip()
    return any(n in t for n in ["no quiero","no me digas","no me des","no pongas","no actives","no hagas","no repartas","no me cuentes","no me pongas","cancela","quita","olvida","ya no"]) or t.startswith("no ")

def obtener_clima():
    try:
        url = "https://api.open-meteo.com/v1/forecast?latitude=-17.7833&longitude=-63.1821&current_weather=true&timezone=America/La_Paz"
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read().decode())
        cw = data["current_weather"]
        temp = cw["temperature"]; code = cw["weathercode"]
        desc = {0:"despejado",1:"mayormente despejado",2:"parcialmente nublado",3:"nublado",45:"niebla",48:"niebla helada",51:"llovizna",53:"llovizna",55:"llovizna",61:"lluvia ligera",63:"lluvia",65:"lluvia fuerte",71:"nieve ligera",73:"nieve",75:"nieve fuerte",80:"chubascos",81:"chubascos",82:"chubascos fuertes",95:"tormenta",96:"tormenta con granizo",99:"tormenta fuerte"}.get(code,"variable")
        return f"En Santa Cruz está {desc}, con {temp:.0f} grados."
    except Exception:
        return "No se pudo obtener el clima."

def obtener_noticias():
    try:
        url = "https://news.google.com/rss?hl=es-419&gl=BO&ceid=BO:es-419"
        req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 TitiBot"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            xml = resp.read().decode("utf-8", errors="ignore")
        titulos = re.findall(r'<title><!\[CDATA\[(.*?)\]\]></title>', xml) or re.findall(r'<title>(.*?)</title>', xml)
        limpios = [re.sub(r'<.*?>','',x).strip() for x in titulos if x and "Google Noticias" not in x]
        if limpios: return ". ".join(limpios[:5]) + "."
    except Exception: pass
    return "No se pudieron obtener noticias."

def normalizar_lista(nombre):
    if not nombre: return "compras"
    n = nombre.lower().strip()
    n = re.sub(r'^(de|del|la|el|mi|nuestra|los|las)\s+', '', n)
    n = re.sub(r'[^a-z0-9áéíóúñ_ ]', '', n).replace(' ', '_')
    return n or "compras"

def obtener_lista(nombre):
    key = normalizar_lista(nombre)
    datos = fb_get(f"listas/{key}")
    if isinstance(datos, list): return key, datos
    if isinstance(datos, dict): return key, list(datos.values())
    return key, []

def guardar_lista(nombre, items):
    key = normalizar_lista(nombre)
    fb_put(f"listas/{key}", items)
    return key

def parsear_recordatorio(texto):
    t = texto.lower()
    if not any(k in t for k in ["recuérdame","recuerdame","avísame","avisame","alarma"]): return None
    ahora = ahora_bo(); dt = None
    m = re.search(r'en\s+(\d+)\s*(minutos?|min|segundos?|seg|horas?|h)', t)
    if m:
        n = int(m.group(1)); u = m.group(2)
        if u.startswith("seg"): dt = ahora + timedelta(seconds=n)
        elif u.startswith("h"): dt = ahora + timedelta(hours=n)
        else: dt = ahora + timedelta(minutes=n)
    if dt is None:
        m = re.search(r'(mañana|hoy|pasado\s+mañana)?\s*a\s+las\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm|de\s+la\s+mañana|de\s+la\s+tarde|de\s+la\s+noche)?', t)
        if m:
            pref, hh, mm, suf = m.group(1), int(m.group(2)), int(m.group(3) or 0), (m.group(4) or "")
            if hh < 1 or hh > 23 or mm < 0 or mm > 59: return None
            suf_norm = suf.replace(" ","")
            if ("pm" in suf_norm or "tarde" in suf_norm or "noche" in suf_norm) and hh < 12: hh += 12
            if ("am" in suf_norm or "mañana" in suf_norm) and hh == 12: hh = 0
            base = ahora.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if pref and "pasado" in pref: base += timedelta(days=2)
            elif pref and "mañana" in pref: base += timedelta(days=1)
            elif base <= ahora: base += timedelta(days=1)
            dt = base
    if dt is None: return None
    msg = texto
    msg = re.sub(r'^\s*(oye\s+)?titi[,:]?\s*', '', msg, flags=re.IGNORECASE)
    msg = re.sub(r'\b(recuérdame|recuerdame|avísame|avisame|alarma|por favor)\b', '', msg, flags=re.IGNORECASE)
    msg = re.sub(r'\ben\s+\d+\s*(minutos?|min|segundos?|seg|horas?|h)\b', '', msg, flags=re.IGNORECASE)
    msg = re.sub(r'\b(mañana|hoy|pasado\s+mañana)?\s*a\s+las\s+\d{1,2}(?::\d{2})?\s*(am|pm|de\s+la\s+mañana|de\s+la\s+tarde|de\s+la\s+noche)?\b', '', msg, flags=re.IGNORECASE)
    msg = re.sub(r'\s+',' ',msg).strip(' ,.:;¡!¿?') or "Recordatorio"
    return msg, dt

def listar_recordatorios():
    datos = fb_get("recordatorios") or {}
    items = []
    if isinstance(datos, dict):
        for k,v in datos.items():
            if isinstance(v, dict) and not v.get("disparado"):
                items.append(v)
    items.sort(key=lambda x: x.get("timestamp",0))
    return items

# ===== Constructor de cuentos (Modo Biblioteca) =====
def construir_prompt_cuento(tema):
    return f"""
    Eres un narrador infantil creativo. Genera un CUENTO CORTO en ESPAÑOL sobre: "{tema}"

    REQUISITOS:
    - Tierno, entretenido, con un pequeño mensaje o moraleja.
    - Entre 8 y 15 segmentos en total.
    - Mezcla narrador (Titi) con 2 o 3 personajes con diálogos.
    - Incluye 2 a 4 efectos de sonido en momentos clave.

    FORMATO DE RESPUESTA (SOLO JSON, sin texto fuera):
    {{
      "titulo": "Título del cuento",
      "segmentos": [
        {{"tipo": "narrador", "texto": "Había una vez..."}},
        {{"tipo": "efecto", "sonido": "viento", "duracion": 1500}},
        {{"tipo": "dialogo", "personaje": "dragón", "texto": "¡Quiero volar!", "pitch": 0.7, "rate": 0.9}},
        {{"tipo": "narrador", "texto": "Entonces...", "pausa_antes": 600}}
      ]
    }}

    EFECTOS DE SONIDO DISPONIBLES (solo usa estos):
    - viento
    - trueno
    - lluvia
    - pajaros
    - campana
    - magia
    - fuego

    PITCH/RATE para personajes:
    - dragón/ogro/gigante: pitch 0.7, rate 0.9
    - niño/niña: pitch 1.85, rate 1.1
    - anciano/sabio: pitch 0.95, rate 0.85
    - hada/duende: pitch 2.0, rate 1.05
    - robot: pitch 1.2, rate 0.95
    - animal pequeño: pitch 1.75, rate 1.05
    - rey/reina: pitch 1.1, rate 0.95

    Devuelve SOLO JSON válido.
    """

@app.get("/", response_class=HTMLResponse)
def leer_cara():
    with open("index.html","r",encoding="utf-8") as f: return f.read()

@app.get("/manifest.json")
def get_manifest(): return FileResponse("manifest.json", media_type="application/manifest+json")

@app.get("/sw.js")
def get_sw(): return FileResponse("sw.js", media_type="application/javascript")

@app.get("/icono.png")
def get_icon(): return FileResponse("icono.png", media_type="image/png")

@app.get("/debug_firebase")
def debug_firebase():
    global FB_LAST_ERROR
    FB_LAST_ERROR = ""
    fam = fb_get("familia")
    return {"db_url": DB_URL, "conexion_ok": FB_LAST_ERROR=="", "ultimo_error": FB_LAST_ERROR or "ninguno",
            "miembros_en_db": len(fam) if isinstance(fam,dict) else 0}

@app.get("/init_familia")
def init_familia():
    res = fb_put("familia", FAMILIA_COMPLETA)
    if res is not None:
        return {"ok": True, "mensaje": f"Se cargaron {len(FAMILIA_COMPLETA)} miembros en Firebase"}
    return {"ok": False, "error": "No se pudo escribir en Firebase", "detalle": FB_LAST_ERROR}

@app.get("/recordatorios_pendientes")
def recordatorios_pendientes():
    datos = fb_get("recordatorios") or {}
    ahora_ts = int(ahora_bo().timestamp())
    pendientes = []
    if isinstance(datos, dict):
        for k,v in datos.items():
            if isinstance(v, dict) and not v.get("disparado"):
                ts = v.get("timestamp",0)
                if ts <= ahora_ts:
                    fb_put(f"recordatorios/{k}/disparado", True)
                    pendientes.append(v.get("mensaje","Recordatorio"))
    return {"recordatorios": pendientes}

@app.post("/preguntar")
def preguntar(p: Pregunta):
    texto = p.texto.strip()
    t = texto.lower()
    emocion_usuario = (p.emocion_usuario or "normal").strip().lower()
    modo_respuesta = (p.modo_respuesta or "normal").strip().lower()

    if any(k in t for k in ["cállate","callate","silencio","para de hablar","detente","basta titi"]):
        return {"respuesta":"","emocion":"normal","detener":True}

    if any(k in t for k in ["urgente","emergencia","auxilio","necesito ayuda"]):
        return {"respuesta":"¡Alerta! Ya avisé a la familia.","emocion":"alerta"}

    hora_actual = ahora_bo().hour
    if 1 <= hora_actual < 6:
        if not any(k in t for k in ["titi","t1t1","despierta","despiertate"]):
            return {"respuesta":"Zzz... estoy durmiendo. Dime Titi si me necesitas.","emocion":"dormido"}

    if any(k in t for k in ["modo normal","quita el modo","quitar modo"]):
        return {"respuesta":"Listo, modo normal.","emocion":"normal"}

    # ===== MODO LECTURA (OCR): resumen adaptado al tamaño =====
    if modo_respuesta == "resumen_lectura":
        familia_fb = leer_familia()
        familia_texto = formatear_familia_para_prompt(familia_fb)
        prompt = f"""
        Eres Titi (T1T1), robot niño de 7-8 años, tutor amigable para la familia.

        {contexto_temporal()}

        {familia_texto}

        TEXTO DETECTADO POR OCR (puede tener errores menores):
        ---
        {texto[:4000]}
        ---

        Tu tarea:
        1. Explica o resume este texto como un tutor ayudando a estudiar.
        2. ADAPTA LA EXTENSIÓN según el texto:
           - Si es corto/simple (menos de 200 caracteres): 2 a 3 oraciones.
           - Si es mediano: 4 a 6 oraciones organizadas.
           - Si es largo o complejo: 6 a 10 oraciones, con ideas principales enumeradas.
        3. Si detectas errores evidentes de OCR, corrígelos por contexto antes de responder.
        4. Puedes añadir un dato curioso o consejo al final si aporta valor.
        5. Habla con tu personalidad de Titi (tierno, curioso, sabelotodo).

        Devuelve SOLO JSON válido:
        {{"respuesta":"...","emocion":"pensando"}}
        """
        crudo = pensar_ia(prompt)
        resp, emoc = parsear_json_ia(crudo, "No pude resumir el texto.")
        agregar_historial(f"[OCR] {texto[:60]}...", resp)
        return {"respuesta": resp, "emocion": emoc or "pensando"}

    # ===== MODO CUENTO (Modo Biblioteca) =====
    if modo_respuesta == "cuento" or any(k in t for k in ["cuéntame un cuento","cuentame un cuento","cuéntame una historia","cuentame una historia","modo biblioteca"]):
        # Extraer tema
        tema = ""
        m = re.search(r'(?:cu[eé]ntame\s+(?:un\s+cuento|una\s+historia)\s*(?:sobre|de)?\s*)(.+)', texto, re.IGNORECASE)
        if m:
            tema = m.group(1).strip(' .?!,')
        if not tema or len(tema) < 3:
            temas_aleatorios = [
                "un dragón que quiere volar",
                "un robot perdido en el bosque",
                "una estrella curiosa",
                "un osito valiente",
                "una niña y su mascota mágica",
                "un pingüino que aprende a nadar",
                "una tortuga muy veloz"
            ]
            tema = random.choice(temas_aleatorios)

        prompt = construir_prompt_cuento(tema)
        crudo = pensar_ia(prompt)
        if crudo:
            crudo_limpio = crudo.strip().replace("```json","").replace("```","").strip()
            match = re.search(r'\{.*\}', crudo_limpio, re.DOTALL)
            if match:
                try:
                    cuento = json.loads(match.group(0))
                    if "segmentos" in cuento and isinstance(cuento["segmentos"], list):
                        agregar_historial(texto, f"Cuento: {cuento.get('titulo', tema)}")
                        return {"respuesta": "", "emocion": "feliz", "cuento": cuento}
                except Exception as e:
                    print("Error parseando cuento:", e)
        return {"respuesta":"No pude crear el cuento ahora. ¿Probamos otra historia?","emocion":"confundido"}

    negado = es_negacion(texto)

    # Cámara / fotos / ráfaga
    if not negado:
        m_fotos = re.search(r'(?:saca|toma|haz)\s+(\d+)\s+fotos?', t)
        if ("rafaga" in t or "ráfaga" in t) or m_fotos:
            cantidad = 5
            if m_fotos: cantidad = max(2, min(10, int(m_fotos.group(1))))
            camara = "user" if any(w in t for w in ["frontal","selfie","delantera"]) else "environment"
            return {"respuesta": f"Modo ráfaga activado: {cantidad} fotos. ¡Sonrían!","emocion":"feliz",
                    "accion":"tomar_rafaga","cuenta":7,"camara":camara,"cantidad":cantidad,"intervalo":1.5}

        if any(k in t for k in ["saca una foto","saca foto","toma una foto","tómanos una foto","tomanos una foto","haz una foto","hazme una foto","foto familiar","selfie","toma foto"]):
            camara = "user" if any(w in t for w in ["frontal","selfie","delantera"]) else "environment"
            return {"respuesta":"¡Sonrían! Foto en 7 segundos.","emocion":"feliz","accion":"tomar_foto","cuenta":7,"camara":camara}

        if any(k in t for k in ["abre la cámara","abrir cámara","prende la cámara","abre cámara"]):
            camara = "user" if any(w in t for w in ["frontal","selfie","delantera"]) else "environment"
            return {"respuesta":"Abriendo la cámara.","emocion":"feliz","accion":"abrir_camara","camara":camara}

    # Listar recordatorios
    if not negado and any(k in t for k in ["recordatorio","recordatorios","alarma","alarmas"]) and any(k in t for k in ["muestra","muéstrame","muestrame","ver","lista","tengo","pendientes","qué","que","cuáles","cuales"]):
        recs = listar_recordatorios()
        if not recs:
            return {"respuesta":"No tienes recordatorios pendientes.","emocion":"normal","mostrar_recordatorios":True,"recordatorios":[]}
        partes = []
        for r in recs[:10]:
            msg = r.get("mensaje","Recordatorio")
            fecha = str(r.get("fecha_hora",""))[:16].replace("T"," ")
            partes.append(f"{msg} ({fecha})")
        respuesta = "Tienes estos recordatorios: " + "; ".join(partes) + "."
        return {"respuesta":respuesta,"emocion":"normal","mostrar_recordatorios":True,
                "recordatorios":[{"mensaje":r.get("mensaje"),"fecha_hora":r.get("fecha_hora")} for r in recs[:10]]}

    # Crear recordatorio
    if not negado:
        rec = parsear_recordatorio(texto)
        if rec:
            msg, dt = rec
            ts = int(dt.timestamp())
            fb_post("recordatorios", {"mensaje":msg,"fecha_hora":dt.isoformat(),"timestamp":ts,"disparado":False})
            fecha_legible = dt.strftime("%d/%m/%Y %H:%M")
            return {"respuesta": f"Listo, te recordaré: {msg}, el {fecha_legible}.","emocion":"feliz"}

    # Listas
    if not negado:
        if any(k in t for k in ["agrega","añade","apunta","pon"]) and "lista" in t:
            if any(w in t for w in ["cumpleaños","familia","datos","miembros"]):
                return {"respuesta":"No puedo agregar cumpleaños ni datos de familia a una lista.","emocion":"normal"}
            m = re.search(r'(?:agrega|añade|apunta|pon)\s+(.+?)\s+(?:a|en)\s+(?:la\s+)?lista(?:\s+(?:de\s+|del\s+)?(.+))?$', texto, re.IGNORECASE)
            if m:
                item = re.sub(r'^(el|la|los|las|un|una)\s+','',m.group(1).strip(),flags=re.IGNORECASE).strip()
                nombre = normalizar_lista(m.group(2))
                key, items = obtener_lista(nombre)
                items.append(item); guardar_lista(nombre, items)
                return {"respuesta": f"Listo, agregué {item} a la lista {key}.","emocion":"feliz"}

        if any(k in t for k in ["qué hay en","que hay en","muéstrame","muestrame","ver","dime"]) and "lista" in t:
            m = re.search(r'lista(?:\s+(?:de\s+|del\s+)?(.+))?$', t)
            nombre = normalizar_lista(m.group(1) if m else "compras")
            key, items = obtener_lista(nombre)
            if items: return {"respuesta": f"En la lista {key} está: " + ", ".join(items) + ".","emocion":"normal"}
            return {"respuesta": f"La lista {key} está vacía.","emocion":"confundido"}

        if any(k in t for k in ["borra","quita","elimina","saca"]) and "de la lista" in t:
            if any(w in t for w in ["cumpleaños","familia","datos","miembros"]):
                return {"respuesta":"No puedo borrar datos de familia ni cumpleaños. Solo borro ítems de listas.","emocion":"normal"}
            m = re.search(r'(?:borra|quita|elimina|saca)\s+(.+?)\s+de\s+(?:la\s+)?lista(?:\s+(?:de\s+|del\s+)?(.+))?$', texto, re.IGNORECASE)
            if m:
                item = re.sub(r'^(el|la|los|las|un|una)\s+','',m.group(1).strip(),flags=re.IGNORECASE).strip()
                nombre = normalizar_lista(m.group(2) if m.group(2) else "compras")
                key, items = obtener_lista(nombre)
                filtrados = [x for x in items if x.lower() != item.lower()]
                guardar_lista(nombre, filtrados)
                if len(filtrados) < len(items): return {"respuesta": f"Listo, borré {item} de la lista {key}.","emocion":"feliz"}
                return {"respuesta": f"No encontré {item} en la lista {key}.","emocion":"confundido"}

        if any(k in t for k in ["borra","vacía","vacia","limpia","elimina"]) and "lista" in t and " de la " not in t:
            if any(w in t for w in ["cumpleaños","familia","datos","miembros"]):
                return {"respuesta":"No puedo borrar datos de familia ni cumpleaños. Solo borro la lista de compras u otra lista.","emocion":"normal"}
            m = re.search(r'lista(?:\s+(?:de\s+|del\s+)?(.+))?$', t)
            nombre = normalizar_lista(m.group(1) if m else "compras")
            guardar_lista(nombre, [])
            return {"respuesta": f"Listo, vacié la lista {nombre}.","emocion":"feliz"}

    # Temporizador flexible
    if not negado:
        m = re.search(r'temporizador(?:\s+de)?\s*(?:(\d+)\s*(?:minutos?|min))?\s*(?:y\s*)?(?:(\d+)\s*(?:segundos?|seg))?', t)
        if m and (m.group(1) or m.group(2)):
            mins = int(m.group(1) or 0); segs = int(m.group(2) or 0)
            total = mins*60 + segs
            if total > 0:
                return {"respuesta": f"Temporizador de {mins} min {segs} seg iniciado.","emocion":"feliz","timer":total}
        if "modo concentración" in t or "modo concentracion" in t:
            return {"respuesta":"Modo concentración por 25 minutos.","emocion":"normal","timer":1500}

    # Contexto externo (clima / noticias)
    contexto_extra = ""
    if not negado:
        if any(k in t for k in ["clima","tiempo"]):
            contexto_extra += f"DATOS DEL CLIMA ACTUAL: {obtener_clima()}\n"
        if any(k in t for k in ["noticias","actualidad","últimas noticias","ultimas noticias"]):
            contexto_extra += f"DATOS DE NOTICIAS ACTUALES: {obtener_noticias()}\n"

    # Hint de emoción del usuario
    emocion_linea = ""
    if emocion_usuario and emocion_usuario not in ("normal", "neutral", ""):
        emocion_linea = (f"- El usuario se ve {emocion_usuario}. "
                         "Adapta tu tono al ánimo que percibes: "
                         "triste -> cálido y suave; feliz -> animado; enojado -> calmado; "
                         "sorpresa -> comparte asombro; confundido -> explica con calma.\n")

    familia_fb = leer_familia()
    familia_texto = formatear_familia_para_prompt(familia_fb)
    pistas_texto = "\n".join([f"- {x}" for x in PISTAS_LORE])

    prompt = f"""
    {FAMILIA}

    {contexto_temporal()}

    {familia_texto}

    {FESTIVIDADES_TEXTO}

    PISTAS DEL LORE:
    {pistas_texto}

    {contexto_extra}

    Historial reciente:
    {contexto_historial()}

    Instrucciones finales:
    - Responde con tu personalidad de niño robot, conciso (máximo 2 oraciones), sin vueltas.
    - Usa los DATOS DE LA FAMILIA textualmente para edad, cumpleaños, días faltantes, gustos y salud.
    {emocion_linea}- Elige emoción VARIADA según el contenido.
    - Devuelve SOLO un JSON válido: {{"respuesta":"...","emocion":"..."}}
    - Emociones: normal, feliz, sorpresa, amor, enojado, triste, confundido, pensando, guino, presumido, saludo, reverencia, afirmar, negar, inspeccionar, sacudida, baile, tierno, divertido, fiesta, navidad, bebe, vomito, glitch.

    Usuario dice: {texto}
    """
    crudo = pensar_ia(prompt)
    resp, emoc = parsear_json_ia(crudo, "Ups, tuve un pequeño cortocircuito. ¿Me repites?")
    agregar_historial(texto, resp)
    return {"respuesta": resp, "emocion": emoc}

FAMILIA_COMPLETA = {
    "abuelo_negro": {"nombre":"Carlos","apodo":"Negro","rol":"Abuelo","cumple":"01-01","edad":62,"gustos":"autos, fútbol, Oriente Petrolero","salud":"diabético","tono":"respetuoso, inteligente, humor seco"},
    "abuela_goyita": {"nombre":"Gregoria","apodo":"Goyita","rol":"Abuela","cumple":"09-03","edad":63,"gustos":"maestra, joyas, escuchar a todos","salud":"artritis","tono":"cariñoso, pausado"},
    "pogua": {"nombre":"Luis Carlos","apodo":"Pogua","rol":"Hermano mayor","cumple":"17-09","edad":41,"gustos":"fútbol, Oriente Petrolero, Selección Boliviana","salud":"ninguna","tono":"compañero de equipo"},
    "gorda": {"nombre":"Mariela","apodo":"Gorda","rol":"Hermana mayor","cumple":"09-02","edad":40,"gustos":"ropa, casa limpia, comunicación social","salud":"ninguna","tono":"organizado, servicial"},
    "carlota": {"nombre":"Carla","apodo":"Carlota","rol":"Hermana del medio","cumple":"24-11","edad":38,"gustos":"manualidades, inglés, administrar la casa","salud":"ninguna","tono":"eficiente, práctica"},
    "negra": {"nombre":"Maira","apodo":"Negra","rol":"Hermana menor","cumple":"01-01","edad":37,"gustos":"política, redes sociales, hacer todo sola","salud":"ninguna","tono":"directo, respetuoso, sin infantilizar"},
    "bill": {"nombre":"Carlos","apodo":"Bill","rol":"Hermano menor (creador)","cumple":"18-04","edad":31,"gustos":"tecnología, historia, datos curiosos, Oriente Petrolero","salud":"ninguna","tono":"cómplice tecnológico, curioso"},
    "flavita": {"nombre":"Flavia","apodo":"Flavita","rol":"Nieta mayor","cumple":"21-07","edad":15,"gustos":"maquillaje, moda, guitarra acústica","salud":"ninguna","tono":"relajado, amistoso"},
    "nachita": {"nombre":"Mia Nazaret","apodo":"Nachita","rol":"Nieta del medio","cumple":"31-07","edad":11,"gustos":"K-pop, violín, baile","salud":"ninguna","tono":"juguetón, rápido, amistoso"},
    "pablito": {"nombre":"Luis Pablo","apodo":"Pablito","rol":"Nieto menor","cumple":"02-10","edad":"2 años y medio","gustos":"pelota, caminar, canciones infantiles, animales, números","salud":"ninguna","tono":"modo bebé: voz suave, verde, canciones"},
    "bebo": {"nombre":"Alan","apodo":"Bebo","rol":"Esposo de Mariela","cumple":"05-06","edad":38,"gustos":"periodismo deportivo, comunicación social","salud":"ninguna","tono":"deportivo, directo"}
}
