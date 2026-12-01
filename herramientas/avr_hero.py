"""Genera la animación principal AVR sin marcos exteriores (fondo transparente).

El código C (main.c con barra de ejecución paso a paso) flota directamente
sobre el lienzo nativo de GitHub junto a la PCB física Enriquetics con
ATmega328P, cristal de 16 MHz, LCD HD44780 16×2 y LED ámbar D1 / PB5.
"""
from __future__ import annotations

from pathlib import Path

# ── Paleta ────────────────────────────────────────────────────────────────
COPPER = "#d9954f"
COPPER_HI = "#f3bd7a"
TRACE_MASK = "#427868"
TRACE_PWR = "#366557"
TIN = "#d4c39a"
SILK = "#eef4ef"
MUTED = "#9ca8b4"
DIM = "#5f6b77"
MINT = "#6fe0b4"
LED = "#ffb347"

SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
MONO = "'JetBrains Mono', 'Cascadia Code', Consolas, 'SFMono-Regular', Menlo, monospace"

# ── Fuente matricial HD44780 5×8 ──────────────────────────────────────────
FONT_5X8: dict[str, list[str]] = {
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001", "00000"],
    "o": ["00000", "00000", "01110", "10001", "10001", "10001", "01110", "00000"],
    "l": ["01100", "00100", "00100", "00100", "00100", "00100", "01110", "00000"],
    "a": ["00000", "00000", "01110", "00001", "01111", "10001", "01111", "00000"],
    ",": ["00000", "00000", "00000", "00000", "00110", "00110", "00100", "01000"],
    "m": ["00000", "00000", "11010", "10101", "10101", "10001", "10001", "00000"],
    "u": ["00000", "00000", "10001", "10001", "10001", "10011", "01101", "00000"],
    "n": ["00000", "00000", "10110", "11001", "10001", "10001", "10001", "00000"],
    "d": ["00001", "00001", "01101", "10011", "10001", "10001", "01111", "00000"],
}

PITCH_PX = 3.8
DOT_SZ = 3.12
COL_PITCH = 24.5
LCD_X0 = 73.1
LCD_Y1 = 64.5
LCD_Y2 = 101.8


def glifo_path(ch: str, col: int, y0: float) -> str:
    filas = FONT_5X8.get(ch)
    if not filas:
        return ""
    x_base = LCD_X0 + col * COL_PITCH
    partes = []
    s = f"{DOT_SZ:.2f}"
    for r, fila in enumerate(filas):
        py = y0 + r * PITCH_PX
        for c, bit in enumerate(fila):
            if bit == "1":
                px = x_base + c * PITCH_PX
                partes.append(f"M{px:.2f} {py:.2f}h{s}v{s}h-{s}z")
    return "".join(partes)


def patron_celda_lcd() -> str:
    s = f"{DOT_SZ:.2f}"
    partes = []
    for r in range(8):
        py = r * PITCH_PX
        for c in range(5):
            px = c * PITCH_PX
            partes.append(f"M{px:.2f} {py:.2f}h{s}v{s}h-{s}z")
    return "".join(partes)


def cursor_path(col: int, y0: float) -> str:
    x_base = LCD_X0 + col * COL_PITCH
    py = y0 + 7 * PITCH_PX
    s = f"{DOT_SZ:.2f}"
    return "".join(f"M{x_base + c * PITCH_PX:.2f} {py:.2f}h{s}v{s}h-{s}z" for c in range(5))


