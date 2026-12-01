"""Genera todos los SVG del README de perfil (incluida la animación AVR).

Identidad visual: placa de circuito impreso. Máscara de soldadura verde muy
oscura, pistas de cobre, serigrafía clara y un acento menta de "señal".

Uso:  python herramientas/generar_assets.py
"""
from __future__ import annotations

import base64
import math
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image

from avr_hero import generar_hero_avr

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = RAIZ / "assets"

# ── Paleta ────────────────────────────────────────────────────────────────
BG = "#0d1117"        # mismo lienzo que GitHub (modo oscuro)
PANEL = "#131920"
PANEL_HI = "#1a212a"
EDGE = "#2a333d"
GRID = "#1a2129"
COPPER = "#d9954f"
COPPER_HI = "#f3bd7a"
TIN = "#c9b48a"
SILK = "#eef4ef"
MUTED = "#9ca8b4"
DIM = "#5f6b77"
MINT = "#6fe0b4"
LED = "#ffb347"

SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
MONO = "'JetBrains Mono', 'Cascadia Code', Consolas, 'SFMono-Regular', Menlo, monospace"

ESTILO_BASE = f"""
    .sans {{ font-family: {SANS}; }}
    .mono {{ font-family: {MONO}; }}
"""

MOVIMIENTO = """
    .pulso { animation: pulso 3.2s linear infinite; }
    .pulso.b { animation-delay: -1.1s; animation-duration: 4s; }
    .pulso.c { animation-delay: -2.3s; animation-duration: 3.6s; }
    @keyframes pulso { from { stroke-dashoffset: 640; } to { stroke-dashoffset: 0; } }
    .led { animation: led 2.4s ease-in-out infinite; }
    @keyframes led { 0%, 100% { opacity: .35; } 50% { opacity: 1; } }
    .barrido { animation: barrido 4.5s linear infinite; }
    @keyframes barrido { from { transform: translateX(0); } to { transform: translateX(var(--d, 380px)); } }
    @media (prefers-reduced-motion: reduce) {
      .pulso, .led, .barrido { animation: none; }
      .pulso { stroke-dashoffset: 640; }
    }
"""

# ── Iconos (24×24, trazo) ─────────────────────────────────────────────────
ICONOS = {
    "software": '<path d="m8 7-5 5 5 5m8-10 5 5-5 5m-3-14-2 18"/>',
    "embebidos": '<rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9" y="9" width="6" height="6" rx="1"/>'
                 '<path d="M8 2v3m4-3v3m4-3v3M8 19v3m4-3v3m4-3v3M2 8h3m-3 4h3m-3 4h3m14-8h3m-3 4h3m-3 4h3"/>',
    "ia": '<path d="M6 6l4 4m3 3 5 5M5 18l5-5m4-4 4-5"/><circle cx="4" cy="4" r="2"/><circle cx="4" cy="19" r="2"/>'
          '<circle cx="12" cy="12" r="2"/><circle cx="20" cy="3" r="2"/><circle cx="20" cy="20" r="2"/>',
    "senales": '<path d="M1 13h3c2 0 2-8 5-8 3 0 3 15 6 15 3 0 3-8 5-8h3"/>',
    "plc": '<path d="M2 3v18m20-18v18M2 9h5m0-3v6m3-6v6m0-3h5m2-3c-2 2-2 4 0 6m2-6c2 2 2 4 0 6m1-3h2M2 17h20"/>',
    "cad": '<path d="m12 1 10 5.5v11L12 23 2 17.5v-11zM2 6.5 12 12l10-5.5M12 12v11"/>',
    "birrete": '<path d="m2 9 10-5 10 5-10 5zM6 11v5c0 1.5 3 3 6 3s6-1.5 6-3v-5M22 9v6"/>',
    "objetivo": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>',
    "antena": '<path d="M12 13v9M8 22h8M8.5 9.5a5 5 0 0 1 7 0M5.5 6.5a9.5 9.5 0 0 1 13 0"/><circle cx="12" cy="12.5" r="1.4"/>',
    "pin": '<path d="M12 22s7-6.5 7-12a7 7 0 0 0-14 0c0 5.5 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/>',
    "x": None,  # se dibuja relleno
    "linkedin": '<rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="7.75" cy="8" r=".7"/>'
                '<path d="M7.75 11.5v5m4-5v5m0-3.5a2.25 2.25 0 0 1 4.5 0v3.5"/>',
    "instagram": '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/>'
                 '<circle cx="17.5" cy="6.75" r=".45"/>',
}
X_PATH = "M17.3 3.5h2.8l-6.1 7 7.2 10h-5.6l-4.4-6.1-5.3 6.1H3.1l6.9-7.9-6.8-9H9l4 5.5 4.3-5.6ZM16.3 18.8h1.6L8.1 5.1H6.4Z"


def icono(nombre: str, x: float, y: float, color: str, escala: float = 1.0, grosor: float = 1.8) -> str:
    if nombre == "x":
        return f'<path transform="translate({x} {y}) scale({escala})" d="{X_PATH}" fill="{color}"/>'
    return (f'<g transform="translate({x} {y}) scale({escala})" fill="none" stroke="{color}" '
            f'stroke-width="{grosor}" stroke-linecap="round" stroke-linejoin="round">{ICONOS[nombre]}</g>')


