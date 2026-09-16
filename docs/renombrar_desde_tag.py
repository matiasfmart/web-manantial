#!/usr/bin/env python3
"""
renombrar_desde_tag.py
------------------------
Colocar este script DENTRO de una carpeta con musica YA taggeada
(por ejemplo, despues de correr tag_radio.py), para renombrar los
archivos fisicos como "Artista - Titulo.ext", tomando el dato
directamente del tag ID3.

Por que hace falta esto:
  ZaraRadio en esta version usa el NOMBRE DEL ARCHIVO como titulo,
  no lee el tag ID3. Por eso, aunque el tag ya este bien, si el
  archivo se sigue llamando "cancion-video-oficial.mp3", ZaraRadio
  va a seguir mostrando (y transmitiendo) ese nombre crudo.

Que hace:
  - Recorre los archivos de audio de la carpeta.
  - Si tienen Artista y Titulo en el tag, los renombra a:
        Artista - Titulo.ext
  - Si falta Artista o Titulo en el tag, NO los toca (los deja con
    su nombre actual) - para no renombrar con datos incompletos.
  - Si el nombre resultante ya existe (dos canciones con el mismo
    Artista - Titulo), le agrega un numero al final para no
    pisar archivos.
  - Limpia caracteres que Windows no permite en nombres de archivo
    (\\ / : * ? " < > |).

Requisitos: pip install mutagen (si ya corriste tag_radio.py, ya lo tenes)

Uso:
  python renombrar_desde_tag.py
"""

import os
import re
import mutagen

AUDIO_EXTS = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac"}
CARACTERES_INVALIDOS = r'[\\/:*?"<>|]'


def limpiar_nombre(texto):
    """Saca caracteres que Windows no permite en nombres de archivo."""
    texto = re.sub(CARACTERES_INVALIDOS, "", texto)
    return texto.strip()


def obtener_artista_titulo(path):
    """Devuelve (artista, titulo) o (None, None) si falta alguno."""
    try:
        audio = mutagen.File(path, easy=True)
    except Exception:
        return None, None

    if audio is None:
        return None, None

    title = audio.get("title")
    artist = audio.get("artist")

    title_ok = bool(title) and bool(title[0].strip())
    artist_ok = bool(artist) and bool(artist[0].strip())

    if not (title_ok and artist_ok):
        return None, None

    return artist[0].strip(), title[0].strip()


def nombre_disponible(carpeta, nombre_base, ext):
    """Devuelve un nombre de archivo que no exista todavia en la carpeta."""
    candidato = f"{nombre_base}{ext}"
    if not os.path.exists(os.path.join(carpeta, candidato)):
        return candidato

    contador = 2
    while True:
        candidato = f"{nombre_base} ({contador}){ext}"
        if not os.path.exists(os.path.join(carpeta, candidato)):
            return candidato
        contador += 1


def main():
    folder = os.path.dirname(os.path.abspath(__file__))
    os.chdir(folder)

    files = [f for f in os.listdir(folder)
             if os.path.isfile(os.path.join(folder, f))
             and f != os.path.basename(__file__)
             and os.path.splitext(f)[1].lower() in AUDIO_EXTS]

    renombrados = 0
    sin_tag = 0

    for fname in files:
        path = os.path.join(folder, fname)
        ext = os.path.splitext(fname)[1]

        artist, title = obtener_artista_titulo(path)

        if artist is None or title is None:
            sin_tag += 1
            continue

        nombre_base = limpiar_nombre(f"{artist} - {title}")
        if not nombre_base:
            sin_tag += 1
            continue

        nuevo_nombre = nombre_disponible(folder, nombre_base, ext)

        if nuevo_nombre == fname:
            continue  # ya se llama asi, no hace falta tocarlo

        try:
            os.rename(path, os.path.join(folder, nuevo_nombre))
        except PermissionError:
            print(f"  [BLOQUEADO] {fname} - esta abierto por otro programa "
                  f"(cerra ZaraRadio o sacalo de la playlist y reintenta)")
            continue
        except OSError as e:
            print(f"  [ERROR] {fname} - {e}")
            continue

        print(f"  [RENOMBRADO] {fname}  ->  {nuevo_nombre}")
        renombrados += 1

    print(f"\nListo. {renombrados} archivos renombrados.")
    print(f"{sin_tag} archivos sin Artista/Titulo completos (no se tocaron).")


if __name__ == "__main__":
    main()