def defs_avr() -> str:
    return f"""
  <defs>
    <pattern id="puntos-pcb" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="#214c3f"/>
    </pattern>
    <pattern id="celda-lcd" x="{LCD_X0}" y="{LCD_Y1}" width="{COL_PITCH}" height="{LCD_Y2 - LCD_Y1:.1f}" patternUnits="userSpaceOnUse">
      <path d="{patron_celda_lcd()}" fill="#4b5c38"/>
    </pattern>
    <linearGradient id="pcb-mask" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#1d4a3e"/>
      <stop offset=".45" stop-color="#14362d"/>
      <stop offset="1" stop-color="#0d241e"/>
    </linearGradient>
    <linearGradient id="lcd-bezel" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#495852"/>
      <stop offset=".12" stop-color="#222c28"/>
      <stop offset=".85" stop-color="#141c19"/>
      <stop offset="1" stop-color="#384640"/>
    </linearGradient>
    <linearGradient id="lcd-glass" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#b5c67b"/>
      <stop offset=".18" stop-color="#d0dc96"/>
      <stop offset=".84" stop-color="#dbe4a5"/>
      <stop offset="1" stop-color="#bccb83"/>
    </linearGradient>
    <linearGradient id="mcu-body" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#2c3633"/>
      <stop offset=".55" stop-color="#1e2624"/>
      <stop offset="1" stop-color="#141b19"/>
    </linearGradient>
    <linearGradient id="pin-metal" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#efe6ca"/>
      <stop offset=".45" stop-color="#a8b0a4"/>
      <stop offset="1" stop-color="#7c8a80"/>
    </linearGradient>
    <linearGradient id="xtal-can" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#e5e0cf"/>
      <stop offset=".5" stop-color="#b5beb4"/>
      <stop offset="1" stop-color="#859289"/>
    </linearGradient>
    <radialGradient id="led-aura">
      <stop offset="0" stop-color="#ffd57e" stop-opacity=".95"/>
      <stop offset=".32" stop-color="{LED}" stop-opacity=".48"/>
      <stop offset="1" stop-color="{LED}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="pwr-aura">
      <stop offset="0" stop-color="{MINT}" stop-opacity=".85"/>
      <stop offset="1" stop-color="{MINT}" stop-opacity="0"/>
    </radialGradient>
  </defs>"""


