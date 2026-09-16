#!/usr/bin/env python3
"""
radio_pipeline.py
-------------------
Colocar este script DENTRO de la carpeta con la musica a procesar.

Por cada archivo:

  1. VERIFICAR: intenta identificar la cancion SIEMPRE (aunque ya
     tenga metadata cargada), porque a veces esa metadata esta mal.
        a) Primero por AUDIO (AcoustID) - el metodo mas confiable.
        b) Si el audio no da un match confiable, prueba por TEXTO
           (iTunes + Deezer, usando el nombre del archivo limpio) y
           se queda con el resultado mas parecido de los dos.
  2. TAGGEAR: escribe Artista/Titulo con el mejor resultado encontrado.
  3. RENOMBRAR: el archivo fisico pasa a llamarse "Artista - Titulo.ext"
     (ZaraRadio usa el nombre de archivo, no el tag, para mostrar y
     transmitir el titulo - por eso este paso es necesario).
  4. NORMALIZAR VOLUMEN: pasa el audio por normalizacion de loudness
     (EBU R128, el estandar que usan las radios profesionales) para
     que no haya saltos de volumen entre canciones de distintas
     fuentes. Esto se aplica a TODOS los archivos, confirmados o no -
     es un tema de calidad de audio, independiente de si la
     identificacion salio bien.

  Si NINGUN metodo llega al umbral de confianza, la cancion se
  considera "dudosa": igual se le pone el MEJOR candidato encontrado
  como tag y nombre (para facilitar la revision con solo escuchar y
  confirmar), y se mueve a la subcarpeta "revisar_manual" - probable-
  mente la mayoria ya esten bien, el algoritmo solo fue estricto y no
  llego al umbral. Si no se encontro NINGUN candidato (ni por audio ni
  por texto), el archivo se mueve tal cual, sin tocar tag ni nombre.

IMPORTANTE: cerra ZaraRadio antes de correr este script. Si la
carpeta esta cargada en su playlist, va a tener los archivos abiertos
y el paso de renombrado va a fallar con un error de permisos.

REQUISITOS (instalar una sola vez):
  pip install pyacoustid mutagen requests
  - Chromaprint (fpcalc) instalado y en el PATH
  - FFmpeg instalado y en el PATH
  - API key gratuita de AcoustID: https://acoustid.org/api-key

Uso:
  python radio_pipeline.py
"""

import os
import re
import sys
import time
import shutil
import subprocess
import difflib

import requests
import acoustid
import mutagen

# ---------------- CONFIGURACION ----------------
API_KEY = (os.environ.get("ACOUSTID_API_KEY") or "").strip().strip('"').strip() or "Shh3s70ltY"
CONFIDENCE_THRESHOLD = 0.5   # umbral para aceptar un match de AUDIO
TEXT_MATCH_THRESHOLD = 0.55  # umbral para aceptar un match de TEXTO
AUDIO_EXTS = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac"}
VIDEO_EXTS = {".mp4", ".webm", ".mkv", ".mov"}
REVIEW_FOLDER = "revisar_manual"
CARACTERES_INVALIDOS = r'[\\/:*?"<>|]'
NORMALIZAR_VOLUMEN = True  # poner en False para desactivar este paso

RUIDO_FILENAME = [
    r"video oficial", r"oficial hd", r"en vivo", r"live", r"letra[s]?",
    r"cover", r"hd", r"4k", r"lyric[s]?", r"official", r"audio",
    r"spectrum", r"con letra[s]?",
]
# -------------------------------------------------