# ── Utilidades ────────────────────────────────────────────────────────────
def t(s: str) -> str:
    return escape(s)


def ancho_mono(texto: str, tam: float, espaciado: float = 0.0) -> float:
    return len(texto) * (tam * 0.6 + espaciado)


def ancho_sans(texto: str, tam: float, negrita: bool = False) -> float:
    return len(texto) * tam * (0.58 if negrita else 0.53)


def partir(texto: str, max_chars: int) -> list[str]:
    lineas, actual = [], ""
    for palabra in texto.split():
        prueba = f"{actual} {palabra}".strip()
        if len(prueba) > max_chars and actual:
            lineas.append(actual)
            actual = palabra
        else:
            actual = prueba
    if actual:
        lineas.append(actual)
    return lineas


def chips(x: float, y: float, etiquetas: list[str], max_ancho: float, tam: float = 11.5,
          alto: float = 22, sep: float = 6, color_borde: str = EDGE, color_texto: str = SILK,
          relleno: str = PANEL_HI) -> tuple[str, float]:
    """Dibuja etiquetas tipo 'chip' con salto de línea. Devuelve (svg, y_final)."""
    partes, cx, cy = [], x, y
    for e in etiquetas:
        w = ancho_mono(e, tam) + 20
        if cx + w > x + max_ancho and cx > x:
            cx, cy = x, cy + alto + 8
        partes.append(
            f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{w:.1f}" height="{alto}" rx="{alto / 2}" '
            f'fill="{relleno}" stroke="{color_borde}"/>'
            f'<text class="mono" x="{cx + w / 2:.1f}" y="{cy + alto / 2 + tam * 0.36:.1f}" '
            f'font-size="{tam}" fill="{color_texto}" text-anchor="middle">{t(e)}</text>')
        cx += w + sep
    return "".join(partes), cy + alto


def svg(ancho: float, alto: float, cuerpo: str, etiqueta: str, extra_css: str = "",
        dims: tuple[str, str] | None = None) -> str:
    w, h = dims if dims else (f"{ancho:g}", f"{alto:g}")
    vb = f' viewBox="0 0 {ancho:g} {alto:g}"' if not dims else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"'
            f'{vb} width="{w}" height="{h}" role="img" aria-label="{t(etiqueta)}">\n'
            f'  <title>{t(etiqueta)}</title>\n  <style>{ESTILO_BASE}{extra_css}  </style>\n'
            f'{cuerpo}\n</svg>\n')


def guardar(ruta: str, contenido: str) -> None:
    destino = ASSETS / ruta
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(contenido, encoding="utf-8")
    print(f"  {ruta:<36} {len(contenido.encode()) / 1024:6.1f} KB")


def imagen_b64(ruta: str, max_lado: int | None = None) -> str:
    im = Image.open(ASSETS / ruta)
    if max_lado and max(im.size) > max_lado:
        im.thumbnail((max_lado, max_lado), Image.LANCZOS)
    buf = BytesIO()
    if im.mode in ("RGBA", "LA", "P"):
        im.save(buf, "PNG", optimize=True)
        mime = "png"
    else:
        im.convert("RGB").save(buf, "JPEG", quality=86, optimize=True)
        mime = "jpeg"
    return f"data:image/{mime};base64,{base64.b64encode(buf.getvalue()).decode()}"


def defs_comunes() -> str:
    return f"""
  <defs>
    <pattern id="puntos" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="{GRID}"/>
    </pattern>
    <linearGradient id="cobre" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{COPPER_HI}"/><stop offset="1" stop-color="{COPPER}"/>
    </linearGradient>
    <linearGradient id="menta" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{MINT}"/><stop offset="1" stop-color="#b9f3dc"/>
    </linearGradient>
    <radialGradient id="brillo">
      <stop offset="0" stop-color="{LED}" stop-opacity=".9"/><stop offset="1" stop-color="{LED}" stop-opacity="0"/>
    </radialGradient>
  </defs>"""


def barreno(cx: float, cy: float) -> str:
    return (f'<circle cx="{cx}" cy="{cy}" r="8" fill="none" stroke="#3a434e" stroke-width="2.4"/>'
            f'<circle cx="{cx}" cy="{cy}" r="4" fill="#05070a"/>')


def via(cx: float, cy: float, r: float = 4.2) -> str:
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{BG}" stroke="{COPPER}" stroke-width="2"/>'


