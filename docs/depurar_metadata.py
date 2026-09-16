#!/usr/bin/env python3
"""
depurar_metadata.py
--------------------
Colocar este script DENTRO de una carpeta con musica ya procesada,
para separar (NO borrar) los archivos a los que les falta Titulo
o Artista en el tag.

Que hace:
  - Revisa cada archivo de audio de la carpeta.
  - Si le falta Titulo o Artista (vacio o ausente), lo MUEVE a una
    subcarpeta "sin_metadata" para que lo revises a mano (con Mp3Tag,
    por ejemplo).
  - Los que SI tienen Titulo y Artista completos, los deja donde estan,
    intactos.

Por que mover y no borrar:
  Un archivo sin metadata sigue siendo una cancion real que necesitas
  para el aire - el problema es solo el dato, no el audio. Borrarlo
  significa perder la cancion para siempre sin forma de recuperarla.
  Separandolo en una carpeta aparte, podes revisar y completar el tag
  a mano en un rato (ya que escuchando la cancion seguramente sepas
  cual es), sin arriesgar perder nada.

Requisitos: pip install mutagen  (si ya corriste tag_radio.py, ya lo tenes)

Uso:
  python depurar_metadata.py
"""

import os
import shutil
import mutagen

AUDIO_EXTS = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac"}
SIN_METADATA_FOLDER = "sin_metadata"


def tiene_metadata_completa(path):
    """True si el archivo tiene Titulo Y Artista, ambos no vacios."""
    try:
        audio = mutagen.File(path, easy=True)
    except Exception:
        return False

    if audio is None:
        return False

    title = audio.get("title")
    artist = audio.get("artist")

    title_ok = bool(title) and bool(title[0].strip())
    artist_ok = bool(artist) and bool(artist[0].strip())

    return title_ok and artist_ok


def main():
    folder = os.path.dirname(os.path.abspath(__file__))
    os.chdir(folder)

    files = [f for f in os.listdir(folder)
             if os.path.isfile(os.path.join(folder, f))
             and f != os.path.basename(__file__)
             and os.path.splitext(f)[1].lower() in AUDIO_EXTS]

    incompletos = []
    completos = 0

    for fname in files:
        path = os.path.join(folder, fname)
        if tiene_metadata_completa(path):
            completos += 1
        else:
            incompletos.append(fname)

    if incompletos:
        os.makedirs(SIN_METADATA_FOLDER, exist_ok=True)
        for fname in incompletos:
            shutil.move(os.path.join(folder, fname),
                        os.path.join(SIN_METADATA_FOLDER, fname))
            print(f"  [MOVIDO] {fname}")

    print(f"\nListo. {completos} archivos con metadata completa (sin tocar).")
    print(f"{len(incompletos)} archivos movidos a '{SIN_METADATA_FOLDER}/' para revisar a mano.")


if __name__ == "__main__":
    main()