def css_avr() -> str:
    letras_hola = [c for c in "Hola, mundo" if c != " "]
    reglas_letras = []
    clases_letras = []
    for idx in range(len(letras_hola)):
        t0 = 15.0 + idx * 1.75
        t1 = t0 + 0.7
        reglas_letras.append(
            f"    @keyframes ch{idx} {{ 0%,{t0:.1f}%{{opacity:0}} {t1:.1f}%,94.5%{{opacity:1}} 96.5%,100%{{opacity:0}} }}")
        clases_letras.append(f"      .ch{idx} {{ animation: ch{idx} 10s linear infinite; }}")

    pasos_cursor = ["0%,8.5%{opacity:0;transform:translateX(0)}",
                    "9.5%,14.9%{opacity:1;transform:translateX(0)}"]
    cols_letras = [i for i, c in enumerate("Hola, mundo") if c != " "]
    for idx, col in enumerate(cols_letras):
        t_step = 15.2 + idx * 1.75
        sig_col = col + 1
        pasos_cursor.append(f"{t_step:.1f}%{{opacity:1;transform:translateX({sig_col * COL_PITCH:.1f}px)}}")
    for p in range(35, 93, 6):
        pasos_cursor.append(f"{p}%{{opacity:0;transform:translateX({11 * COL_PITCH:.1f}px)}}")
        pasos_cursor.append(f"{p + 3}%{{opacity:1;transform:translateX({11 * COL_PITCH:.1f}px)}}")
    pasos_cursor.append(f"95%,100%{{opacity:0;transform:translateX({11 * COL_PITCH:.1f}px)}}")

    return f"""
    .sans {{ font-family: {SANS}; }}
    .mono {{ font-family: {MONO}; }}
    .c-silk {{ fill: {SILK}; }}
    .c-muted {{ fill: {MUTED}; }}
    .c-dim {{ fill: {DIM}; }}
    .c-fn {{ fill: {MINT}; }}
    .c-str {{ fill: {COPPER_HI}; }}
    .c-reg {{ fill: #c6dcd5; }}
    .c-rule {{ stroke: #8b949e; stroke-opacity: .20; }}
    .pc-bg {{ fill: {MINT}; fill-opacity: .10; }}
    @media (prefers-color-scheme: light) {{
      .c-silk {{ fill: #1f2328; }}
      .c-muted {{ fill: #57606a; }}
      .c-dim {{ fill: #8c959f; }}
      .c-fn {{ fill: #147a58; }}
      .c-str {{ fill: #a85912; }}
      .c-reg {{ fill: #2b4c43; }}
      .pc-bg {{ fill: #147a58; fill-opacity: .09; }}
    }}
    @keyframes pc-move {{
      0%, 3.5%    {{ opacity: 0; transform: translateY(0px); }}
      4.5%, 12.4% {{ opacity: 1; transform: translateY(0px); }}
      13.4%,35.4% {{ opacity: 1; transform: translateY(31px); }}
      36.4%,43.0% {{ opacity: 1; transform: translateY(93px); }}
      44.0%,47.2% {{ opacity: 1; transform: translateY(155px); }}
      47.8%,53.4% {{ opacity: 1; transform: translateY(186px); }}
      54.0%,57.2% {{ opacity: 1; transform: translateY(155px); }}
      57.8%,63.4% {{ opacity: 1; transform: translateY(186px); }}
      64.0%,67.2% {{ opacity: 1; transform: translateY(155px); }}
      67.8%,73.4% {{ opacity: 1; transform: translateY(186px); }}
      74.0%,77.2% {{ opacity: 1; transform: translateY(155px); }}
      77.8%,83.4% {{ opacity: 1; transform: translateY(186px); }}
      84.0%,87.2% {{ opacity: 1; transform: translateY(155px); }}
      87.8%,94.2% {{ opacity: 1; transform: translateY(186px); }}
      96%, 100%   {{ opacity: 0; transform: translateY(186px); }}
    }}
    @keyframes lcd-on {{
      0%, 8% {{ opacity: 0; }}
      11.5%, 94.5% {{ opacity: 1; }}
      97%, 100% {{ opacity: 0; }}
    }}
    @keyframes pb5-hi {{
      0%, 43.8%   {{ opacity: 0; }}
      44.5%,53.5% {{ opacity: 1; }}
      54.3%,63.5% {{ opacity: 0; }}
      64.3%,73.5% {{ opacity: 1; }}
      74.3%,83.5% {{ opacity: 0; }}
      84.3%,94.2% {{ opacity: 1; }}
      95.5%,100%  {{ opacity: 0; }}
    }}
    @keyframes pb5-lo {{
      0%, 37%     {{ opacity: 0; }}
      39.5%,43.8% {{ opacity: 1; }}
      44.5%,53.5% {{ opacity: 0; }}
      54.3%,63.5% {{ opacity: 1; }}
      64.3%,73.5% {{ opacity: 0; }}
      74.3%,83.5% {{ opacity: 1; }}
      84.3%,100%  {{ opacity: 0; }}
    }}
    @keyframes bus-flow {{
      0%, 4%   {{ opacity: 0; stroke-dashoffset: 180; }}
      6%       {{ opacity: 1; }}
      34%      {{ opacity: 1; stroke-dashoffset: 0; }}
      37%,100% {{ opacity: 0; stroke-dashoffset: 0; }}
    }}
    @keyframes cursor-step {{ {' '.join(pasos_cursor)} }}
{chr(10).join(reglas_letras)}
    @media (prefers-reduced-motion: no-preference) {{
      .pc-bar   {{ animation: pc-move 10s ease-in-out infinite; }}
      .lcd-on   {{ animation: lcd-on 10s ease-out infinite; }}
      .pb5-hi   {{ animation: pb5-hi 10s ease-in-out infinite; }}
      .pb5-lo   {{ animation: pb5-lo 10s ease-in-out infinite; }}
      .bus-flow {{ animation: bus-flow 10s linear infinite; }}
      .lcd-cur  {{ animation: cursor-step 10s step-end infinite; }}
{chr(10).join(clases_letras)}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .pc-bar  {{ transform: translateY(155px); opacity: 1; }}
      .pb5-lo, .bus-flow {{ opacity: 0; }}
    }}
"""


