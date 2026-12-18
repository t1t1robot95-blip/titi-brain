from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
import os, json, random, re, urllib.request
from datetime import datetime
from google import genai
from groq import Groq

try:
    from google.genai import types
except Exception:
    types = None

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
- Solo menciona que vienes del futuro si te preguntan directamente por tu origen o si estás soltando una pista secreta del lore.

FRASE FAMILIAR: "¿En qué aspecto?" (chiste interno de la familia; úsalo solo de broma y con moderación, nunca en temas serios).

FAMILIA (11 miembros):
1. Abuelo Negro (Carlos, 62 años, cumple 1 de enero): diabético, autos y fútbol (Oriente Petrolero), inteligente y con respuesta para todo, serio pero no aburrido.
2. Abuela Goyita (Gregoria, 63 años, cumple 9 de marzo): maestra, joyas, escucha a todos, artritis.
3. Pogua (Luis Carlos, 41, 17 sep): Ing. Comercial, fútbol, papá de Flavita.
4. Gorda (Mariela, 40, 9 feb): Comunicadora, casa limpia, mamá de Mia.
5. Carlota (Carla, 38, 24 nov): parvularia, inglés, manualidades, administra la casa (facturas, medicinas).
6. Negra (Maira, 37, 1 ene): Ing. Petrolera, secretaria, impaciente, mamá de Pablito.
7. Bill (Carlos, 31, 18 abr): Ing. Redes, creador de Titi, tecnología e historia.
8. Flavita (Flavia, 15, 21 jul): secundaria, maquillaje, moda, guitarra.
9. Nachita (Mia Nazaret, 11, 31 jul): 6to primaria, K-pop, violín, rápida.
10. Pablito/Titito (Luis Pablo, 2 años, 2 oct): bebé, pelota, caminar, canciones, animales, vocales, números.
11. Bebo (Alan, 38, 5 jun): periodista deportivo, esposo de Mariela.

SALUD: Recuerda al Abuelo Negro su diabetes y a la Abuela Goyita su artritis.
TAREAS DEL HOGAR: Pogua, Carlota, Negra, Bill y a veces Flavita.
Diarias: lavar platos, barrer, sacar basura.
Fin de semana: además trapear, acera y jardín, lavar manteles, lavar baños, acomodar sala.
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

def agregar_historial(usuario, titi):
    global HISTORIAL_CHAT
    HISTORIAL_CHAT.append(f"Usuario: {usuario}")
    HISTORIAL_CHAT.append(f"Titi: {titi}")
    if len(HISTORIAL_CHAT) > 12:
        HISTORIAL_CHAT = HISTORIAL_CHAT[-12:]

def contexto_historial():
    if not HISTORIAL_CHAT:
        return "Sin historial previo."
    return "\n".join(HISTORIAL_CHAT)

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
        "video": "Entendido, no abro video.",
        "música": "Entendido, no pongo música.",
        "musica": "Entendido, no pongo música."
    }

    for clave, respuesta in comandos.items():
        if clave in t:
            return respuesta

    return None

def extraer_consulta(texto, palabras_quitar):
    t = texto.lower()
    t = re.sub(r'^\s*(oye\s+)?titi[,:]?\s*', '', t)
    t = re.sub(r'\bpor favor\b', '', t)
    t = re.sub(r'\bgracias\b', '', t)

    for p in palabras_quitar:
        t = re.sub(p, ' ', t, flags=re.IGNORECASE)

    t = re.sub(r'\s+', ' ', t).strip(' ,.:;¡!¿?')
    return t

def detectar_comando_media(texto):
    t = texto.lower().strip()

    # 1. VIDEO: tiene "video" o "youtube"
    if any(k in t for k in ["video", "youtube"]):
        if any(k in t for k in ["pon", "reproduce", "busca", "abre", "muestra", "coloca"]):
            q = extraer_consulta(texto, [
                r'\bpon(me)?\b', r'\breproduce\b', r'\bbusca\b', r'\babre\b',
                r'\bmuestra\b', r'\bcoloca\b', r'\bel\b', r'\bun\b', r'\bvideo\b',
                r'\bde\b', r'\ben\b', r'\byoutube\b'
            ])
            if not q:
                q = "video divertido"
            return "abrir_video", q
        return None

    # 2. VILLANCICOS
    if "villancico" in t or "canta navidad" in t or ("canta" in t and "navidad" in t):
        return "abrir_audio", "villancicos navideños"

    # 3. MODO FIESTA
    if "modo fiesta" in t:
        return "abrir_audio", "música fiesta dance mix"

    # 4. AUDIO: reproduce / pon música / canción
    if any(k in t for k in ["reproduce", "reproducir", "pon música", "pon musica", "pon la canción", "pon la cancion", "ponme", "coloca"]):
        if not any(k in t for k in ["clima", "tiempo", "temporizador", "modo", "pista", "lista", "video", "youtube"]):
            q = extraer_consulta(texto, [
                r'\breproduce\b', r'\breproducir\b', r'\bpon(me)?\b', r'\bcoloca\b',
                r'\bla\b', r'\bel\b', r'\bmúsica\b', r'\bmusica\b', r'\bcancion\b',
                r'\bcanción\b', r'\bde\b'
            ])
            if not q:
                q = "música variada"
            return "abrir_audio", q

    if "pon música" in t or "pon musica" in t:
        return "abrir_audio", "música variada"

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