# ── Circuito del encabezado ───────────────────────────────────────────────
def circuito() -> str:
    """Microcontrolador con pistas de cobre (coordenadas x 560‥1000, y 0‥280)."""
    p = []
    pista = f'fill="none" stroke="{COPPER}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" opacity=".85"'
    xs = [762 + 16 * i for i in range(7)]
    ys = [92 + 16 * i for i in range(7)]
    rutas = [
        "M762 72V66l-10-10H600", "M778 72V54l-10-10H585", "M794 72V42l-10-10H570",
        "M810 72V52",
        "M826 72V42l10-10h104", "M842 72V54l10-10h108", "M858 72V66l10-10h52",
        "M762 208v6l-10 10H620", "M778 208v18l-10 10H600", "M794 208v30l-10 10H580",
        "M810 208v20", "M826 208v26",
        "M858 208v6l10 10h30", "M842 208v30l10 10h40",
    ]
    finales = [(600, 56), (585, 44), (570, 32), (810, 50), (940, 32), (960, 44), (920, 56),
               (620, 224), (600, 236), (580, 248), (810, 230), (826, 236), (892, 258)]
    for i, y in enumerate(ys):
        largo = [700, 680, 655, 610, 655, 680, 700][i]
        rutas.append(f"M742 {y}H{largo}")
        finales.append((largo, y))
        fin_d = 906 + (i % 2) * 26
        rutas.append(f"M878 {y}H{fin_d}")
        finales.append((fin_d, y))
    for r in rutas:
        p.append(f'<path d="{r}" {pista}/>')
    for cx, cy in finales:
        p.append(via(cx, cy))
    # Resistencia y LED
    p.append(f'<rect x="896" y="216" width="26" height="12" rx="2" fill="#151d1b" stroke="{TIN}" stroke-width="1.2"/>')
    p.append(f'<path d="M922 224h18" {pista}/>')
    p.append(f'<circle cx="952" cy="224" r="26" fill="url(#brillo)" class="led"/>')
    p.append(f'<rect x="942" y="217" width="20" height="14" rx="3" fill="#3a2a12" stroke="{TIN}" stroke-width="1.2"/>')
    p.append(f'<rect x="946" y="220" width="12" height="8" rx="2" fill="{LED}" class="led"/>')
    p.append(f'<text class="mono" x="909" y="208" font-size="10" fill="{MUTED}" text-anchor="middle">R1</text>')
    p.append(f'<text class="mono" x="952" y="208" font-size="10" fill="{MUTED}" text-anchor="middle">D1</text>')
    # Pads y cuerpo del chip
    for x in xs:
        p.append(f'<rect x="{x - 3}" y="71" width="6" height="10" rx="1" fill="{TIN}"/>')
        p.append(f'<rect x="{x - 3}" y="199" width="6" height="10" rx="1" fill="{TIN}"/>')
    for y in ys:
        p.append(f'<rect x="741" y="{y - 3}" width="10" height="6" rx="1" fill="{TIN}"/>')
        p.append(f'<rect x="869" y="{y - 3}" width="10" height="6" rx="1" fill="{TIN}"/>')
    p.append('<rect x="750" y="80" width="120" height="120" rx="9" fill="#161c1b" stroke="#2e3836" stroke-width="1.5"/>')
    p.append('<circle cx="764" cy="94" r="3.5" fill="#2e3836"/>')
    p.append(f'<text class="sans" x="810" y="138" font-size="22" font-weight="700" fill="{SILK}" text-anchor="middle" letter-spacing="1">EPP</text>')
    p.append(f'<text class="mono" x="810" y="158" font-size="10.5" fill="{MUTED}" text-anchor="middle" letter-spacing="1.5">HW·SW·IA</text>')
    # Pulsos de señal (de la serigrafía hacia el chip)
    pulso = f'fill="none" stroke="{MINT}" stroke-width="2.6" stroke-linecap="round" stroke-dasharray="16 624"'
    p.append(f'<path class="pulso" d="M585 44h183l10 10v18" {pulso}/>')
    p.append(f'<path class="pulso b" d="M610 140h132" {pulso}/>')
    p.append(f'<path class="pulso c" d="M858 208v6l10 10h30" {pulso}/>')
    return "\n  ".join(p)


def encabezado() -> None:
    etiqueta = ("Ángel Enrique Pérez Pérez · Electronics Engineering & Software Development · "
                "Bridging hardware, software and intelligence. · Oaxaca, México")
    # Escritorio
    chips_info, _ = chips(56, 230, ["◉ Oaxaca, México", "TecNM · IT Oaxaca"], 500, tam=12, alto=26,
                          sep=10, color_texto=MUTED)
    cuerpo = f"""{defs_comunes()}
  <rect width="1000" height="280" rx="20" fill="{BG}"/>
  <rect width="1000" height="280" rx="20" fill="url(#puntos)"/>
  <rect x="1" y="1" width="998" height="278" rx="19" fill="none" stroke="{EDGE}" stroke-width="2"/>
  {barreno(26, 26)}{barreno(974, 26)}{barreno(26, 254)}{barreno(974, 254)}
  {circuito()}
  <text class="mono" x="56" y="66" font-size="12.5" fill="{COPPER}" letter-spacing="3">▸ ELECTRONICS ENGINEERING · SOFTWARE DEV</text>
  <text class="sans" x="54" y="124" font-size="52" font-weight="700" fill="{SILK}">Ángel Enrique</text>
  <text class="sans" x="54" y="178" font-size="52" font-weight="700" fill="url(#menta)">Pérez Pérez</text>
  <text class="sans" x="56" y="212" font-size="17" font-style="italic" fill="{MUTED}">Bridging hardware, software and intelligence.</text>
  {chips_info}"""
    guardar("encabezado.svg", svg(1000, 280, cuerpo, etiqueta, MOVIMIENTO))

    # Móvil
    chips_m, _ = chips(32, 352, ["◉ Oaxaca, México", "TecNM · IT Oaxaca"], 460, tam=13, alto=28,
                       sep=10, color_texto=MUTED)
    cuerpo = f"""{defs_comunes()}
  <rect width="520" height="410" rx="20" fill="{BG}"/>
  <rect width="520" height="410" rx="20" fill="url(#puntos)"/>
  <rect x="1" y="1" width="518" height="408" rx="19" fill="none" stroke="{EDGE}" stroke-width="2"/>
  {barreno(24, 24)}{barreno(24, 386)}{barreno(496, 386)}
  <g transform="translate(-108 6) scale(.63)">
  {circuito()}
  </g>
  <text class="mono" x="32" y="70" font-size="11" fill="{DIM}" letter-spacing="2">EPP-2026</text>
  <text class="mono" x="32" y="88" font-size="11" fill="{DIM}" letter-spacing="2">REV A</text>
  <text class="mono" x="32" y="208" font-size="12" fill="{COPPER}" letter-spacing="2">▸ ELECTRONICS ENG · SOFTWARE DEV</text>
  <text class="sans" x="30" y="258" font-size="46" font-weight="700" fill="{SILK}">Ángel Enrique</text>
  <text class="sans" x="30" y="306" font-size="46" font-weight="700" fill="url(#menta)">Pérez Pérez</text>
  <text class="sans" x="32" y="336" font-size="15.5" font-style="italic" fill="{MUTED}">Bridging hardware, software and intelligence.</text>
  {chips_m}"""
    guardar("encabezado-movil.svg", svg(520, 410, cuerpo, etiqueta, MOVIMIENTO))