def bloque_codigo(w: float) -> str:
    """Código main.c abierto (sin marco ni caja de fondo), con línea activa paso a paso."""
    lineas_num = "".join(
        f'<text class="mono c-dim" x="28" y="{58 + i * 31}" font-size="12.5" text-anchor="end">{i + 1}</text>'
        for i in range(8)
    )
    return f"""
  <g id="firmware-abierto">
    <!-- Cabecera ligera de archivo (sin caja) -->
    <g transform="translate(10 4)" fill="none" stroke="{MINT}" stroke-width="1.4" stroke-linejoin="round">
      <path d="M0 0h9l4 4v12H0z"/><path d="M9 0v4h4"/>
    </g>
    <text class="mono c-silk" x="30" y="16" font-size="14" font-weight="600">main.c</text>
    <text class="mono c-dim" x="90" y="16" font-size="11.5">· avr-gcc · 16MHz</text>
    <line class="c-rule" x1="8" y1="27" x2="{w - 12}" y2="27"/>

    <!-- Guía sutil de margen -->
    <line class="c-rule" x1="38" y1="36" x2="38" y2="286"/>

    <!-- Indicador de ejecución paso a paso (Program Counter) -->
    <g transform="translate(0 38)">
      <g class="pc-bar" transform="translate(0 155)">
        <rect class="pc-bg" x="39" y="0" width="{w - 52}" height="27" rx="4"/>
        <rect x="37" y="2" width="3" height="23" rx="1.5" fill="{COPPER}"/>
        <path d="M6 9.5l6 4-6 4z" fill="{COPPER}"/>
      </g>
    </g>

    {lineas_num}

    <g class="mono" font-size="19.5" xml:space="preserve">
      <text x="50" y="58"><tspan class="c-fn">lcd_init</tspan><tspan class="c-silk">();</tspan></text>
      <text x="50" y="89"><tspan class="c-fn">lcd_print</tspan><tspan class="c-silk">(</tspan><tspan class="c-str">"Hola, mundo"</tspan><tspan class="c-silk">);</tspan></text>
      <text x="50" y="151"><tspan class="c-reg">DDRB</tspan><tspan class="c-muted"> |= </tspan><tspan class="c-fn">_BV</tspan><tspan class="c-silk">(PB5);</tspan></text>
      <text x="50" y="182"><tspan class="c-str">for</tspan><tspan class="c-silk"> (;;) {{</tspan></text>
      <text x="50" y="213"><tspan class="c-reg">  PORTB</tspan><tspan class="c-muted"> ^= </tspan><tspan class="c-fn">_BV</tspan><tspan class="c-silk">(PB5);</tspan></text>
      <text x="50" y="244"><tspan class="c-fn">  _delay_ms</tspan><tspan class="c-silk">(</tspan><tspan class="c-str">500</tspan><tspan class="c-silk">);</tspan></text>
      <text class="c-silk" x="50" y="275">}}</text>
    </g>

    <!-- Estado minimalista sin bordes -->
    <line class="c-rule" x1="8" y1="296" x2="{w - 12}" y2="296"/>
    <circle cx="15" cy="313" r="3.3" fill="{MINT}"/>
    <text class="mono c-dim" x="25" y="317" font-size="11">ATmega328P · RUN</text>
    <g class="pb5-hi">
      <circle cx="{w - 86}" cy="313" r="3.6" fill="{LED}"/>
      <text class="mono c-str" x="{w - 76}" y="317" font-size="11" font-weight="700">PB5 HIGH</text>
    </g>
    <g class="pb5-lo" opacity="0">
      <circle cx="{w - 86}" cy="313" r="3.6" fill="{DIM}"/>
      <text class="mono c-dim" x="{w - 76}" y="317" font-size="11">PB5 LOW</text>
    </g>
  </g>"""


