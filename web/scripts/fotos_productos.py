"""Descarga fotos de producto desde la API oficial de Pixabay o de Pexels (ambas: uso comercial gratuito).

Uso:
  python web/scripts/fotos_productos.py candidatas     # hojas de contacto en web/scripts/_candidatas/ para elegir
  python web/scripts/fotos_productos.py descargar      # descarga la elección de ELEGIDAS (o la 1.ª candidata)

Lee PIXABAY_API_KEY (preferida) o PEXELS_API_KEY de .env. Pixabay no permite enlazar sus imágenes: se descargan. Guarda web/public/productos/<slug>.jpg (recorte cuadrado, hasta 1600 px)
y web/content/fotos.json con el crédito de cada foto. next/image genera las demás escalas.
"""
from __future__ import annotations

import io
import json
import os
import sys
from pathlib import Path

import httpx
from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parents[2]
WEB = RAIZ / "web"
SALIDA = WEB / "public" / "productos"
CANDIDATAS = WEB / "scripts" / "_candidatas"
MANIFIESTO = WEB / "content" / "fotos.json"

CONSULTAS = {
    "olla-antiadherente-24": "cooking pot white background",
    "olla-presion-6l": "pressure cooker",
    "sarten-28": "frying pan white background",
    "set-cuchillos-5": "knife block kitchen",
    "tabla-bambu": "bamboo cutting board",
    "hervidor-electrico": "electric kettle",
    "licuadora-600w": "blender kitchen appliance",
    "set-contenedores": "glass food storage containers",
    "trapeador-giratorio": "mop and bucket",
    "escoba-cerdas-suaves": "broom",
    "organizador-limpieza": "cleaning supplies caddy",
    "set-panos-microfibra": "microfiber cloths",
    "aspiradora-de-mano": "handheld vacuum cleaner",
    "cesto-ropa": "laundry basket",
    "juego-sabanas-2p": "white bed sheets",
    "almohada-viscoelastica": "pillow on bed",
    "edredon-reversible": "duvet bed",
    "lampara-velador": "bedside table lamp",
    "cortina-blackout": "window curtains",
    "espejo-redondo": "round wall mirror",
    "set-cojines": "throw pillows",
    "florero-ceramica": "ceramic vase",
    "reloj-pared": "minimalist wall clock",
    "vela-aromatica": "scented candle jar",
}

# Índice de la candidata elegida por producto tras revisar las hojas de contacto.
ELEGIDAS: dict[str, int] = {}


def leer_env() -> dict[str, str]:
    env = dict(os.environ)
    for linea in (RAIZ / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in linea and not linea.startswith("#"):
            k, v = linea.split("=", 1)
            env[k.strip()] = v.strip()
    return env


ENV = leer_env()
PROVEEDOR = "pixabay" if ENV.get("PIXABAY_API_KEY") else "pexels"


def normalizar(f: dict) -> dict:
    """Formato común: miniatura, original, autor, página y descripción."""
    if PROVEEDOR == "pixabay":
        return {"mini": f["webformatURL"], "grande": f["largeImageURL"], "autor": f["user"], "url": f["pageURL"], "alt": f.get("tags", ""), "color": None}
    return {"mini": f["src"]["medium"], "grande": f["src"]["original"], "autor": f["photographer"], "url": f["url"], "alt": f.get("alt", ""), "color": f.get("avg_color")}


def buscar(cli: httpx.Client, q: str) -> list[dict]:
    if PROVEEDOR == "pixabay":
        r = cli.get("https://pixabay.com/api/", params={"key": ENV["PIXABAY_API_KEY"], "q": q, "image_type": "photo", "per_page": 12, "safesearch": "true"})
        r.raise_for_status()
        return [normalizar(f) for f in r.json()["hits"]]
    r = cli.get("https://api.pexels.com/v1/search", params={"query": q, "per_page": 12, "orientation": "square"}, headers={"Authorization": ENV["PEXELS_API_KEY"]})
    r.raise_for_status()
    return [normalizar(f) for f in r.json()["photos"]]


def candidatas(cli: httpx.Client) -> None:
    CANDIDATAS.mkdir(parents=True, exist_ok=True)
    todo = {}
    for slug, q in CONSULTAS.items():
        fotos = buscar(cli, q)
        todo[slug] = fotos
        hoja = Image.new("RGB", (4 * 260, 3 * 280), "white")
        d = ImageDraw.Draw(hoja)
        for i, f in enumerate(fotos):
            im = Image.open(io.BytesIO(cli.get(f["mini"]).content)).convert("RGB")
            im.thumbnail((250, 250))
            hoja.paste(im, ((i % 4) * 260 + 5, (i // 4) * 280 + 5))
            d.text(((i % 4) * 260 + 5, (i // 4) * 280 + 258), str(i), fill="black")
        hoja.save(CANDIDATAS / f"{slug}.jpg", quality=80)
        print(slug, len(fotos))
    (CANDIDATAS / "candidatas.json").write_text(json.dumps(todo, ensure_ascii=False), encoding="utf-8")


def descargar(cli: httpx.Client) -> None:
    todo = json.loads((CANDIDATAS / "candidatas.json").read_text(encoding="utf-8"))
    SALIDA.mkdir(parents=True, exist_ok=True)
    manifiesto = {}
    for slug, fotos in todo.items():
        f = fotos[ELEGIDAS.get(slug, 0)]
        im = Image.open(io.BytesIO(cli.get(f["grande"]).content)).convert("RGB")
        lado = min(im.size)
        x, y = (im.width - lado) // 2, (im.height - lado) // 2
        im = im.crop((x, y, x + lado, y + lado))
        if lado > 1600:
            im = im.resize((1600, 1600), Image.LANCZOS)
        im.save(SALIDA / f"{slug}.jpg", quality=84, optimize=True, progressive=True)
        manifiesto[slug] = {
            "src": f"/productos/{slug}.jpg",
            "alt": f["alt"] or slug,
            "autor": f["autor"],
            "url": f["url"],
            "color": f["color"],
            "fuente": PROVEEDOR,
        }
        print("ok", slug)
    MANIFIESTO.write_text(json.dumps(manifiesto, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "candidatas"
    with httpx.Client(timeout=60, follow_redirects=True) as c:
        (candidatas if modo == "candidatas" else descargar)(c)