# ── Títulos de sección (ancho fluido, el texto no se escala) ──────────────
def seccion(archivo: str, numero: str, titulo: str, red: str) -> None:
    fin_titulo = 66 + ancho_sans(titulo, 21, True)
    x1 = fin_titulo + 20
    cuerpo = f"""{defs_comunes()}
  <rect x="0" y="6" width="100%" height="56" rx="12" fill="{PANEL}"/>
  <rect x="0" y="6" width="100%" height="56" rx="12" fill="url(#puntos)" opacity=".7"/>
  <rect x="12" y="16" width="36" height="36" rx="9" fill="url(#cobre)"/>
  <text class="mono" x="30" y="39" font-size="14" font-weight="700" fill="#2b1706" text-anchor="middle">{numero}</text>
  <text class="sans" x="64" y="42" font-size="21" font-weight="700" fill="{SILK}">{t(titulo)}</text>
  <line x1="{x1:.0f}" y1="34" x2="95.5%" y2="34" stroke="{COPPER}" stroke-width="2" opacity=".55"/>
  {via(x1, 34, 3.6)}
  <circle cx="96.6%" cy="34" r="4.6" fill="{BG}" stroke="{COPPER}" stroke-width="2"/>
  <svg x="95.5%" y="0" overflow="visible">
    <text class="mono" x="-8" y="27" font-size="10" fill="{DIM}" text-anchor="end" letter-spacing="1.5">{red}</text>
  </svg>"""
    guardar(f"secciones/{archivo}.svg", svg(0, 68, cuerpo, titulo, dims=("100%", "68")))


# ── Datos rápidos (Sobre mí) ──────────────────────────────────────────────
DATOS = [
    ("birrete", "FORMACIÓN", "Ing. Electrónica", "TecNM · IT Oaxaca"),
    ("objetivo", "ENFOQUE", "Hardware + IA", "Integración HW / SW"),
    ("antena", "RESIDENCIA", "SDR cognitiva", "Señales + CNN 1D"),
    ("pin", "BASE", "Oaxaca", "México"),
]


def tarjeta_dato(x: float, y: float, w: float, dato: tuple[str, str, str, str]) -> str:
    ic, etq, valor, sub = dato
    return f"""
  <g transform="translate({x} {y})">
    <rect x="1" y="1" width="{w - 2}" height="110" rx="14" fill="{PANEL}" stroke="{EDGE}" stroke-width="1.5"/>
    <rect x="18" y="35" width="42" height="42" rx="11" fill="{PANEL_HI}" stroke="{COPPER}" stroke-opacity=".55"/>
    {icono(ic, 27, 44, COPPER_HI, 1.0, 1.7)}
    <text class="mono" x="74" y="40" font-size="10.5" fill="{COPPER}" letter-spacing="2">{t(etq)}</text>
    <text class="sans" x="74" y="64" font-size="15.5" font-weight="700" fill="{SILK}">{t(valor)}</text>
    <text class="sans" x="74" y="85" font-size="12.5" fill="{MUTED}">{t(sub)}</text>
    <circle cx="{w - 18}" cy="18" r="3" fill="{MINT}" opacity=".8"/>
  </g>"""