def extract_audio(video_path):
    base, _ = os.path.splitext(video_path)
    out_path = base + "_audio.mp3"
    cmd = ["ffmpeg", "-y", "-i", video_path, "-vn", "-acodec", "libmp3lame",
           "-q:a", "2", out_path]
    result = subprocess.run(cmd, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
    if result.returncode != 0 or not os.path.exists(out_path):
        print(f"  [ERROR] No se pudo extraer audio de {video_path}")
        return None
    return out_path


def normalizar_volumen(path):
    """Normaliza el loudness del archivo in-place (via un temporal),
    usando el estandar EBU R128 que usan las radios profesionales."""
    base, ext = os.path.splitext(path)
    temp_path = base + "_norm" + ext
    cmd = ["ffmpeg", "-y", "-i", path, "-af",
           "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", temp_path]
    result = subprocess.run(cmd, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
    if result.returncode != 0 or not os.path.exists(temp_path):
        print(f"  [AVISO] No se pudo normalizar volumen de {os.path.basename(path)}")
        return path
    os.replace(temp_path, path)  # reemplaza el original por el normalizado
    return path


def limpiar_para_busqueda(nombre_archivo):
    texto = os.path.splitext(nombre_archivo)[0]
    texto = texto.replace("-", " ").replace("_", " ")
    texto = re.sub(r"\(.*?\)|\[.*?\]", " ", texto)
    for patron in RUIDO_FILENAME:
        texto = re.sub(patron, " ", texto, flags=re.IGNORECASE)
    texto = re.sub(r"\b(19|20)\d{2}\b", " ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def buscar_por_texto(nombre_archivo):
    """Prueba iTunes y Deezer. Devuelve el mejor candidato encontrado
    (similitud, title, artist) sin filtrar por umbral - el llamador
    decide si supera el umbral o si lo usa como pista."""
    query = limpiar_para_busqueda(nombre_archivo)
    if not query:
        return None

    candidatos = []

    try:
        resp = requests.get(
            "https://itunes.apple.com/search",
            params={"term": query, "media": "music", "limit": 5},
            timeout=10,
        )
        resp.raise_for_status()
        for r in resp.json().get("results", []):
            title, artist = r.get("trackName"), r.get("artistName")
            if title and artist:
                candidatos.append((title, artist))
    except Exception as e:
        print(f"  [ERROR] Fallo la busqueda en iTunes: {e}")

    try:
        resp = requests.get(
            "https://api.deezer.com/search",
            params={"q": query, "limit": 5},
            timeout=10,
        )
        resp.raise_for_status()
        for r in resp.json().get("data", []):
            title = r.get("title")
            artist = (r.get("artist") or {}).get("name")
            if title and artist:
                candidatos.append((title, artist))
    except Exception as e:
        print(f"  [ERROR] Fallo la busqueda en Deezer: {e}")

    mejor = None
    for title, artist in candidatos:
        similitud = difflib.SequenceMatcher(
            None, query.lower(), f"{artist} {title}".lower()).ratio()
        if mejor is None or similitud > mejor[0]:
            mejor = (similitud, title, artist)

    return mejor


def identify_audio(path):
    """Un solo intento (sin reintentos - rara vez ayudan y solo
    demoran el proceso). Devuelve (score, title, artist) o None.
    Llama a la API directamente (en vez de usar acoustid.match) para
    poder mostrar el motivo REAL del error, que la libreria pyacoustid
    esconde detras de un generico "status: error"."""
    try:
        duration, fingerprint = acoustid.fingerprint_file(path)
    except acoustid.NoBackendError:
        print("  [ERROR] No se encontro fpcalc. Revisa la instalacion de Chromaprint.")
        return None
    except Exception as e:
        print(f"  [ERROR] No se pudo calcular el fingerprint: {e}")
        return None

    try:
        resp = requests.get(
            "https://api.acoustid.org/v2/lookup",
            params={
                "client": API_KEY,
                "duration": int(duration),
                "fingerprint": fingerprint,
                "meta": "recordings",
            },
            timeout=15,
        )
        data = resp.json()
    except Exception as e:
        print(f"  [ERROR] No se pudo contactar a AcoustID (red/timeout): {e}")
        return None

    if data.get("status") != "ok":
        mensaje = data.get("error", {}).get("message", "sin detalle")
        print(f"  [ERROR] AcoustID respondio con error: {mensaje}")
        return None

    results = data.get("results", [])
    if not results:
        return None

    mejor = None
    for r in results:
        score = r.get("score", 0)
        for rec in r.get("recordings", []):
            title = rec.get("title")
            artistas = rec.get("artists", [])
            artist = artistas[0].get("name") if artistas else None
            if title and artist:
                if mejor is None or score > mejor[0]:
                    mejor = (score, title, artist)

    return mejor


def write_tags(path, title, artist):
    audio = mutagen.File(path, easy=True)
    if audio is None:
        print(f"  [ERROR] mutagen no reconoce el formato de {path}")
        return False
    audio["title"] = title
    audio["artist"] = artist
    audio.save()
    return True


def limpiar_nombre(texto):
    texto = re.sub(CARACTERES_INVALIDOS, "", texto)
    return texto.strip()


def nombre_disponible(carpeta, nombre_base, ext):
    candidato = f"{nombre_base}{ext}"
    if not os.path.exists(os.path.join(carpeta, candidato)):
        return candidato
    contador = 2
    while True:
        candidato = f"{nombre_base} ({contador}){ext}"
        if not os.path.exists(os.path.join(carpeta, candidato)):
            return candidato
        contador += 1


def renombrar(path, artist, title):
    folder = os.path.dirname(path)
    ext = os.path.splitext(path)[1]
    nombre_base = limpiar_nombre(f"{artist} - {title}")
    if not nombre_base:
        return path

    nuevo_nombre = nombre_disponible(folder, nombre_base, ext)
    nuevo_path = os.path.join(folder, nuevo_nombre)

    if nuevo_path == path:
        return path

    try:
        os.rename(path, nuevo_path)
    except PermissionError:
        print(f"  [BLOQUEADO] No se pudo renombrar - archivo abierto por otro "
              f"programa (cerra ZaraRadio y reintenta)")
        return path
    except OSError as e:
        print(f"  [ERROR] No se pudo renombrar: {e}")
        return path

    return nuevo_path


def move_to_review(path):
    folder = os.path.dirname(path)
    os.makedirs(os.path.join(folder, REVIEW_FOLDER), exist_ok=True)
    dest = os.path.join(folder, REVIEW_FOLDER, os.path.basename(path))
    shutil.move(path, dest)
    return dest


def validar_api_key():
    """Prueba la API key contra AcoustID antes de procesar nada. Devuelve
    True si la key es valida (o si no se pudo verificar por red), False
    si el servidor confirma que la key esta mal."""
    try:
        resp = requests.get(
            "https://api.acoustid.org/v2/lookup",
            params={"client": API_KEY, "duration": 1, "fingerprint": "AQAAAA"},
            timeout=10,
        )
        data = resp.json()
    except Exception as e:
        print(f"[AVISO] No se pudo validar la API key de antemano (sin conexion?): {e}")
        return True  # no bloqueamos por un problema de red puntual

    if data.get("status") != "ok" and data.get("error", {}).get("code") == 4:
        print(f"[ERROR FATAL] La API key '{API_KEY}' no es valida segun AcoustID.")
        print("Verifica que sea la CLIENT key de https://acoustid.org/my-applications")
        print("(no la USER key de https://acoustid.org/api-key, que es para otra cosa).")
        return False

    return True


def main():
    folder = os.path.dirname(os.path.abspath(__file__))
    os.chdir(folder)

    if not API_KEY:
        print("Falta configurar tu API key de AcoustID.")
        sys.exit(1)

    print(f"[DEBUG] Usando API key: '{API_KEY}' (largo: {len(API_KEY)})")

    if not validar_api_key():
        sys.exit(1)

    files = [f for f in os.listdir(folder)
             if os.path.isfile(os.path.join(folder, f))
             and f != os.path.basename(__file__)]

    confirmados = 0
    dudosos = 0

    for fname in files:
        ext = os.path.splitext(fname)[1].lower()
        path = os.path.join(folder, fname)

        if ext in VIDEO_EXTS:
            print(f"[VIDEO] Extrayendo audio de: {fname}")
            audio_path = extract_audio(path)
            if audio_path is None:
                continue
            target = audio_path
        elif ext in AUDIO_EXTS:
            target = path
        else:
            continue

        print(f"Verificando: {os.path.basename(target)}")

        # Paso 1: siempre intenta por AUDIO primero
        result = identify_audio(target)
        time.sleep(1)  # pausa para no pasarnos del limite de la API
        origen = "audio"

        confirmado = result and result[0] >= CONFIDENCE_THRESHOLD

        # Paso 2: si el audio no fue confiable, prueba por TEXTO
        texto_candidato = None
        if not confirmado:
            texto_candidato = buscar_por_texto(fname)
            if texto_candidato and texto_candidato[0] >= TEXT_MATCH_THRESHOLD:
                result = texto_candidato
                origen = "texto"
                confirmado = True
            elif texto_candidato and (result is None or texto_candidato[0] > result[0]):
                # el texto no llego al umbral, pero es mejor pista que el audio
                result = texto_candidato
                origen = "texto"

        if result is None:
            print("  [SIN DATOS] No se encontro ningun candidato")
            if NORMALIZAR_VOLUMEN:
                normalizar_volumen(target)
            move_to_review(target)
            dudosos += 1
            continue

        score, title, artist = result
        write_tags(target, title, artist)
        nuevo_path = renombrar(target, artist, title)

        if NORMALIZAR_VOLUMEN:
            normalizar_volumen(nuevo_path)

        if confirmado:
            print(f"  [OK-{origen.upper()}] {artist} - {title}  "
                  f"(similitud: {score:.2f}) -> {os.path.basename(nuevo_path)}")
            confirmados += 1
        else:
            dest = move_to_review(nuevo_path)
            print(f"  [DUDOSO-{origen.upper()}] mejor candidato: {artist} - {title} "
                  f"(similitud: {score:.2f}) -> movido a revisar_manual/ "
                  f"ya taggeado, renombrado y normalizado con ese candidato")
            dudosos += 1

    print(f"\nListo. {confirmados} confirmados (taggeados y renombrados).")
    print(f"{dudosos} en '{REVIEW_FOLDER}/' pendientes de confirmar a mano.")
    if NORMALIZAR_VOLUMEN:
        print("Todos los archivos (confirmados y dudosos) fueron normalizados en volumen.")


if __name__ == "__main__":
    main()
