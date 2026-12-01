"""Genera todos los SVG del README de perfil sin marcos exteriores (fondo transparente).

Todos los gráficos flotan directamente sobre el lienzo nativo de GitHub, con
soporte automático para tema oscuro y tema claro (prefers-color-scheme).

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
COPPER = "#d9954f"
COPPER_HI = "#f3bd7a"
TIN = "#c9b48a"
SILK = "#eef4ef"
MUTED = "#9ca8b4"
DIM = "#63707d"
MINT = "#6fe0b4"
LED = "#ffb347"

SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
MONO = "'JetBrains Mono', 'Cascadia Code', Consolas, 'SFMono-Regular', Menlo, monospace"

ESTILO_BASE = f"""
    .sans {{ font-family: {SANS}; }}
    .mono {{ font-family: {MONO}; }}
    .t-silk {{ fill: {SILK}; }}
    .t-muted {{ fill: {MUTED}; }}
    .t-dim {{ fill: {DIM}; }}
    .t-cop {{ fill: {COPPER}; }}
    .t-cophi {{ fill: {COPPER_HI}; }}
    .t-mint {{ fill: url(#menta); }}
    .via-hole {{ fill: #0d1117; }}
    .hairline {{ stroke: #8b949e; stroke-opacity: .18; }}
    .marca-agua {{ fill: #8b949e; opacity: .09; }}
    .chip-cop {{ fill: {COPPER}; fill-opacity: .10; stroke: {COPPER}; stroke-opacity: .38; }}
    .nodo-base {{ fill: #8b949e; fill-opacity: .07; stroke: #8b949e; stroke-opacity: .24; }}
    .nodo-hi {{ fill: {COPPER}; fill-opacity: .14; stroke: {COPPER}; stroke-opacity: .75; }}
    .only-dark {{ opacity: 1; }}
    .only-light {{ opacity: 0; }}
    @media (prefers-color-scheme: light) {{
      .t-silk {{ fill: #1f2328; }}
      .t-muted {{ fill: #57606a; }}
      .t-dim {{ fill: #6e7781; }}
      .t-cop {{ fill: #a65c18; }}
      .t-cophi {{ fill: #9a5210; }}
      .t-mint {{ fill: #147a58; }}
      .via-hole {{ fill: #ffffff; }}
      .hairline {{ stroke: #1f2328; stroke-opacity: .12; }}
      .marca-agua {{ fill: #1f2328; opacity: .06; }}
      .chip-cop {{ fill: #a65c18; fill-opacity: .08; stroke: #a65c18; stroke-opacity: .32; }}
      .nodo-base {{ fill: #1f2328; fill-opacity: .04; stroke: #1f2328; stroke-opacity: .18; }}
      .nodo-hi {{ fill: #d9954f; fill-opacity: .16; stroke: #a65c18; stroke-opacity: .75; }}
      .only-dark {{ opacity: 0; }}
      .only-light {{ opacity: 1; }}
    }}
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
    "x": None,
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


def chips_color(x: float, y: float, etiquetas: list[str], max_ancho: float, color: str | None = None,
                tam: float = 11.5, alto: float = 22, sep: float = 6) -> tuple[str, float]:
    """Dibuja etiquetas sutiles sin cajas pesadas. Devuelve (svg, y_final)."""
    partes, cx, cy = [], x, y
    for e in etiquetas:
        w = ancho_mono(e, tam) + 18
        if cx + w > x + max_ancho and cx > x:
            cx, cy = x, cy + alto + 7
        if color:
            rect_attr = f'fill="{color}" fill-opacity=".10" stroke="{color}" stroke-opacity=".34"'
            txt_cls = "mono t-silk"
        else:
            rect_attr = 'class="chip-cop"'
            txt_cls = "mono t-cophi"
        partes.append(
            f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{w:.1f}" height="{alto}" rx="{alto / 2}" {rect_attr}/>'
            f'<text class="{txt_cls}" x="{cx + w / 2:.1f}" y="{cy + alto / 2 + tam * 0.36:.1f}" '
            f'font-size="{tam}" text-anchor="middle">{t(e)}</text>')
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


def via(cx: float, cy: float, r: float = 4.2) -> str:
    return f'<circle class="via-hole" cx="{cx}" cy="{cy}" r="{r}" stroke="{COPPER}" stroke-width="2"/>'


# ── Circuito del encabezado (sin marco exterior) ──────────────────────────
def circuito() -> str:
    p = []
    pista = f'fill="none" stroke="{COPPER}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" opacity=".82"'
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
    p.append(f'<rect x="896" y="216" width="26" height="12" rx="2" fill="#182022" stroke="{TIN}" stroke-width="1.2"/>')
    p.append(f'<path d="M922 224h18" {pista}/>')
    p.append(f'<circle cx="952" cy="224" r="26" fill="url(#brillo)" class="led"/>')
    p.append(f'<rect x="942" y="217" width="20" height="14" rx="3" fill="#3a2a12" stroke="{TIN}" stroke-width="1.2"/>')
    p.append(f'<rect x="946" y="220" width="12" height="8" rx="2" fill="{LED}" class="led"/>')
    p.append('<text class="mono t-dim" x="909" y="208" font-size="10" text-anchor="middle">R1</text>')
    p.append('<text class="mono t-dim" x="952" y="208" font-size="10" text-anchor="middle">D1</text>')
    for x in xs:
        p.append(f'<rect x="{x - 3}" y="71" width="6" height="10" rx="1" fill="{TIN}"/>')
        p.append(f'<rect x="{x - 3}" y="199" width="6" height="10" rx="1" fill="{TIN}"/>')
    for y in ys:
        p.append(f'<rect x="741" y="{y - 3}" width="10" height="6" rx="1" fill="{TIN}"/>')
        p.append(f'<rect x="869" y="{y - 3}" width="10" height="6" rx="1" fill="{TIN}"/>')
    p.append('<rect x="750" y="80" width="120" height="120" rx="9" fill="#171e22" stroke="#36424a" stroke-width="1.5"/>')
    p.append('<circle cx="764" cy="94" r="3.5" fill="#36424a"/>')
    p.append(f'<text class="sans" x="810" y="138" font-size="22" font-weight="700" fill="{SILK}" text-anchor="middle" letter-spacing="1">EPP</text>')
    p.append(f'<text class="mono" x="810" y="158" font-size="10.5" fill="{MUTED}" text-anchor="middle" letter-spacing="1.5">HW·SW·IA</text>')
    pulso = f'fill="none" stroke="{MINT}" stroke-width="2.6" stroke-linecap="round" stroke-dasharray="16 624"'
    p.append(f'<path class="pulso" d="M585 44h183l10 10v18" {pulso}/>')
    p.append(f'<path class="pulso b" d="M610 140h132" {pulso}/>')
    p.append(f'<path class="pulso c" d="M858 208v6l10 10h30" {pulso}/>')
    return "\n  ".join(p)


def encabezado() -> None:
    etiqueta = ("Ángel Enrique Pérez Pérez · Electronics Engineering & Software Development · "
                "Bridging hardware, software and intelligence. · Oaxaca, México")
    cuerpo = f"""{defs_comunes()}
  <g transform="translate(10 -12)">{circuito()}</g>
  <text class="mono t-cop" x="14" y="48" font-size="12.5" letter-spacing="3">▸ ELECTRONICS ENGINEERING · SOFTWARE DEV</text>
  <text class="sans t-silk" x="12" y="108" font-size="54" font-weight="700">Ángel Enrique</text>
  <text class="sans t-mint" x="12" y="164" font-size="54" font-weight="700">Pérez Pérez</text>
  <text class="sans t-muted" x="14" y="198" font-size="17.5" font-style="italic">Bridging hardware, software and intelligence.</text>
  <circle cx="20" cy="226" r="4" fill="{MINT}"/>
  <text class="mono t-muted" x="32" y="230" font-size="12.5">Oaxaca, México   ·   TecNM · IT Oaxaca</text>
  <line class="hairline" x1="12" y1="254" x2="988" y2="254"/>"""
    guardar("encabezado.svg", svg(1000, 260, cuerpo, etiqueta, MOVIMIENTO))

    cuerpo_m = f"""{defs_comunes()}
  <g transform="translate(-112 -8) scale(.64)">
  {circuito()}
  </g>
  <text class="mono t-dim" x="16" y="46" font-size="11" letter-spacing="2">EPP-2026</text>
  <text class="mono t-dim" x="16" y="64" font-size="11" letter-spacing="2">REV A</text>
  <text class="mono t-cop" x="16" y="192" font-size="12" letter-spacing="2">▸ ELECTRONICS ENG · SOFTWARE DEV</text>
  <text class="sans t-silk" x="14" y="242" font-size="46" font-weight="700">Ángel Enrique</text>
  <text class="sans t-mint" x="14" y="290" font-size="46" font-weight="700">Pérez Pérez</text>
  <text class="sans t-muted" x="16" y="322" font-size="15.5" font-style="italic">Bridging hardware, software and intelligence.</text>
  <circle cx="22" cy="350" r="4" fill="{MINT}"/>
  <text class="mono t-muted" x="34" y="354" font-size="12.5">Oaxaca, México  ·  TecNM · IT Oaxaca</text>
  <line class="hairline" x1="14" y1="376" x2="486" y2="376"/>"""
    guardar("encabezado-movil.svg", svg(500, 382, cuerpo_m, etiqueta, MOVIMIENTO))


# ── Títulos de sección (abiertos, sin barra ni marco) ─────────────────────
def seccion(archivo: str, numero: str, titulo: str, red: str) -> None:
    fin_titulo = 54 + ancho_sans(titulo, 22, True)
    x1 = fin_titulo + 18
    cuerpo = f"""{defs_comunes()}
  <rect x="4" y="10" width="34" height="34" rx="8" fill="url(#cobre)"/>
  <text class="mono" x="21" y="32" font-size="13.5" font-weight="700" fill="#2b1706" text-anchor="middle">{numero}</text>
  <text class="sans t-silk" x="52" y="35" font-size="22" font-weight="700">{t(titulo)}</text>
  <line x1="{x1:.0f}" y1="27" x2="98.4%" y2="27" stroke="{COPPER}" stroke-width="1.8" opacity=".55"/>
  {via(x1, 27, 3.5)}
  <circle class="via-hole" cx="98.8%" cy="27" r="4.4" stroke="{COPPER}" stroke-width="2"/>
  <svg x="98.2%" y="0" overflow="visible">
    <text class="mono t-dim" x="-8" y="20" font-size="10" text-anchor="end" letter-spacing="1.5">{red}</text>
  </svg>"""
    guardar(f"secciones/{archivo}.svg", svg(0, 52, cuerpo, titulo, dims=("100%", "52")))


# ── Datos rápidos (franja limpia sin cajas) ───────────────────────────────
DATOS = [
    ("birrete", "FORMACIÓN", "Ing. Electrónica", "TecNM · IT Oaxaca"),
    ("objetivo", "ENFOQUE", "Hardware + IA", "Integración HW / SW"),
    ("antena", "RESIDENCIA", "SDR cognitiva", "Señales + CNN 1D"),
    ("pin", "BASE", "Oaxaca", "México"),
]


def item_dato(x: float, y: float, dato: tuple[str, str, str, str]) -> str:
    ic, etq, valor, sub = dato
    return f"""
  <g transform="translate({x} {y})">
    <line x1="0" y1="8" x2="0" y2="70" stroke="{COPPER}" stroke-width="2.5" stroke-linecap="round" opacity=".75"/>
    {icono(ic, 14, 14, COPPER, 0.95, 1.8)}
    <text class="mono t-cop" x="44" y="24" font-size="10.5" letter-spacing="2">{t(etq)}</text>
    <text class="sans t-silk" x="44" y="47" font-size="16" font-weight="700">{t(valor)}</text>
    <text class="sans t-muted" x="44" y="67" font-size="13">{t(sub)}</text>
  </g>"""


def datos() -> None:
    etiqueta = "Formación: Ingeniería Electrónica, TecNM IT Oaxaca · Enfoque: hardware e IA · Residencia: SDR cognitiva · Base: Oaxaca, México"
    cuerpo = defs_comunes() + "".join(item_dato(8 + i * 252, 4, d) for i, d in enumerate(DATOS))
    guardar("sobre-mi/datos.svg", svg(1000, 86, cuerpo, etiqueta))

    cuerpo_m = defs_comunes() + "".join(
        item_dato(8 + (i % 2) * 248, 4 + (i // 2) * 92, d) for i, d in enumerate(DATOS))
    guardar("sobre-mi/datos-movil.svg", svg(500, 182, cuerpo_m, etiqueta))


# ── Áreas técnicas (cuadrícula abierta sin marcos) ────────────────────────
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


def bloque_area(x: float, y: float, w: float, area, k: float = 1.0) -> tuple[str, float]:
    ic, color, codigo, titulo, desc, techs = area
    lineas = partir(desc, int((w - 12) / (13.2 * k * 0.52)))
    desc_svg = "".join(
        f'<text class="sans t-muted" x="4" y="{78 * k + i * 19 * k:.1f}" font-size="{13.2 * k:.1f}">{t(l)}</text>'
        for i, l in enumerate(lineas))
    y_chips = 78 * k + (len(lineas) - 1) * 19 * k + 18 * k
    ch_svg, y_fin = chips_color(4, y_chips, techs, w - 8, color=color, tam=11.5 * k, alto=22 * k)
    s = f"""
  <g transform="translate({x} {y})">
    <line x1="4" y1="4" x2="{46 * k:.0f}" y2="4" stroke="{color}" stroke-width="3" stroke-linecap="round"/>
    {icono(ic, 4, 18 * k, color, 1.05 * k, 1.85)}
    <text class="mono" x="{38 * k:.1f}" y="{29 * k:.1f}" font-size="{11 * k:.1f}" fill="{color}" letter-spacing="1.5">{t(codigo)}</text>
    <text class="sans t-silk" x="{38 * k:.1f}" y="{50 * k:.1f}" font-size="{17 * k:.1f}" font-weight="700">{t(titulo)}</text>
    {desc_svg}
    {ch_svg}
  </g>"""
    return s, y_fin + 8


def areas() -> None:
    etiqueta = "Áreas técnicas: " + "; ".join(f"{a[3]} ({', '.join(a[5])})" for a in AREAS)
    w, gx, gy = 308, 34, 34
    alturas = [bloque_area(0, 0, w, a)[1] for a in AREAS]
    filas = [max(alturas[0:3]), max(alturas[3:6])]
    partes = []
    for i, a in enumerate(AREAS):
        fila, col = divmod(i, 3)
        partes.append(bloque_area(4 + col * (w + gx), sum(filas[:fila]) + fila * gy, w, a)[0])
    y_div = filas[0] + gy / 2
    h_tot = sum(filas) + gy
    divisores = (
        f'<line class="hairline" x1="4" y1="{y_div:.1f}" x2="996" y2="{y_div:.1f}"/>'
        f'<line class="hairline" x1="{4 + w + gx / 2:.1f}" y1="8" x2="{4 + w + gx / 2:.1f}" y2="{h_tot - 8:.1f}"/>'
        f'<line class="hairline" x1="{4 + 2 * w + 1.5 * gx:.1f}" y1="8" x2="{4 + 2 * w + 1.5 * gx:.1f}" y2="{h_tot - 8:.1f}"/>'
    )
    guardar("areas/areas.svg", svg(1000, h_tot, defs_comunes() + divisores + "".join(partes), etiqueta))

    y, partes_m = 4.0, []
    for idx, a in enumerate(AREAS):
        s, h = bloque_area(8, y, 484, a, k=1.1)
        partes_m.append(s)
        y += h + 22
        if idx < len(AREAS) - 1:
            partes_m.append(f'<line class="hairline" x1="12" y1="{y - 11:.1f}" x2="488" y2="{y - 11:.1f}"/>')
    guardar("areas/areas-movil.svg", svg(500, y - 16, defs_comunes() + "".join(partes_m), etiqueta))


# ── Proyectos (abiertos, sin marcos ni fondos rectangulares) ──────────────
def media_sdr(w: float, h: float) -> str:
    """Osciloscopio abierto + cadena de procesamiento ONNX (sin caja exterior)."""
    sx, sy, sw, sh = 10, 24, w - 20, h * 0.54
    lineas_grid = "".join(
        f'<line x1="{sx + i * sw / 10:.1f}" y1="{sy}" x2="{sx + i * sw / 10:.1f}" y2="{sy + sh:.1f}"/>' for i in range(11))
    lineas_grid += "".join(
        f'<line x1="{sx}" y1="{sy + j * sh / 6:.1f}" x2="{sx + sw}" y2="{sy + j * sh / 6:.1f}"/>' for j in range(7))
    pts_ruido, pts_limpia = [], []
    n = 220
    for i in range(n + 1):
        u = i / n
        base = math.sin(u * math.pi * 2 * 3.2 + 0.785)
        ruido = 0.16 * math.sin(u * 211) + 0.11 * math.sin(u * 377 + 1.3) + 0.07 * math.sin(u * 613 + 0.4)
        px = sx + u * sw
        pts_ruido.append(f"{px:.1f},{sy + sh / 2 - (base + ruido) * sh * 0.37:.1f}")
        pts_limpia.append(f"{px:.1f},{sy + sh / 2 - base * sh * 0.37:.1f}")
    bloques = [("Señal", "seno + ruido"), ("Vector", "1024 muestras"), ("CNN 1D", "ONNX Runtime"), ("Salida", "clase + params")]
    by = sy + sh + 20
    bh = 52
    bw = (w - 20 - 3 * 14) / 4
    b_svg = []
    for i, (a, b) in enumerate(bloques):
        bx = 10 + i * (bw + 14)
        destacado = i == 2
        cls_r = "nodo-hi" if destacado else "nodo-base"
        cls_t = "mono t-cophi" if destacado else "mono t-silk"
        b_svg.append(
            f'<rect class="{cls_r}" x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh}" rx="8" stroke-width="1.3"/>'
            f'<text class="{cls_t}" x="{bx + bw / 2:.1f}" y="{by + 23:.1f}" font-size="11.5" font-weight="700" text-anchor="middle">{t(a)}</text>'
            f'<text class="mono t-muted" x="{bx + bw / 2:.1f}" y="{by + 39:.1f}" font-size="9.2" text-anchor="middle">{t(b)}</text>')
        if i < 3:
            ax = bx + bw + 2
            b_svg.append(f'<path d="M{ax:.1f} {by + bh / 2:.1f}h10m-3.5-3.5 3.5 3.5-3.5 3.5" fill="none" stroke="{MINT}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>')
    return f"""
    <text class="mono t-dim" x="{sx}" y="15" font-size="10">x[n] = A·sin(2πfn + φ) + ruido</text>
    <text class="mono t-dim" x="{sx + sw}" y="15" font-size="10" text-anchor="end">detector_onnx.grc · 8 kS/s</text>
    <g class="hairline" stroke-width="1">{lineas_grid}</g>
    <line x1="{sx}" y1="{sy + sh / 2:.1f}" x2="{sx + sw}" y2="{sy + sh / 2:.1f}" stroke="{MINT}" stroke-opacity=".28" stroke-width="1.2"/>
    <polyline points="{' '.join(pts_ruido)}" fill="none" stroke="{MINT}" stroke-opacity=".55" stroke-width="1.4"/>
    <polyline points="{' '.join(pts_limpia)}" fill="none" stroke="{COPPER}" stroke-width="2.1" stroke-dasharray="5 4"/>
    <rect class="barrido" style="--d:{sw - 3:.0f}px" x="{sx}" y="{sy}" width="2.5" height="{sh:.1f}" fill="{MINT}" opacity=".35"/>
    {''.join(b_svg)}"""


def media_terralink(w: float, h: float) -> str:
    """Logo de TerraLink sin fondo rectangular (blanco en oscuro, color en claro)."""
    logo_b = imagen_b64("proyectos/terralink-logo-blanco.png", 760)
    logo_c = imagen_b64("proyectos/terralink-logo-color.png", 760)
    lw = w - 36
    lh = lw * 275 / 1024
    lx, ly = 18, (h - lh) / 2 - 8
    ax, ay = lx + lw * 0.145, ly + lh * 0.18
    arcos = "".join(
        f'<path d="M{ax + r * 0.26:.1f} {ay - r * 0.96:.1f} A{r} {r} 0 0 1 {ax + r * 0.96:.1f} {ay + r * 0.28:.1f}" '
        f'fill="none" stroke="#2f8cff" stroke-opacity="{op}" stroke-width="1.6" stroke-linecap="round"/>'
        for r, op in [(28, .42), (46, .26), (66, .14)])
    return f"""
    <defs>
      <radialGradient id="aura-tl" cx=".38" cy=".46" r=".44">
        <stop offset="0" stop-color="#1f6fff" stop-opacity=".13"/>
        <stop offset="1" stop-color="#1f6fff" stop-opacity="0"/>
      </radialGradient>
    </defs>
    <rect width="{w}" height="{h}" fill="url(#aura-tl)"/>
    {arcos}
    <image class="only-dark" x="{lx}" y="{ly:.1f}" width="{lw}" height="{lh:.1f}" href="{logo_b}"/>
    <image class="only-light" x="{lx}" y="{ly:.1f}" width="{lw}" height="{lh:.1f}" href="{logo_c}"/>
    <text class="mono t-dim" x="{w / 2}" y="{h - 14}" font-size="10.5" text-anchor="middle" letter-spacing="2.2">LoRa · GPS · SIN INTERNET</text>"""


def media_enriquetics(w: float, h: float) -> str:
    """Render 3D de carcasa recortado en RGBA transparente sobre ejes CAD sutiles."""
    carcasa = imagen_b64("proyectos/carcasa-sin-fondo.png", 760)
    cx, cy = w / 2, h / 2 + 4
    iw = w - 44
    ih = iw * 383 / 528
    if ih > h - 28:
        ih = h - 28
        iw = ih * 528 / 383
    ix, iy = (w - iw) / 2, (h - ih) / 2 - 4
    return f"""
    <g class="hairline" stroke-dasharray="4 4">
      <line x1="18" y1="{cy:.1f}" x2="{w - 18}" y2="{cy:.1f}"/>
      <line x1="{cx:.1f}" y1="14" x2="{cx:.1f}" y2="{h - 22}"/>
    </g>
    <image x="{ix:.1f}" y="{iy:.1f}" width="{iw:.1f}" height="{ih:.1f}" href="{carcasa}"/>
    <text class="mono t-dim" x="{w / 2}" y="{h - 8}" font-size="10" text-anchor="middle" letter-spacing="1.8">CAD · ENSAMBLE EXPLOTADO</text>"""


PROYECTOS = [
    dict(archivo="sdr", num="01", etiqueta="RESIDENCIA PROFESIONAL", titulo="Cognitive SDR & AI",
         desc="Arquitectura SDR cognitiva que integra modelos de inteligencia artificial en la cadena de "
              "procesamiento de señales: una CNN 1D exportada a ONNX clasifica la señal y estima sus parámetros dentro de GNU Radio.",
         techs=["Python", "ONNX", "GNU Radio", "PyTorch"], cta="Ver repositorio",
         divisor=True, media=media_sdr),
    dict(archivo="terralink", num="02", etiqueta="INNOVATEC · SISTEMAS EMBEBIDOS", titulo="TerraLink",
         desc="Sistema de rastreo GPS mediante comunicación LoRa, diseñado para operar sin dependencia de "
              "internet.",
         techs=["ESP32-S3", "LoRa", "GPS", "C++"], cta="Ver el visor de rastreo",
         divisor=True, media=media_terralink),
    dict(archivo="enriquetics", num="3D", extra=True, etiqueta="DISEÑO Y PROTOTIPADO", titulo="Enriquetics 3D",
         desc="Diseño de componentes, carcasas para dispositivos electrónicos y prototipos funcionales "
              "mediante fabricación aditiva: del modelo en CAD a la pieza impresa.",
         techs=["Fusion 360", "CAD", "Impresión 3D"], cta=None,
         divisor=False, media=media_enriquetics),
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
                f'<text class="mono t-cop" x="{x0 + pw + 10 * k:.1f}" y="{y0:.1f}" font-size="{11.5 * k:.1f}" letter-spacing="2">{t(p["etiqueta"])}</text>')
    else:
        ceja = f'<text class="mono t-cop" x="{x0}" y="{y0:.1f}" font-size="{11.5 * k:.1f}" letter-spacing="2">PROYECTO {p["num"]} · {t(p["etiqueta"])}</text>'
    s = [ceja,
         f'<text class="sans t-silk" x="{x0 - 1}" y="{y0 + 42 * k:.1f}" font-size="{30 * k:.1f}" font-weight="700">{t(p["titulo"])}</text>']
    y = y0 + 76 * k
    for linea in partir(p["desc"], int(ancho / (15 * k * 0.5))):
        s.append(f'<text class="sans t-muted" x="{x0}" y="{y:.1f}" font-size="{15 * k:.1f}">{t(linea)}</text>')
        y += 22 * k
    ch, y = chips_color(x0, y + 6 * k, p["techs"], ancho, tam=12 * k, alto=24 * k)
    s.append(ch)
    if p["cta"]:
        s.append(cta_boton(x0, y + 20 * k, p["cta"], k))
        y += 20 * k + 36 * k
    return "".join(s), y


def proyectos() -> None:
    for p in PROYECTOS:
        etiqueta = f'{p["titulo"]} — {p["desc"]} Tecnologías: {", ".join(p["techs"])}.'
        mw, mh = 430, 276
        contenido, y_fin = contenido_proyecto(p, 472, 46, 514, 1.0)
        h = max(mh + 16, y_fin + 24)
        linea_inf = f'<line class="hairline" x1="8" y1="{h - 2:.1f}" x2="992" y2="{h - 2:.1f}"/>' if p["divisor"] else ""
        cuerpo = f"""{defs_comunes()}
  <g transform="translate(8 {(h - mh) / 2:.1f})">{p["media"](mw, mh)}</g>
  <text class="mono marca-agua" x="988" y="{h - 18:.1f}" font-size="68" font-weight="700" text-anchor="end">{p["num"]}</text>
  {contenido}
  {linea_inf}"""
        guardar(f"proyectos/tarjeta-{p['archivo']}.svg", svg(1000, h, cuerpo, etiqueta, MOVIMIENTO))

        mw, mh = 476, 268
        contenido_m, y_fin_m = contenido_proyecto(p, 14, mh + 42, 470, 1.1)
        h_m = y_fin_m + 24
        linea_inf_m = f'<line class="hairline" x1="12" y1="{h_m - 2:.1f}" x2="488" y2="{h_m - 2:.1f}"/>' if p["divisor"] else ""
        cuerpo_m = f"""{defs_comunes()}
  <g transform="translate(12 6)">{p["media"](mw, mh)}</g>
  <text class="mono marca-agua" x="486" y="{h_m - 16:.1f}" font-size="58" font-weight="700" text-anchor="end">{p["num"]}</text>
  {contenido_m}
  {linea_inf_m}"""
        guardar(f"proyectos/tarjeta-{p['archivo']}-movil.svg", svg(500, h_m, cuerpo_m, etiqueta, MOVIMIENTO))


# ── Contacto y pie (sin marcos) ───────────────────────────────────────────
def contacto() -> None:
    botones = [("x", "X · TWITTER", "@enrique_tics"),
               ("linkedin", "LINKEDIN", "Ángel E. Pérez"),
               ("instagram", "INSTAGRAM", "@enrique_tics")]
    for ic, etq, valor in botones:
        cuerpo = f"""{defs_comunes()}
  <circle cx="24" cy="27" r="19" fill="url(#cobre)"/>
  {icono(ic, 14.5, 17.5, "#2b1706", 19 / 24, 2.0)}
  <text class="mono t-cop" x="54" y="22" font-size="10" letter-spacing="1.8">{t(etq)}</text>
  <text class="sans t-silk" x="54" y="41" font-size="15" font-weight="700">{t(valor)}</text>
  <path d="M196 33l9-9m-6.5 0h6.5v6.5" fill="none" stroke="{COPPER}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" opacity=".8"/>"""
        guardar(f"contacto/{ic}.svg", svg(222, 54, cuerpo, f"{etq.title()}: {valor}"))


def pie() -> None:
    cuerpo = f"""{defs_comunes()}
  <line x1="2%" y1="28" x2="36%" y2="28" stroke="{COPPER}" stroke-width="1.8" opacity=".45"/>
  <line x1="64%" y1="28" x2="98%" y2="28" stroke="{COPPER}" stroke-width="1.8" opacity=".45"/>
  <line class="pulso" x1="2%" y1="28" x2="36%" y2="28" stroke="{MINT}" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="22 618"/>
  <line class="pulso b" x1="64%" y1="28" x2="98%" y2="28" stroke="{MINT}" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="22 618"/>
  <circle class="via-hole" cx="2%" cy="28" r="4.2" stroke="{COPPER}" stroke-width="2"/>
  <circle class="via-hole" cx="36%" cy="28" r="3.6" stroke="{COPPER}" stroke-width="1.8"/>
  <circle class="via-hole" cx="64%" cy="28" r="3.6" stroke="{COPPER}" stroke-width="1.8"/>
  <circle class="via-hole" cx="98%" cy="28" r="4.2" stroke="{COPPER}" stroke-width="2"/>
  <svg x="50%" y="0" overflow="visible">
    <circle cx="-94" cy="28" r="3.8" fill="{LED}" class="led"/>
    <text class="mono t-silk" x="6" y="32.5" font-size="12" text-anchor="middle" letter-spacing="1">Hecho en Oaxaca, México</text>
    <text class="mono t-dim" x="0" y="62" font-size="10.5" text-anchor="middle" letter-spacing="2">EPP · REV 2026 · HW + SW + IA</text>
  </svg>"""
    guardar("pie.svg", svg(0, 76, cuerpo, "Hecho en Oaxaca, México", MOVIMIENTO, dims=("100%", "76")))


def main() -> None:
    print("Generando recursos SVG sin marcos…")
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