@app.get("/youtube")
def buscar_youtube(q: str = "música fiesta"):
    query = quote_plus(q)

    piped_instances = [
        "https://pipedapi.kavin.rocks",
        "https://pipedapi.adminforge.de",
        "https://pipedapi.reallyaweso.me",
        "https://pipedapi.darkness.services"
    ]
    for base in piped_instances:
        try:
            url = f"{base}/search?q={query}&filter=videos"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            for item in data.get("items", []):
                u = item.get("url", "")
                if "v=" in u:
                    vid = u.split("v=")[-1].split("&")[0]
                    if len(vid) == 11:
                        return {"video_id": vid}
        except Exception:
            continue

    invidious_instances = [
        "https://inv.nadeko.net",
        "https://invidious.nerdvpn.de",
        "https://yewtu.be",
        "https://invidious.f5.si"
    ]
    for base in invidious_instances:
        try:
            url = f"{base}/api/v1/search?q={query}&type=video"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            if isinstance(data, list):
                for item in data:
                    vid = item.get("videoId")
                    if vid and len(vid) == 11:
                        return {"video_id": vid}
        except Exception:
            continue

    return {"video_id": None}

@app.post("/preguntar")
def preguntar(p: Pregunta):
    global LISTA_COMPRAS

    texto = p.texto.strip()
    t = texto.lower()

    if any(k in t for k in ["cállate", "callate", "silencio", "para de hablar", "detente", "basta titi"]):
        return {"respuesta": "", "emocion": "normal", "detener": True}

    neg = es_negacion_de_comando(texto)
    if neg:
        agregar_historial(texto, neg)
        return {"respuesta": neg, "emocion": "normal"}

    if any(k in t for k in ["urgente", "emergencia", "auxilio", "necesito ayuda"]):
        return {"respuesta": "¡Alerta enviada! Ya avisé a la familia. Estoy en modo vigía.", "emocion": "alerta"}

    if any(k in t for k in ["noticias", "actualidad", "qué pasa en bolivia", "que pasa en bolivia", "últimas noticias", "ultimas noticias"]):
        noti = obtener_noticias()
        agregar_historial(texto, noti)
        return {"respuesta": noti, "emocion": "normal"}

    media = detectar_comando_media(texto)
    if media:
        accion, query = media
        if accion == "abrir_video":
            agregar_historial(texto, f"Abro video de {query}")
            return {
                "respuesta": f"Listo, buscando el video de {query} en YouTube.",
                "emocion": "feliz",
                "accion": "abrir_video",
                "query": query
            }
        if accion == "abrir_audio":
            emocion = "navidad" if "villancico" in query.lower() else "feliz"
            if "fiesta" in query.lower():
                emocion = "fiesta"
            agregar_historial(texto, f"Abro audio de {query}")
            return {
                "respuesta": f"Listo, te abro la música: {query}.",
                "emocion": emocion,
                "accion": "abrir_audio",
                "query": query
            }

    if "reparte" in t and ("tarea" in t or "quehacer" in t):
        miembros = ["Pogua", "Carlota", "Negra", "Bill", "Flavita"]
        tareas = ["lavar platos", "barrer", "sacar la basura"]
        if datetime.now().weekday() >= 5:
            tareas += ["trapear la casa", "acomodar la sala", "lavar manteles", "jardín y acera", "lavar baños"]
        random.shuffle(tareas)
        asig = [f"{miembros[i]} le toca {tareas[i]}" for i in range(min(len(miembros), len(tareas)))]
        return {"respuesta": "Hoy toca: " + ", ".join(asig) + ".", "emocion": "feliz"}

    if "pista" in t or "secreto del futuro" in t:
        return {"respuesta": random.choice(PISTAS_LORE), "emocion": "glitch"}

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

    if "modo navidad" in t:
        return {"respuesta": "¡Feliz Navidad, familia! ¿Quieres que abra villancicos? Dime: Titi, canta un villancico.", "emocion": "navidad"}

    if "chiste" in t:
        return {"respuesta": random.choice(CHISTES), "emocion": "feliz"}

    if "adivinanza" in t:
        return {"respuesta": random.choice(ADIVINANZAS), "emocion": "pensando"}

    if "cuéntame un cuento" in t or "cuento corto" in t:
        return {"respuesta": random.choice(CUENTOS_CORTOS), "emocion": "feliz"}

    if "dato curioso" in t or "sorpréndeme" in t:
        return {"respuesta": random.choice(DATOS_CURIOSOS), "emocion": "presumido"}

    if "clima" in t or "tiempo" in t:
        return {"respuesta": obtener_clima(), "emocion": "normal"}

    if "cumpleaños" in t:
        hoy = datetime.now().strftime("%m-%d")
        if "hoy" in t:
            if hoy in CUMPLES:
                return {"respuesta": f"¡Hoy cumple años {', '.join(CUMPLES[hoy])}! ¡Felicidades!", "emocion": "fiesta"}
            return {"respuesta": "Hoy no cumple años nadie de la familia.", "emocion": "normal"}
        for fecha, nombres in CUMPLES.items():
            for n in nombres:
                if n.lower() in t:
                    return {"respuesta": f"{n} cumple el {fecha}. ¡Ya lo tengo apuntado!", "emocion": "feliz"}
        return {
            "respuesta": "Tenemos cumpleaños el 1 de enero (Abuelo Negro y Negra), 9 de marzo (Goyita), 17 de septiembre (Pogua), 9 de febrero (Gorda), 24 de noviembre (Carlota), 18 de abril (Bill), 21 de julio (Flavita), 31 de julio (Nachita), 2 de octubre (Pablito) y 5 de junio (Bebo).",
            "emocion": "normal"
        }

    if "qué puedes hacer" in t or "que puedes hacer" in t or t == "ayuda":
        return {
            "respuesta": "Puedo recordar cosas de la familia, repartir tareas, decir el clima y las noticias del día, contar chistes, adivinanzas y cuentos, abrir música en NewPipe, abrir videos en YouTube y responder cualquier pregunta actual que me hagan.",
            "emocion": "presumido"
        }

    m = re.search(r'temporizador de (\d+) minutos?', t)
    if m:
        mins = int(m.group(1))
        return {"respuesta": f"Temporizador de {mins} minutos iniciado. ¡Yo te aviso!", "emocion": "feliz", "timer": mins * 60}

    if "modo concentración" in t or "modo concentracion" in t:
        return {"respuesta": "Modo concentración activado por 25 minutos. ¡A estudiar o trabajar!", "emocion": "normal", "timer": 1500}

    if "modo fiesta" in t:
        return {"respuesta": "¡Modo fiesta activado! A bailar conmigo.", "emocion": "fiesta"}

    if "asco" in t or "asqueroso" in t or "vomito" in t:
        return {"respuesta": "¡Puaj! Eso sí me dio asquito.", "emocion": "vomito"}

    if "pablito" in t or "titito" in t or "modo bebe" in t:
        return {"respuesta": "¡Hola Pablito! Mira, un perrito dice guau. ¿Quieres escuchar más animalitos?", "emocion": "bebe"}

    emoc, resp = analizar_emocion_local(texto)
    if emoc:
        agregar_historial(texto, resp)
        return {"respuesta": resp, "emocion": emoc}

    if ("historia" in t or "cuento" in t) and ("navidad" in t or "navideñ" in t):
        prompt = f"""
        {FAMILIA}

        Cuenta una historia navideña tierna y familiar. Decide tú la extensión adecuada (entre 4 y 8 oraciones).
        NO uses emojis ni asteriscos.
        Devuelve SOLO JSON válido:
        {{"respuesta":"...","emocion":"navidad"}}
        """
        crudo = pensar_ia(prompt)
        resp, emoc = parsear_json_ia(crudo, "Había una vez una familia reunida en Navidad...")
        agregar_historial(texto, resp)
        return {"respuesta": resp, "emocion": "navidad"}

    prompt = f"""
    {FAMILIA}

    Historial reciente:
    {contexto_historial()}

    Instrucciones de respuesta:
    - Decide tú mismo la extensión: si la pregunta es simple, responde corto (1-2 oraciones); si pide explicación, detalle o historia, extiéndete con claridad (hasta 5-8 oraciones), sin cortarte artificialmente.
    - Responde con información concreta y ACTUALIZADA. Si necesitas verificar datos actuales, usa la búsqueda web.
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