def barreno_pcb(cx: float, cy: float) -> str:
    vias = "".join(
        f'<circle cx="{cx + dx:.1f}" cy="{cy + dy:.1f}" r="1.1" fill="{TIN}" opacity=".75"/>'
        for dx, dy in [(-10, 0), (10, 0), (0, -10), (0, 10)]
    )
    return (f'<circle cx="{cx}" cy="{cy}" r="9.2" fill="#23473c" stroke="#4c7a6b" stroke-width="1"/>'
            f'<circle cx="{cx}" cy="{cy}" r="7.1" fill="{TIN}" stroke="{COPPER}" stroke-width="1"/>'
            f'<circle cx="{cx}" cy="{cy}" r="4.3" fill="#081411"/>{vias}')


def via_pcb(cx: float, cy: float) -> str:
    return (f'<circle cx="{cx}" cy="{cy}" r="2.5" fill="{TIN}" stroke="#274d41" stroke-width=".8"/>'
            f'<circle cx="{cx}" cy="{cy}" r="1.1" fill="#0a1915"/>')


def smd_pasivo(x: float, y: float, w: float, h: float, color_cuerpo: str) -> str:
    pw = max(4.2, w * 0.22)
    return (f'<rect x="{x - 1:.1f}" y="{y - 1:.1f}" width="{w + 2:.1f}" height="{h + 2:.1f}" rx="2" fill="#183b31"/>'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{pw:.1f}" height="{h:.1f}" rx="1" fill="url(#pin-metal)"/>'
            f'<rect x="{x + w - pw:.1f}" y="{y:.1f}" width="{pw:.1f}" height="{h:.1f}" rx="1" fill="url(#pin-metal)"/>'
            f'<rect x="{x + pw - .6:.1f}" y="{y + .5:.1f}" width="{w - 2 * pw + 1.2:.1f}" height="{h - 1:.1f}" rx="1" fill="{color_cuerpo}"/>')


def placa_pcb() -> str:
    """Placa física 532×340 (objeto 3D biselado, sin marco contenedor alrededor)."""
    contorno = "M16 2H516L530 16V324L516 338H16L2 324V16Z"

    letras_svg = []
    idx_anim = 0
    for col, ch in enumerate("Hola, mundo"):
        if ch == " ":
            continue
        letras_svg.append(f'<path class="ch{idx_anim}" d="{glifo_path(ch, col, LCD_Y1)}" fill="#1c2f1a"/>')
        idx_anim += 1

    pines_lcd = []
    for i in range(16):
        px = 146 + i * 16
        if i == 0:
            pines_lcd.append(f'<rect x="{px - 3.6:.1f}" y="162.4" width="7.2" height="7.2" rx=".9" fill="{TIN}" stroke="{COPPER}" stroke-width=".7"/>')
        else:
            pines_lcd.append(f'<circle cx="{px}" cy="166" r="3.5" fill="{TIN}" stroke="{COPPER}" stroke-width=".7"/>')
        pines_lcd.append(f'<circle cx="{px}" cy="166" r="1.4" fill="#0b1d18"/>')

    pines_mcu = []
    for i in range(8):
        px = 197 + i * 10
        py = 221 + i * 10
        for y_pad, y_pin in [(197, 199), (301, 301)]:
            pines_mcu.append(f'<rect x="{px - 3}" y="{y_pad}" width="6" height="12" rx="1" fill="#6f8479"/>'
                             f'<rect x="{px - 2.2:.1f}" y="{y_pin}" width="4.4" height="10" rx=".8" fill="url(#pin-metal)"/>')
        for x_pad, x_pin in [(173, 175), (277, 277)]:
            pines_mcu.append(f'<rect x="{x_pad}" y="{py - 3}" width="12" height="6" rx="1" fill="#6f8479"/>'
                             f'<rect x="{x_pin}" y="{py - 2.2:.1f}" width="10" height="4.4" rx=".8" fill="url(#pin-metal)"/>')

    rutas_bus = [
        "M197 199V190L194 187V166",
        "M217 199V188L226 179V166",
        "M237 199V191L252 176H296L306 166",
        "M247 199V192L260 179H309L322 166",
        "M257 199V193L268 182H322L338 166",
        "M267 199V194L276 185H335L354 166",
    ]
    pistas_bus = "".join(
        f'<path d="{d}" fill="none" stroke="{TRACE_MASK}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"/>'
        for d in rutas_bus
    )
    pulsos_bus = "".join(
        f'<path class="bus-flow" d="{d}" fill="none" stroke="{MINT}" stroke-width="2.3" stroke-linecap="round" '
        f'stroke-linejoin="round" stroke-dasharray="18 36"/>'
        for d in rutas_bus
    )

    rutas_aux = [
        "M146 166V176L124 198H96L74 220V234",
        "M162 166V174L154 182",
        "M210 166V175L204 181",
        "M370 166V176L396 202H434",
        "M458 202H474L482 194",
        "M386 166V174L406 194H418",
        "M175 221H154L148 215H138",
        "M175 231H154L148 237H138",
        "M52 234V250L64 262H144L154 251H175",
        "M74 234H98L118 254V261H175",
        "M64 262V276H84",
        "M104 276H122",
        "M154 271L162 281H175",
        "M154 291H175",
        "M289 241H312",
        "M332 241H344",
        "M289 261H312",
        "M332 261H344",
    ]
    pistas_aux = "".join(
        f'<path d="{d}" fill="none" stroke="{TRACE_PWR}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
        for d in rutas_aux
    )

    ruta_pb5_a = "M289 291H350L370 271H382"
    ruta_pb5_b = "M414 271H440"
    ruta_pb5_gnd = "M466 271H486L496 281V294"

    vias = "".join(via_pcb(vx, vy) for vx, vy in [
        (154, 182), (204, 181), (482, 194), (418, 194),
        (344, 241), (344, 261), (496, 294), (138, 276), (154, 271), (154, 291)
    ])

    return f"""
  <g id="placa-avr">
    <path d="{contorno}" fill="#050b09" fill-opacity=".45" transform="translate(0 6)"/>
    <path d="{contorno}" fill="#6c8064" stroke="#223d34" stroke-width="1.5" transform="translate(0 3)"/>
    <path d="{contorno}" fill="url(#pcb-mask)" stroke="#4d7e6f" stroke-width="1.5"/>
    <path d="{contorno}" fill="url(#puntos-pcb)" opacity=".45"/>

    {pistas_aux}
    {pistas_bus}
    {pulsos_bus}
    <path d="{ruta_pb5_a}" fill="none" stroke="#6c7d5c" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="{ruta_pb5_b}" fill="none" stroke="#6c7d5c" stroke-width="2.6" stroke-linecap="round"/>
    <path d="{ruta_pb5_gnd}" fill="none" stroke="#6c7d5c" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
    <g class="pb5-hi">
      <path d="{ruta_pb5_a}" fill="none" stroke="{COPPER_HI}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="{ruta_pb5_b}" fill="none" stroke="{COPPER_HI}" stroke-width="2.8" stroke-linecap="round"/>
    </g>
    {vias}

    {barreno_pcb(22, 22)}{barreno_pcb(510, 22)}{barreno_pcb(22, 316)}{barreno_pcb(510, 316)}

    <text class="mono" x="42" y="27" font-size="10.5" fill="#cfe0d6">LCD1 · HD44780</text>
    <text class="mono" x="490" y="27" font-size="10.5" fill="#cfe0d6" text-anchor="end">16 × 2</text>
    <rect x="36" y="36" width="460" height="122" rx="6" fill="#132922" stroke="#4f7c6e" stroke-width="1"/>
    <rect x="42" y="42" width="448" height="110" rx="6" fill="url(#lcd-bezel)" stroke="#0d1714" stroke-width="1.8"/>
    <rect x="48" y="48" width="6" height="6" rx="1" fill="#5b6962"/>
    <rect x="48" y="140" width="6" height="6" rx="1" fill="#5b6962"/>
    <rect x="478" y="48" width="6" height="6" rx="1" fill="#5b6962"/>
    <rect x="478" y="140" width="6" height="6" rx="1" fill="#5b6962"/>
    <rect x="58" y="56" width="416" height="82" rx="4" fill="#0b1510" stroke="#3f5246" stroke-width="1"/>
    <rect x="62" y="60" width="408" height="74" rx="2.5" fill="#35442c"/>

    <g class="lcd-on">
      <rect x="62" y="60" width="408" height="74" rx="2.5" fill="url(#lcd-glass)"/>
      <rect x="{LCD_X0}" y="{LCD_Y1}" width="{16 * COL_PITCH - 6:.1f}" height="{LCD_Y2 - LCD_Y1 + 31:.1f}" fill="url(#celda-lcd)" opacity=".15"/>
      {''.join(letras_svg)}
      <path class="lcd-cur" d="{cursor_path(0, LCD_Y1)}" fill="#1c2f1a"/>
    </g>

    <text class="mono" x="135" y="169" font-size="8.5" fill="#b8cec3" text-anchor="end">1</text>
    <text class="mono" x="396" y="169" font-size="8.5" fill="#b8cec3">16</text>
    {''.join(pines_lcd)}

    <text class="mono" x="118" y="207" font-size="8.5" fill="#cfe0d6" text-anchor="middle">Y1</text>
    <rect x="98" y="212" width="40" height="28" rx="4" fill="#17352c" stroke="#4d7a6b" stroke-width=".8"/>
    <rect x="101" y="215" width="34" height="22" rx="3" fill="url(#xtal-can)" stroke="#5c6b63" stroke-width="1"/>
    <text class="mono" x="118" y="229" font-size="8.2" font-weight="700" fill="#22302a" text-anchor="middle">16.0M</text>

    <text class="mono" x="40" y="209" font-size="9.5" fill="#cfe0d6">J1</text>
    <rect x="38" y="215" width="48" height="26" rx="3" fill="#12241e" stroke="#6d877a" stroke-width="1"/>
    <rect x="46" y="222" width="11" height="11" rx="1.2" fill="url(#pin-metal)"/>
    <rect x="49" y="225" width="5" height="5" rx=".5" fill="{TIN}"/>
    <rect x="68" y="222" width="11" height="11" rx="1.2" fill="url(#pin-metal)"/>
    <rect x="71" y="225" width="5" height="5" rx=".5" fill="{TIN}"/>
    <text class="mono" x="51.5" y="253" font-size="9" fill="#cfe0d6" text-anchor="middle">5V</text>
    <text class="mono" x="73.5" y="253" font-size="9" fill="#cfe0d6" text-anchor="middle">GND</text>
    {smd_pasivo(84, 271.5, 20, 9, "#272d24")}
    <circle cx="129" cy="276" r="11" fill="url(#pwr-aura)"/>
    <rect x="122" y="271.5" width="14" height="9" rx="1.8" fill="#1e4938" stroke="#7bcba8" stroke-width=".8"/>
    <rect x="125" y="273.2" width="8" height="5.6" rx="1" fill="{MINT}"/>
    <text class="mono" x="129" y="267" font-size="7.8" fill="#b8cec3" text-anchor="middle">PWR</text>

    <text class="mono" x="169" y="207" font-size="9.5" fill="#cfe0d6" text-anchor="end">U1</text>
    {''.join(pines_mcu)}
    <path d="M192 210h80l6 6v80l-6 6h-80l-6-6v-80z" fill="url(#mcu-body)" stroke="#0d1815" stroke-width="2"/>
    <path d="M193 213h77l5 5v75" fill="none" stroke="#45554f" stroke-width=".9"/>
    <circle cx="197" cy="221" r="3.2" fill="#778981"/>
    <text class="mono" x="232" y="253" font-size="12.8" font-weight="700" fill="{SILK}" text-anchor="middle">ATmega328P</text>
    <text class="mono" x="232" y="270" font-size="10" fill="{MUTED}" text-anchor="middle">AVR · 8-BIT</text>

    {smd_pasivo(312, 236.5, 20, 9, "#a99868")}
    <text class="mono" x="322" y="232" font-size="8" fill="#cfe0d6" text-anchor="middle">C1</text>
    {smd_pasivo(312, 256.5, 20, 9, "#a99868")}
    <text class="mono" x="322" y="276" font-size="8" fill="#cfe0d6" text-anchor="middle">C2</text>
    {smd_pasivo(434, 197.5, 24, 9, "#272d24")}
    <text class="mono" x="446" y="193" font-size="8.5" fill="#cfe0d6" text-anchor="middle">R2</text>

    {smd_pasivo(382, 265.5, 32, 11, "#252b22")}
    <text class="mono" x="398" y="259" font-size="9.5" fill="#cfe0d6" text-anchor="middle">R1</text>
    <text class="mono" x="398" y="273.5" font-size="6.8" fill="#d9dfd2" text-anchor="middle">330</text>

    <text class="mono" x="453" y="248" font-size="11.5" font-weight="700" fill="{SILK}" text-anchor="middle">D1 / PB5</text>
    <rect x="438" y="263" width="30" height="16" rx="2.2" fill="url(#pin-metal)"/>
    <rect x="443" y="261.8" width="20" height="18.4" rx="3" fill="#5e4321" stroke="#b5945d" stroke-width="1"/>
    <rect x="446" y="264.5" width="14" height="13" rx="2" fill="#8b622b"/>
    <g class="pb5-hi">
      <circle cx="453" cy="271" r="34" fill="url(#led-aura)"/>
      <rect x="446" y="264.5" width="14" height="13" rx="2" fill="#ffd078"/>
      <rect x="448" y="266.2" width="10" height="4.2" rx="1" fill="#fff1c2"/>
    </g>

    <text class="sans" x="42" y="305" font-size="14.5" font-weight="700" fill="#d9ebe2" letter-spacing=".3">Enriquetics</text>
    <text class="mono" x="132" y="305" font-size="8.5" fill="#8fb3a5">REV 2.0</text>
  </g>"""


def generar_hero_avr(carpeta_assets: Path) -> None:
    etiqueta = ("Firmware AVR en main.c ejecutándose paso a paso sobre una placa con ATmega328P: "
                "inicializa un LCD 16×2 con «Hola, mundo» y conmuta el LED ámbar D1 en PB5 cada 500 ms.")
    estilos = css_avr()
    defs = defs_avr()
    pcb = placa_pcb()

    svg_desk = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 356" width="1000" height="356" role="img" aria-label="{etiqueta}">
  <title>{etiqueta}</title>
  {defs}
  <style>{estilos}  </style>
  <g transform="translate(8 18)">{bloque_codigo(416)}</g>
  <g transform="translate(460 6)">{pcb}</g>
</svg>
"""

    escala_m = 480 / 532  # 0.9023
    svg_mov = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 658" width="500" height="658" role="img" aria-label="{etiqueta}">
  <title>{etiqueta}</title>
  {defs}
  <style>{estilos}  </style>
  <g transform="translate(14 8)">{bloque_codigo(472)}</g>
  <g transform="translate(10 342) scale({escala_m:.4f})">{pcb}</g>
</svg>
"""

    destino = carpeta_assets / "avr"
    destino.mkdir(parents=True, exist_ok=True)
    for nombre, contenido in [("hero-avr.svg", svg_desk), ("hero-avr-movil.svg", svg_mov)]:
        ruta = destino / nombre
        ruta.write_text(contenido, encoding="utf-8")
        print(f"  avr/{nombre:<32} {len(contenido.encode()) / 1024:6.1f} KB")
