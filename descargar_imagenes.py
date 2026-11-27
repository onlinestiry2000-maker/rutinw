"""Descarga las imagenes de index.html a la carpeta img/ y actualiza los enlaces.
Uso: pon este archivo junto a index.html y ejecuta:  python descargar_imagenes.py
"""
import re
import shutil
import unicodedata
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
HTML = BASE / "index.html"
IMG = BASE / "img"


def extension(d):
    if d[:4] == b"GIF8": return ".gif"
    if d[:8] == b"\x89PNG\r\n\x1a\n": return ".png"
    if d[:3] == b"\xff\xd8\xff": return ".jpg"
    if d[:4] == b"RIFF" and d[8:12] == b"WEBP": return ".webp"
    return None  # no es una imagen (por ejemplo, una pagina de bloqueo)


def simple(nombre):
    t = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def descargar(url):
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(pedido, timeout=30) as r:
        return r.read()


def main():
    texto = HTML.read_text(encoding="utf-8")
    pares = re.findall(r"nombre:\s*'([^']+)',\s*img:\s*'(https?://[^']+)'", texto)
    pares += [("fondo", u) for u in re.findall(
        r'--fondo-img:\s*url\("(https?://[^"]+)"\)', texto)]
    if not pares:
        print("No quedan enlaces externos por descargar.")
        return

    copia = BASE / "index_original.html"
    if not copia.exists():
        shutil.copy(HTML, copia)
    IMG.mkdir(exist_ok=True)

    fallos = []
    for nombre, url in pares:
        try:
            datos = descargar(url)
            ext = extension(datos)
            if not ext:
                raise ValueError("la respuesta no es una imagen")
        except Exception as e:
            fallos.append((nombre, url))
            print(f"FALLO  {nombre}: {e}")
            continue
        archivo = simple(nombre) + ext
        (IMG / archivo).write_bytes(datos)
        texto = texto.replace(url, f"img/{archivo}")
        print(f"OK     {nombre} -> img/{archivo}")

    HTML.write_text(texto, encoding="utf-8")
    print(f"\nListo. Descargadas: {len(pares) - len(fallos)}. Fallaron: {len(fallos)}.")
    for nombre, url in fallos:
        print(f"- {nombre}\n  {url}")


if __name__ == "__main__":
    main()
