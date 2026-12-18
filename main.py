# En main.py, dentro de /preguntar
if "reproduce" in t and "video" not in t:
    # Comando de solo audio
    cancion = texto.replace("reproduce", "").strip()
    return {
        "respuesta": f"Listo, abriendo el reproductor de audio con {cancion}.",
        "emocion": "feliz",
        "accion": "abrir_audio",
        "query": cancion
    }

if "video" in t:
    # Comando de video
    tema = texto.replace("pon el video de", "").replace("video de", "").strip()
    return {
        "respuesta": f"Listo, abriendo YouTube con {tema}.",
        "emocion": "feliz",
        "accion": "abrir_video",
        "query": tema
    }