def datos() -> None:
    etiqueta = "Formación: Ingeniería Electrónica, TecNM IT Oaxaca · Enfoque: hardware e IA · Residencia: SDR cognitiva · Base: Oaxaca, México"
    w = 235
    cuerpo = defs_comunes() + "".join(tarjeta_dato(i * (w + 20), 0, w, d) for i, d in enumerate(DATOS))
    guardar("sobre-mi/datos.svg", svg(1000, 112, cuerpo, etiqueta))
    w = 240
    cuerpo = defs_comunes() + "".join(
        tarjeta_dato((i % 2) * (w + 16), (i // 2) * 126, w, d) for i, d in enumerate(DATOS))
    guardar("sobre-mi/datos-movil.svg", svg(496, 238, cuerpo, etiqueta))


# ── Áreas técnicas ────────────────────────────────────────────────────────
AREAS = [
    ("software", "#6fe0b4", "0x01 · SW", "Software Development",
     "Lógica, herramientas y servicios que conectan el hardware con el usuario.",
     ["Python", "C/C++", "JavaScript", "Node.js", "Git", "GitHub"]),
    ("embebidos", "#f0a35e", "0x02 · MCU", "Embedded Systems",
     "Firmware y control de periféricos en microcontroladores y SBC.",
     ["ESP32", "Raspberry Pi", "AVR", "Arduino", "Periféricos"]),
    ("ia", "#b49cff", "0x03 · AI", "Artificial Intelligence",
     "Entrenamiento de modelos e inferencia integrada en sistemas reales.",
     ["PyTorch", "CNN 1D", "ONNX Runtime", "Entrenamiento", "Inferencia"]),
    ("senales", "#62c6ff", "0x04 · RF", "Signal Processing & RF",
     "Procesamiento digital de señales y comunicación inalámbrica.",
     ["GNU Radio", "SDR", "HackRF One", "LoRa", "Wi-Fi", "DSP"]),
    ("plc", "#ff8b6b", "0x05 · PLC", "Industrial Automation",
     "Programación de PLC y lógica de control para procesos industriales.",
     ["PLC", "Allen-Bradley", "Siemens", "Ladder", "Control"]),
    ("cad", "#c6e46a", "0x06 · CAD", "CAD & 3D Printing",
     "Carcasas, componentes y prototipos funcionales impresos en 3D.",
     ["Fusion 360", "Prototipado", "Carcasas", "Fabricación aditiva"]),
]


def tarjeta_area(x: float, y: float, w: float, area, k: float = 1.0, alto: float | None = None) -> tuple[str, float]:
    ic, color, codigo, titulo, desc, techs = area
    pad = 20
    lineas = partir(desc, int((w - 2 * pad) / (13 * k * 0.52)))
    desc_svg = "".join(
        f'<text class="sans" x="{pad}" y="{100 * k + i * 18 * k:.1f}" font-size="{13 * k:.1f}" fill="{MUTED}">{t(l)}</text>'
        for i, l in enumerate(lineas))
    y_chips = 100 * k + (len(lineas) - 1) * 18 * k + 20 * k
    chips_svg, y_fin = chips(pad, y_chips, techs, w - 2 * pad, tam=11.5 * k, alto=22 * k,
                             color_borde=color + "55", color_texto=SILK, relleno=color + "14")
    h = alto or (y_fin + pad)
    s = f"""
  <g transform="translate({x} {y})">
    <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="{PANEL}" stroke="{EDGE}" stroke-width="1.5"/>
    <path d="M18 1.6h{w * 0.32:.0f}" stroke="{color}" stroke-width="3" stroke-linecap="round"/>
    <rect x="{pad}" y="{20 * k:.1f}" width="{46 * k:.1f}" height="{46 * k:.1f}" rx="{12 * k:.1f}" fill="{color}" fill-opacity=".12" stroke="{color}" stroke-opacity=".5"/>
    {icono(ic, pad + 11 * k, 31 * k, color, k, 1.8)}
    <text class="mono" x="{pad + 60 * k:.1f}" y="{38 * k:.1f}" font-size="{11 * k:.1f}" fill="{color}" letter-spacing="1.5">{t(codigo)}</text>
    <text class="sans" x="{pad + 60 * k:.1f}" y="{60 * k:.1f}" font-size="{16.5 * k:.1f}" font-weight="700" fill="{SILK}">{t(titulo)}</text>
    <circle cx="{w - 22}" cy="{24 * k:.1f}" r="3.2" fill="{color}"/>
    <circle cx="{w - 22}" cy="{24 * k:.1f}" r="7" fill="{color}" opacity=".18"/>
    {desc_svg}
    {chips_svg}
  </g>"""
    return s, h


def areas() -> None:
    etiqueta = "Áreas técnicas: " + "; ".join(f"{a[3]} ({', '.join(a[5])})" for a in AREAS)
    w, gx, gy = 316, 26, 24
    alturas = [tarjeta_area(0, 0, w, a)[1] for a in AREAS]
    filas = [max(alturas[0:3]), max(alturas[3:6])]
    partes = []
    for i, a in enumerate(AREAS):
        fila, col = divmod(i, 3)
        partes.append(tarjeta_area(col * (w + gx), sum(filas[:fila]) + fila * gy, w, a, alto=filas[fila])[0])
    guardar("areas/areas.svg", svg(1000, sum(filas) + gy, defs_comunes() + "".join(partes), etiqueta))

    y, partes = 0.0, []
    for a in AREAS:
        s, h = tarjeta_area(0, y, 500, a, k=1.12)
        partes.append(s)
        y += h + 18
    guardar("areas/areas-movil.svg", svg(500, y - 18, defs_comunes() + "".join(partes), etiqueta))


# ── Proyectos ─────────────────────────────────────────────────────────────
def media_sdr(w: float, h: float, uid: str) -> str:
    """Osciloscopio + cadena de procesamiento del detector ONNX (dibujado)."""
    sx, sy, sw, sh = 18, 34, w - 36, h * 0.5
    lineas_grid = "".join(
        f'<line x1="{sx + i * sw / 10:.1f}" y1="{sy}" x2="{sx + i * sw / 10:.1f}" y2="{sy + sh:.1f}"/>' for i in range(1, 10))
    lineas_grid += "".join(
        f'<line x1="{sx}" y1="{sy + j * sh / 6:.1f}" x2="{sx + sw}" y2="{sy + j * sh / 6:.1f}"/>' for j in range(1, 6))
    pts_ruido, pts_limpia = [], []
    n = 220
    for i in range(n + 1):
        u = i / n
        base = math.sin(u * math.pi * 2 * 3.2 + 0.785)
        ruido = 0.16 * math.sin(u * 211) + 0.11 * math.sin(u * 377 + 1.3) + 0.07 * math.sin(u * 613 + 0.4)
        px = sx + u * sw
        pts_ruido.append(f"{px:.1f},{sy + sh / 2 - (base + ruido) * sh * 0.36:.1f}")
        pts_limpia.append(f"{px:.1f},{sy + sh / 2 - base * sh * 0.36:.1f}")
    bloques = [("Señal", "seno + ruido"), ("Vector", "1024 muestras"), ("CNN 1D", "ONNX Runtime"), ("Salida", "clase + params")]
    by = sy + sh + 22
    bh = h - by - 18
    bw = (w - 36 - 3 * 16) / 4
    b_svg = []
    for i, (a, b) in enumerate(bloques):
        bx = 18 + i * (bw + 16)
        destacado = i == 2
        b_svg.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="8" '
            f'fill="{"#2a1f12" if destacado else "#0f201c"}" stroke="{COPPER if destacado else EDGE}" stroke-width="1.4"/>'
            f'<text class="mono" x="{bx + bw / 2:.1f}" y="{by + bh / 2 - 3:.1f}" font-size="11.5" font-weight="700" '
            f'fill="{COPPER_HI if destacado else SILK}" text-anchor="middle">{t(a)}</text>'
            f'<text class="mono" x="{bx + bw / 2:.1f}" y="{by + bh / 2 + 13:.1f}" font-size="9.5" fill="{MUTED}" '
            f'text-anchor="middle">{t(b)}</text>')
        if i < 3:
            ax = bx + bw + 2
            b_svg.append(f'<path d="M{ax:.1f} {by + bh / 2:.1f}h10m-4-4 4 4-4 4" fill="none" stroke="{MINT}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
    return f"""
    <rect width="{w}" height="{h}" fill="#0a0e13"/>
    <rect x="{sx}" y="{sy}" width="{sw}" height="{sh:.1f}" rx="6" fill="#070a0e" stroke="{EDGE}"/>
    <g stroke="{GRID}" stroke-width="1">{lineas_grid}</g>
    <line x1="{sx}" y1="{sy + sh / 2:.1f}" x2="{sx + sw}" y2="{sy + sh / 2:.1f}" stroke="#2a3540" stroke-width="1.2"/>
    <polyline points="{' '.join(pts_ruido)}" fill="none" stroke="{MINT}" stroke-opacity=".45" stroke-width="1.3"/>
    <polyline points="{' '.join(pts_limpia)}" fill="none" stroke="{COPPER_HI}" stroke-width="2" stroke-dasharray="5 4"/>
    <rect class="barrido" style="--d:{sw - 3:.0f}px" x="{sx}" y="{sy}" width="3" height="{sh:.1f}" fill="{MINT}" opacity=".35"/>
    <circle cx="26" cy="18" r="4" fill="#ff6b5b"/><circle cx="40" cy="18" r="4" fill="{LED}"/><circle cx="54" cy="18" r="4" fill="{MINT}"/>
    <text class="mono" x="{w - 18}" y="22" font-size="10" fill="{DIM}" text-anchor="end">detector_onnx.grc</text>
    <rect x="{sx + 4}" y="{sy + 5}" width="{ancho_mono('x[n] = A·sin(2πfn + φ) + ruido', 10) + 12:.0f}" height="18" rx="4" fill="#070a0e" fill-opacity=".85"/>
    <text class="mono" x="{sx + 10}" y="{sy + 18}" font-size="10" fill="{MUTED}">x[n] = A·sin(2πfn + φ) + ruido</text>
    <text class="mono" x="{sx + sw - 10}" y="{sy + sh - 10:.1f}" font-size="9.5" fill="{DIM}" text-anchor="end">8 kS/s</text>
    {''.join(b_svg)}"""


def media_imagen(w: float, h: float, ruta: str, fondo: str, extra: str = "") -> str:
    return f"""
    <rect width="{w}" height="{h}" fill="{fondo}"/>
    <image x="0" y="0" width="{w}" height="{h}" preserveAspectRatio="xMidYMid meet" href="{imagen_b64(ruta)}"/>
    {extra}"""


def media_terralink(w: float, h: float) -> str:
    """Logo blanco de TerraLink sobre la placa, con ondas de radio de fondo."""
    logo = imagen_b64("proyectos/terralink-logo-blanco.png", 760)
    lw = w - 64
    lh = lw * 275 / 1024
    lx, ly = 32, (h - lh) / 2 - 8
    cx, cy = lx + lw * 0.085, ly + lh * 0.42   # centro aproximado del isotipo
    ondas = "".join(
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="none" stroke="#2f8cff" stroke-opacity="{op}" stroke-width="1.5"/>'
        for r, op in [(70, .35), (120, .22), (175, .14), (235, .08)])
    return f"""
    <rect width="{w}" height="{h}" fill="#08141a"/>
    <rect width="{w}" height="{h}" fill="url(#puntos)" opacity=".8"/>
    <circle cx="{cx:.1f}" cy="{cy:.1f}" r="150" fill="#1f6fff" opacity=".10"/>
    {ondas}
    <image x="{lx}" y="{ly:.1f}" width="{lw}" height="{lh:.1f}" href="{logo}"/>
    <text class="mono" x="{w / 2}" y="{h - 24}" font-size="10.5" fill="{MUTED}" text-anchor="middle" letter-spacing="2">LoRa · GPS · SIN INTERNET</text>"""


PROYECTOS = [
    dict(archivo="sdr", num="01", etiqueta="RESIDENCIA PROFESIONAL", titulo="Cognitive SDR & AI",
         desc="Arquitectura SDR cognitiva que integra modelos de inteligencia artificial en la cadena de "
              "procesamiento de señales: una CNN 1D exportada a ONNX clasifica la señal y estima sus parámetros dentro de GNU Radio.",
         techs=["Python", "ONNX", "GNU Radio", "PyTorch"], cta="Ver repositorio",
         media=lambda w, h: media_sdr(w, h, "sdr")),
    dict(archivo="terralink", num="02", etiqueta="INNOVATEC · SISTEMAS EMBEBIDOS", titulo="TerraLink",
         desc="Sistema de rastreo GPS mediante comunicación LoRa, diseñado para operar sin dependencia de "
              "internet.",
         techs=["ESP32-S3", "LoRa", "GPS", "C++"], cta="Ver el visor de rastreo",
         media=media_terralink),
    dict(archivo="enriquetics", num="3D", extra=True, etiqueta="DISEÑO Y PROTOTIPADO", titulo="Enriquetics 3D",
         desc="Diseño de componentes, carcasas para dispositivos electrónicos y prototipos funcionales "
              "mediante fabricación aditiva: del modelo en CAD a la pieza impresa.",
         techs=["Fusion 360", "CAD", "Impresión 3D"], cta=None,
         media=lambda w, h: media_imagen(w, h, "proyectos/terralink-carcasa.png", "#172725")),
]


def cta_boton(x: float, y: float, texto: str, k: float = 1.0) -> str:
    tam = 13 * k
    w = ancho_sans(texto, tam, True) + 50 * k
    h = 36 * k
    return (f'<rect x="{x}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h / 2:.1f}" fill="url(#cobre)"/>'
            f'<text class="sans" x="{x + 18 * k:.1f}" y="{y + h / 2 + tam * 0.36:.1f}" font-size="{tam:.1f}" font-weight="700" fill="#2b1706">{t(texto)}</text>'
            f'<path d="M{x + w - 26 * k:.1f} {y + h / 2:.1f}h{10 * k:.1f}m-{4 * k:.1f}-{4 * k:.1f} {4 * k:.1f} {4 * k:.1f}-{4 * k:.1f} {4 * k:.1f}" '
            f'fill="none" stroke="#2b1706" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')


def contenido_proyecto(p: dict, x0: float, y0: float, ancho: float, k: float) -> tuple[str, float]:
    if p.get("extra"):
        pw, ph = 64 * k, 20 * k
        py = y0 - 14.5 * k
        ceja = (f'<rect x="{x0}" y="{py:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="{ph / 2:.1f}" fill="url(#cobre)"/>'
                f'<text class="mono" x="{x0 + pw / 2:.1f}" y="{py + ph * 0.72:.1f}" font-size="{10.5 * k:.1f}" font-weight="700" fill="#2b1706" text-anchor="middle" letter-spacing="1.5">EXTRA</text>'
                f'<text class="mono" x="{x0 + pw + 10 * k:.1f}" y="{y0:.1f}" font-size="{11.5 * k:.1f}" fill="{COPPER}" letter-spacing="2">{t(p["etiqueta"])}</text>')
    else:
        ceja = f'<text class="mono" x="{x0}" y="{y0:.1f}" font-size="{11.5 * k:.1f}" fill="{COPPER}" letter-spacing="2">PROYECTO {p["num"]} · {t(p["etiqueta"])}</text>'
    s = [ceja,
         f'<text class="sans" x="{x0 - 1}" y="{y0 + 42 * k:.1f}" font-size="{30 * k:.1f}" font-weight="700" fill="{SILK}">{t(p["titulo"])}</text>']
    y = y0 + 76 * k
    for linea in partir(p["desc"], int(ancho / (15 * k * 0.5))):
        s.append(f'<text class="sans" x="{x0}" y="{y:.1f}" font-size="{15 * k:.1f}" fill="{MUTED}">{t(linea)}</text>')
        y += 22 * k
    ch, y = chips(x0, y + 4 * k, p["techs"], ancho, tam=12 * k, alto=24 * k, color_borde=COPPER + "66",
                  color_texto=COPPER_HI, relleno="#2a1f1255")
    s.append(ch)
    if p["cta"]:
        s.append(cta_boton(x0, y + 22 * k, p["cta"], k))
        y += 22 * k + 36 * k
    return "".join(s), y


def proyectos() -> None:
    for p in PROYECTOS:
        etiqueta = f'{p["titulo"]} — {p["desc"]} Tecnologías: {", ".join(p["techs"])}.'
        # Escritorio: media a la izquierda
        mw, mh = 420, 300
        contenido, y_fin = contenido_proyecto(p, 474, 66, 490, 1.0)
        h = max(mh + 32, y_fin + 34)
        cuerpo = f"""{defs_comunes()}
  <clipPath id="recorte"><rect x="16" y="16" width="{mw}" height="{h - 32}" rx="12"/></clipPath>
  <rect x="1" y="1" width="998" height="{h - 2}" rx="20" fill="{PANEL}" stroke="{EDGE}" stroke-width="1.5"/>
  <g clip-path="url(#recorte)"><g transform="translate(16 {16 + (h - 32 - mh) / 2:.1f})">{p["media"](mw, mh)}</g></g>
  <rect x="16" y="16" width="{mw}" height="{h - 32}" rx="12" fill="none" stroke="{EDGE}"/>
  <text class="mono" x="972" y="{h - 26}" font-size="64" font-weight="700" fill="{EDGE}" text-anchor="end" opacity=".55">{p["num"]}</text>
  {contenido}"""
        guardar(f"proyectos/tarjeta-{p['archivo']}.svg", svg(1000, h, cuerpo, etiqueta, MOVIMIENTO))

        # Móvil: media arriba
        mw, mh = 468, 300
        contenido, y_fin = contenido_proyecto(p, 30, mh + 16 + 48, 440, 1.12)
        h = y_fin + 30
        cuerpo = f"""{defs_comunes()}
  <clipPath id="recorte"><rect x="16" y="16" width="{mw}" height="{mh}" rx="12"/></clipPath>
  <rect x="1" y="1" width="498" height="{h - 2}" rx="20" fill="{PANEL}" stroke="{EDGE}" stroke-width="1.5"/>
  <g clip-path="url(#recorte)"><g transform="translate(16 16)">{p["media"](mw, mh)}</g></g>
  <rect x="16" y="16" width="{mw}" height="{mh}" rx="12" fill="none" stroke="{EDGE}"/>
  <text class="mono" x="472" y="{h - 22}" font-size="56" font-weight="700" fill="{EDGE}" text-anchor="end" opacity=".55">{p["num"]}</text>
  {contenido}"""
        guardar(f"proyectos/tarjeta-{p['archivo']}-movil.svg", svg(500, h, cuerpo, etiqueta, MOVIMIENTO))


# ── Contacto ──────────────────────────────────────────────────────────────
def contacto() -> None:
    botones = [("x", "X · TWITTER", "@enrique_tics"),
               ("linkedin", "LINKEDIN", "Ángel E. Pérez"),
               ("instagram", "INSTAGRAM", "@enrique_tics")]
    for ic, etq, valor in botones:
        cuerpo = f"""{defs_comunes()}
  <rect x="1" y="1" width="238" height="58" rx="29" fill="{PANEL}" stroke="{EDGE}" stroke-width="1.5"/>
  <circle cx="30" cy="30" r="20" fill="url(#cobre)"/>
  {icono(ic, 20, 20, "#2b1706", 20 / 24, 2.0)}
  <text class="mono" x="62" y="25" font-size="10" fill="{COPPER}" letter-spacing="1.8">{t(etq)}</text>
  <text class="sans" x="62" y="44" font-size="15" font-weight="700" fill="{SILK}">{t(valor)}</text>
  <path d="M206 36l10-10m-7 0h7v7" fill="none" stroke="{MUTED}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>"""
        guardar(f"contacto/{ic}.svg", svg(240, 60, cuerpo, f"{etq.title()}: {valor}"))


def pie() -> None:
    cuerpo = f"""{defs_comunes()}
  <line x1="3%" y1="34" x2="97%" y2="34" stroke="{COPPER}" stroke-width="2" opacity=".45"/>
  <line class="pulso" x1="3%" y1="34" x2="97%" y2="34" stroke="{MINT}" stroke-width="2.6" stroke-linecap="round" stroke-dasharray="26 614"/>
  <circle cx="3%" cy="34" r="4.5" fill="{BG}" stroke="{COPPER}" stroke-width="2"/>
  <circle cx="97%" cy="34" r="4.5" fill="{BG}" stroke="{COPPER}" stroke-width="2"/>
  <svg x="50%" y="0" overflow="visible">
    <rect x="-128" y="16" width="256" height="36" rx="18" fill="{PANEL}" stroke="{EDGE}" stroke-width="1.5"/>
    <circle cx="-106" cy="34" r="4" fill="{LED}" class="led"/>
    <text class="mono" x="8" y="38.5" font-size="12" fill="{SILK}" text-anchor="middle" letter-spacing="1">Hecho en Oaxaca, México</text>
    <text class="mono" x="0" y="80" font-size="10.5" fill="{DIM}" text-anchor="middle" letter-spacing="2">EPP · REV 2026 · HW + SW + IA</text>
  </svg>"""
    guardar("pie.svg", svg(0, 96, cuerpo, "Hecho en Oaxaca, México", MOVIMIENTO, dims=("100%", "96")))


def main() -> None:
    print("Generando recursos SVG…")
    encabezado()
    generar_hero_avr(ASSETS)
    seccion("sobre-mi", "01", "Sobre mí", "WHOAMI")
    seccion("areas", "02", "Áreas técnicas", "STACK")
    seccion("proyectos", "03", "Proyectos destacados", "BUILD")
    seccion("contacto", "04", "Contacto", "I/O")
    datos()
    areas()
    proyectos()
    contacto()
    pie()


if __name__ == "__main__":
    main()
