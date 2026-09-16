#!/usr/bin/env python3
"""
tag_radio.py
-------------
Colocar este script DENTRO de la carpeta con los archivos de musica
a taggear, y correrlo desde ahi. Va a:

  1. Buscar todos los archivos de audio/video soportados en esa misma carpeta
     (no busca en subcarpetas).
  2. Si es un archivo de video (mp4/webm/mkv/mov), extraer solo el audio
     a un .mp3 nuevo (deja el video original intacto).
  3. Calcular el fingerprint del audio y consultarlo contra AcoustID.
  4. Si hay un match confiable, escribir Artista/Titulo/Album correctos
     en el archivo.
  5. Si NO hay match confiable, mover el archivo a una subcarpeta
     "revisar_manual" para que lo taggees a mano (con Mp3Tag, por ej.)
     en vez de arriesgar un tag incorrecto automatico.

REQUISITOS (instalar una sola vez):
  pip install pyacoustid mutagen
  - Instalar Chromaprint (trae el binario "fpcalc"):
      Windows: https://acoustid.org/chromaprint -> descargar y agregar
               la carpeta al PATH del sistema.
  - Instalar FFmpeg (para extraer audio de videos) y agregarlo al PATH:
      https://ffmpeg.org/download.html
  - Conseguir una API key gratuita de AcoustID:
      https://acoustid.org/api-key
      y pegarla abajo en API_KEY, o setearla como variable de entorno
      ACOUSTID_API_KEY.

Uso:
  python tag_radio.py
"""

import os
import sys
import shutil
import subprocess

import acoustid
import mutagen

# ---------------- CONFIGURACION ----------------
API_KEY = os.environ.get("ACOUSTID_API_KEY", "4lPKoadPKh")
CONFIDENCE_THRESHOLD = 0.5  # 0.0 a 1.0 - mas alto = mas exigente
AUDIO_EXTS = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac"}
VIDEO_EXTS = {".mp4", ".webm", ".mkv", ".mov"}
REVIEW_FOLDER = "revisar_manual"
# -------------------------------------------------


def extract_audio(video_path):
    """Extrae el audio de un video a un .mp3 nuevo en la misma carpeta."""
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


def identify(path):
    """Devuelve (score, title, artist) del mejor match, o None."""
    try:
        results = list(acoustid.match(API_KEY, path))
    except acoustid.NoBackendError:
        print("  [ERROR] No se encontro fpcalc. Revisa la instalacion de Chromaprint.")
        return None
    except acoustid.WebServiceError as e:
        print(f"  [ERROR] Fallo la consulta a AcoustID: {e}")
        return None
    except Exception as e:
        print(f"  [ERROR] {e}")
        return None

    if not results:
        return None

    best = max(results, key=lambda r: r[0])
    score, recording_id, title, artist = best
    if not title or not artist:
        return None
    return score, title, artist


def write_tags(path, title, artist):
    """Escribe Titulo/Artista en el archivo usando mutagen (modo facil)."""
    audio = mutagen.File(path, easy=True)
    if audio is None:
        print(f"  [ERROR] mutagen no reconoce el formato de {path}")
        return False
    audio["title"] = title
    audio["artist"] = artist
    audio.save()
    return True


def move_to_review(path):
    os.makedirs(REVIEW_FOLDER, exist_ok=True)
    dest = os.path.join(REVIEW_FOLDER, os.path.basename(path))
    shutil.move(path, dest)


def main():
    folder = os.path.dirname(os.path.abspath(__file__))
    os.chdir(folder)

    if API_KEY == "PEGA_TU_API_KEY_ACA":
        print("Falta configurar tu API key de AcoustID (variable API_KEY "
              "arriba en el script, o la variable de entorno ACOUSTID_API_KEY).")
        sys.exit(1)

    files = [f for f in os.listdir(folder)
             if os.path.isfile(os.path.join(folder, f))
             and f != os.path.basename(__file__)]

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
            continue  # no es audio ni video, se ignora

        print(f"Identificando: {os.path.basename(target)}")
        result = identify(target)

        if result and result[0] >= CONFIDENCE_THRESHOLD:
            score, title, artist = result
            if write_tags(target, title, artist):
                print(f"  [OK] {artist} - {title}  (confianza: {score:.2f})")
        else:
            print("  [DUDOSO] Sin match confiable, moviendo a revisar_manual/")
            move_to_review(target)

    print("\nListo. Revisa la carpeta 'revisar_manual' si quedo algo pendiente.")


if __name__ == "__main__":
    main()
