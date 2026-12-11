"""
La península sin turistas
Una historia interactiva (para niñas, niños y adolescentes) sobre qué animales se dejaron ver
en Campeche, Quintana Roo y Yucatán antes, durante y después del encierro por COVID-19.

Datos: SNIB (CONABIO), ejemplares de mamíferos, corte 2026-03-01 -> data/prep.py
       -> data/pandemia.parquet (especie x estado x año x mes x fuente) + data/especies.parquet
Fotos: iNaturalist, observaciones verificadas en la península con licencia abierta (créditos al pie).

Cómo medimos: "de cada 1,000 mamíferos que la gente fotografió, ¿cuántos eran de esta especie?".
Es una proporción, así que no la engaña que en 2020 saliera menos gente. No es un censo.

Estructura del archivo
    1. Configuración visual
    2. Especies protagonistas (fotos y datos curiosos)
    3. Datos y cálculos
    4. Piezas reutilizables (ficha de especie, gráficas)
    5. Layout (portada + 8 capítulos + misión)
    6. Callbacks (adivinanzas, tarjetas, estados, animación)
"""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, ctx, dcc, html

BASE = Path(__file__).resolve().parent

# ─────────────────────────── 1. CONFIGURACIÓN VISUAL ────────────────────────────
C = {
    "tinta": "#2B2A33", "suave": "#6B6875", "reticula": "#EFE6D6", "superficie": "#FFFFFF",
    "antes": "#B9B2A6",      # gris arena: antes del encierro
    "durante": "#E0457B",    # rosa: el encierro (color protagonista)
    "despues": "#1A9E8F",    # turquesa: después
    "selva": "#2E8B57", "turistas": "#F08A24", "mar": "#1C8FD1",
}
PERIODOS = {"antes": (2018, 2019), "durante": (2020, 2021), "despues": (2022, 2023)}
PERIODO_TXT = {"antes": "Antes", "durante": "Durante el encierro", "despues": "Después"}
PERIODO_ANIOS = {"antes": "2018–2019", "durante": "2020–2021", "despues": "2022–2023"}
GRUPOS = {
    "selva": ("🌳", "Selva y monte", C["selva"]),
    "turistas": ("🏖️", "Donde van los turistas", C["turistas"]),
    "mar": ("🌊", "Mar", C["mar"]),
}
ESTADOS = {"Yucatán": "🏛️", "Quintana Roo": "🏝️", "Campeche": "🌿"}
FUENTES_CSS = ("https://fonts.googleapis.com/css2?family=Baloo+2:wght@600;800"
               "&family=Nunito:wght@400;600;800&display=swap")
CONFIG = {"displayModeBar": False}

PLANTILLA = go.layout.Template(layout=dict(
    font=dict(family="Nunito, 'Segoe UI', sans-serif", color=C["tinta"], size=14),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=10, t=10, b=10),
    xaxis=dict(gridcolor=C["reticula"], zeroline=False, fixedrange=True, automargin=True),
    yaxis=dict(gridcolor=C["reticula"], zeroline=False, fixedrange=True, automargin=True),
    hoverlabel=dict(bgcolor="white", font=dict(family="Nunito, sans-serif", color=C["tinta"], size=14)),
    showlegend=False,
))

# ─────────────────────────── 2. ESPECIES PROTAGONISTAS ────────────────────────────
# Fotos: observaciones de iNaturalist hechas en la península, grado "investigación",
# licencias CC BY / CC BY-NC (uso educativo sin fines de lucro, con crédito).
FOTO = "https://inaturalist-open-data.s3.amazonaws.com/photos/{}/medium.{}"
OBS = "https://www.inaturalist.org/observations/{}"
PROTAGONISTAS = {
    "Spilogale yucatanensis": dict(
        clave="zorrillo", nombre="Zorrillo manchado yucateco", grupo="selva",
        foto=FOTO.format(549709251, "jpg"), obs=OBS.format(304906394),
        credito="© Daniel Durán Arceo (CC BY-NC)",
        dato="Antes de lanzar su olor, hace una “parada de manos” para asustar a quien lo molesta."),
    "Sylvilagus yucatanicus": dict(
        clave="conejo", nombre="Conejo yucateco", grupo="selva",
        foto=FOTO.format(73414605, "jpeg"), obs=OBS.format(46291170),
        credito="© Luis Trinchan (CC BY-NC)",
        dato="Los conejos se comen algunas de sus propias bolitas blandas de popó para sacarle más nutrientes a la comida."),
    "Dasypus mexicanus": dict(
        clave="armadillo", nombre="Armadillo", grupo="selva",
        foto=FOTO.format(308203373, "jpeg"), obs=OBS.format(177236425),
        credito="© Daniel Correia (CC BY-NC)",
        dato="Las hembras casi siempre tienen cuatrillizos idénticos: ¡cuatro bebés iguales!"),
    "Dicotyles crassus": dict(
        clave="pecari", nombre="Pecarí de collar", grupo="selva",
        foto=FOTO.format(431552824, "jpeg"), obs=OBS.format(242090661),
        credito="© Maksymilian Wojtkiewicz (CC BY-NC)",
        dato="Viven en manada y tienen en la espalda una glándula de olor fuerte que les ayuda a reconocerse."),
    "Ateles geoffroyi": dict(
        clave="mono_arana", nombre="Mono araña", grupo="selva",
        foto=FOTO.format(61316439, "jpg"), obs=OBS.format(38568785),
        credito="© wtvz (CC BY-NC)",
        dato="Usa su cola como una quinta mano: ¡puede quedarse colgado solo de ella!"),
    "Sciurus yucatanensis": dict(
        clave="ardilla", nombre="Ardilla yucateca", grupo="selva",
        foto=FOTO.format(537230328, "jpg"), obs=OBS.format(298263724),
        credito="© Luis Trinchan (CC BY-NC)",
        dato="Entierra semillas para comérselas después… y olvida algunas. ¡Así ayuda a plantar árboles!"),
    "Nasua narica": dict(
        clave="coati", nombre="Coatí (tejón)", grupo="turistas",
        foto=FOTO.format(22339677, "jpg"), obs=OBS.format(14977144),
        credito="© Luis Guillermo (CC BY-NC)",
        dato="En la península le dicen “tejón”. Camina con la cola parada como antena y vive en grupos."),
    "Procyon pygmaeus": dict(
        clave="mapache_cozumel", nombre="Mapache de Cozumel", grupo="turistas",
        foto=FOTO.format(2174304, "JPG"), obs=OBS.format(1794391),
        credito="© Steve Wagner (CC BY-NC)",
        dato="Solo vive en la isla de Cozumel y es de los mapaches más pequeños del mundo. Está en peligro crítico."),
    "Tursiops truncatus": dict(
        clave="delfin", nombre="Delfín nariz de botella", grupo="mar",
        foto=FOTO.format(311693133, "jpeg"), obs=OBS.format(179063361),
        credito="© cleeb (CC BY-NC)",
        dato="Cada delfín tiene un silbido propio que funciona como su nombre."),
}
CLAVE_A_SP = {v["clave"]: sp for sp, v in PROTAGONISTAS.items()}

# Nombres comunes claros (el SNIB a veces trae nombres en otras lenguas o repetidos)
NOMBRES = {
    "Nasua narica": "Coatí (tejón)", "Dasyprocta punctata": "Sereque (agutí)",
    "Sciurus yucatanensis": "Ardilla yucateca", "Ateles geoffroyi": "Mono araña",
    "Procyon lotor": "Mapache", "Urocyon cinereoargenteus": "Zorra gris", "Alouatta villosa": "Mono aullador",
    "Odocoileus virginianus": "Venado cola blanca", "Artibeus jamaicensis": "Murciélago frutero",
    "Dicotyles crassus": "Pecarí de collar", "Didelphis virginiana": "Tlacuache",
    "Didelphis marsupialis": "Tlacuache común", "Tamandua mexicana": "Oso hormiguero",
    "Procyon pygmaeus": "Mapache de Cozumel", "Coendou mexicanus": "Puerco espín",
    "Tursiops truncatus": "Delfín nariz de botella", "Dasypus mexicanus": "Armadillo",
    "Spilogale yucatanensis": "Zorrillo manchado yucateco", "Sylvilagus yucatanicus": "Conejo yucateco",
    "Sylvilagus floridanus": "Conejo", "Mazama pandora": "Temazate yucateco", "Panthera onca": "Jaguar",
    "Puma yagouaroundi": "Jaguarundi", "Leopardus pardalis": "Ocelote", "Potos flavus": "Martucha",
    "Eira barbara": "Cabeza de viejo", "Trichechus manatus": "Manatí", "Conepatus semistriatus": "Zorrillo",
    "Desmodus rotundus": "Murciélago vampiro", "Glossophaga mutica": "Murciélago nectarívoro",
    "Saccopteryx bilineata": "Murciélago de sacos", "Artibeus lituratus": "Murciélago frutero grande",
    "Nyctinomops laticaudatus": "Murciélago cola libre", "Mazama temama": "Temazate rojo",
    "Tayassu pecari": "Pecarí de labios blancos", "Puma concolor": "Puma", "Galictis vittata": "Grisón",
    "Sciurus aureogaster": "Ardilla gris", "Sciurus deppei": "Ardilla de Deppe", "Cuniculus paca": "Tepezcuintle",
    "Tapirella bairdii": "Tapir", "Centurio senex": "Murciélago cara arrugada",
    "Chrotopterus auritus": "Falso vampiro", "Mimon cozumelae": "Murciélago de Cozumel",
    "Rhogeessa aenea": "Murciélago amarillo yucateco", "Molossus alvarezi": "Murciélago mastín de Yucatán",
    "Otonyctomys hatti": "Rata arborícola yucateca", "Herpailurus yagouaroundi": "Jaguarundi",
}

# ─────────────────────────── 3. DATOS ────────────────────────────
ESP = pd.read_parquet(BASE / "data" / "especies.parquet")
PAN = pd.read_parquet(BASE / "data" / "pandemia.parquet")
PAN["estado"] = PAN.estado.astype(str)
PAN["fuente"] = PAN.fuente.astype(str)

# Solo península, solo fotos de la gente (NaturaLista/iNaturalist), sin especies exóticas
D = (PAN[PAN.estado.isin(ESTADOS) & (PAN.fuente == "Ciencia ciudadana")]
     .merge(ESP[["esp_id", "especie", "nombre_comun", "endemica", "exotica"]], on="esp_id"))
D = D[~D.exotica].copy()
D["periodo"] = None
for _p, (_a, _b) in PERIODOS.items():
    D.loc[D.anio.between(_a, _b), "periodo"] = _p


def nombre(sp: str) -> str:
    if sp in NOMBRES:
        return NOMBRES[sp]
    n = ESP.loc[ESP.especie == sp, "nombre_comun"]
    n = n.iat[0] if len(n) else sp
    return n.split("(")[0].strip().capitalize() if n and n != sp else sp


def por_mil(d: pd.DataFrame):
    """Especie x periodo: fotos, 'de cada 1,000 fotos de mamíferos' y totales por periodo."""
    d = d[d.periodo.notna()]
    n = d.pivot_table(index="especie", columns="periodo", values="n", aggfunc="sum", fill_value=0)
    n = n.reindex(columns=list(PERIODOS), fill_value=0)
    tot = n.sum()
    k = (n / tot.where(tot > 0) * 1000).astype(float).fillna(0)
    return n, k, tot


N_PEN, K_PEN, TOT_PEN = por_mil(D)
ENDEMICAS = set(ESP.loc[ESP.endemica, "especie"])

# Primavera (marzo-junio): fotos de 2019 vs 2020 en toda la península
PRIM = D[D.anio.isin([2019, 2020]) & D.mes.between(3, 6)].groupby("anio").n.sum()
PRIM_19, PRIM_20 = int(PRIM.get(2019, 0)), int(PRIM.get(2020, 0))
CAIDA = round((PRIM_20 - PRIM_19) / PRIM_19 * 100)


def cambio(k_antes, k_durante):
    return None if k_antes == 0 else (k_durante - k_antes) / k_antes * 100


def txt_cambio(c):
    if c is None:
        return "sin datos suficientes"
    return f"+{c:.0f} %" if c >= 0 else f"−{abs(c):.0f} %"


# ─────────────────────────── 4. PIEZAS REUTILIZABLES ────────────────────────────

def fig_periodos(k: pd.Series, n: pd.Series, alto=230):
    """Tres barras: antes / durante / después (de cada 1,000 fotos)."""
    x = [f"{PERIODO_TXT[p]}<br><span style='font-size:11px'>{PERIODO_ANIOS[p]}</span>" for p in PERIODOS]
    fig = go.Figure(go.Bar(
        x=x, y=[k[p] for p in PERIODOS], marker=dict(color=[C[p] for p in PERIODOS], cornerradius=8),
        text=[f"<b>{k[p]:.1f}</b>" for p in PERIODOS], textposition="outside", cliponaxis=False,
        textfont=dict(size=16, color=C["tinta"]),
        customdata=[int(n[p]) for p in PERIODOS],
        hovertemplate="%{y:.1f} de cada 1,000 fotos<br>(%{customdata} fotos reales)<extra></extra>"))
    fig.update_layout(template=PLANTILLA, height=alto, bargap=0.35, margin=dict(l=0, r=0, t=26, b=0))
    fig.update_yaxes(visible=False, range=[0, max(k.max(), 1) * 1.3])
    fig.update_xaxes(showgrid=False, tickfont=dict(size=13))
    return fig


def ficha(sp: str, estado: str | None = None):
    """Tarjeta grande de una especie: foto, dato curioso y sus barras antes/durante/después."""
    if estado:
        n_, k_, _ = por_mil(D[D.estado == estado])
    else:
        n_, k_ = N_PEN, K_PEN
    if sp not in k_.index:
        return html.P("No hay fotos de esta especie aquí.", className="nota")
    k, n = k_.loc[sp], n_.loc[sp]
    c = cambio(k["antes"], k["durante"])
    info = PROTAGONISTAS.get(sp)
    lugar = estado or "la península"
    if c is None:
        frase = f"Antes del encierro casi nadie la había fotografiado en {lugar}."
    elif c >= 0:
        frase = f"Durante el encierro se dejó ver {c:.0f} % más en las fotos de {lugar}."
    else:
        frase = f"Durante el encierro apareció {txt_cambio(c).replace('−', '')} menos en las fotos de {lugar}."
    insignias = []
    if sp in ENDEMICAS:
        insignias.append(html.Span("⭐ Solo vive en esta región", className="insignia insignia-oro"))
    if info:
        ico, txt, color = GRUPOS[info["grupo"]]
        insignias.append(html.Span(f"{ico} {txt}", className="insignia", style={"background": color}))
    foto = (html.Figure(className="ficha-foto", children=[
        html.Img(src=info["foto"], alt=f"Foto de {info['nombre']}"),
        html.Figcaption(html.A(info["credito"], href=info["obs"], target="_blank"))])
        if info else html.Div("🐾", className="ficha-foto ficha-sin-foto"))
    return html.Div(className="ficha", children=[
        foto,
        html.Div(className="ficha-texto", children=[
            html.H3(info["nombre"] if info else nombre(sp)),
            html.P(sp, className="cientifico"),
            html.Div(insignias, className="insignias"),
            html.P(frase, className="ficha-frase"),
            dcc.Graph(figure=fig_periodos(k, n), config=CONFIG),
            html.P(f"De cada 1,000 fotos de mamíferos. Fotos reales: {int(n['antes'])} → {int(n['durante'])} → "
                   f"{int(n['despues'])}.", className="nota"),
            html.Div(className="dato", children=[html.B("🤓 ¿Sabías que…? "), info["dato"]]) if info else None,
        ]),
    ])


def tarjetas(id_, especies, valor):
    """Selector de tarjetas con foto (RadioItems con apariencia de cartas)."""
    opciones = []
    for sp in especies:
        info = PROTAGONISTAS[sp]
        c = cambio(K_PEN.loc[sp, "antes"], K_PEN.loc[sp, "durante"])
        opciones.append({"value": info["clave"], "label": html.Div(className="carta", children=[
            html.Img(src=info["foto"], alt=""),
            html.Span(info["nombre"], className="carta-nombre"),
            html.Span(txt_cambio(c), className="carta-cambio " + ("sube" if (c or 0) >= 0 else "baja")),
        ])})
    return dcc.RadioItems(id=id_, options=opciones, value=valor, className="cartas", inline=True)


def capitulo(num, emoji, titulo, intro, *hijos, clase=""):
    return html.Section(className=f"capitulo {clase}", children=[
        html.Div(className="cap-enc", children=[
            html.Span(num, className="cap-num"),
            html.H2([html.Span(emoji, className="cap-emoji"), titulo]),
        ]),
        html.P(intro, className="cap-intro"),
        *hijos,
    ])


def boton(id_, texto, clase="btn"):
    return html.Button(texto, id=id_, n_clicks=0, className=clase)


# ─────────────────────────── 5. LAYOUT ────────────────────────────
app = Dash(__name__, title="La península sin turistas", external_stylesheets=[FUENTES_CSS],
           suppress_callback_exceptions=True)
server = app.server  # para gunicorn

SELVA = [sp for sp, v in PROTAGONISTAS.items() if v["grupo"] == "selva" and v["clave"] != "zorrillo"]
TURISTAS = [sp for sp, v in PROTAGONISTAS.items() if v["grupo"] == "turistas"]
ZORRILLO = CLAVE_A_SP["zorrillo"]
EJ_COATI = K_PEN.loc["Nasua narica", "antes"]

app.layout = html.Div(className="pagina", children=[
    # ── Portada ──
    html.Header(className="portada", children=[
        html.Div(className="portada-texto", children=[
            html.P("Una historia con datos reales · Campeche, Quintana Roo y Yucatán", className="kicker"),
            html.H1(["La península ", html.Span("sin turistas", className="resalta")]),
            html.P("En 2020 todos nos quedamos en casa. Las playas, las zonas arqueológicas y los hoteles se "
                   "vaciaron. ¿Qué hicieron los animales mientras no estábamos? Vamos a descubrirlo con miles "
                   "de fotos reales tomadas por personas como tú.", className="bajada"),
            html.A("Empezar la aventura ↓", href="#cap1", className="btn btn-grande"),
        ]),
        html.Div(className="collage", children=[
            html.Img(src=PROTAGONISTAS[sp]["foto"], alt=PROTAGONISTAS[sp]["nombre"], className=f"col-{i}")
            for i, sp in enumerate(["Ateles geoffroyi", ZORRILLO, "Nasua narica"])]),
    ]),

    # ── 1. Se vació la península ──
    html.Div(id="cap1"),
    capitulo("1", "🏝️", "Se vació la península",
             "Entre marzo y junio de 2020 casi nadie salía. Adivina: ¿cuántas fotos de mamíferos menos se "
             "subieron a NaturaLista en la península, comparado con la misma época de 2019?",
             html.Div(className="opciones", children=[
                 boton("q1-a", "Casi igual"), boton("q1-b", "Una tercera parte menos"),
                 boton("q1-c", "¡Ninguna foto!")]),
             html.Div(id="q1-resp", className="respuesta"),
             clase="cap-arena"),

    # ── 2. ¿Cómo lo medimos? ──
    capitulo("2", "🔎", "¿Cómo lo sabemos?",
             "Cada vez que alguien ve un animal, le toma una foto y la sube a NaturaLista, la ciencia gana un "
             "registro. Con miles de esas fotos podemos ver qué animales aparecieron más o menos.",
             html.Div(className="pasos", children=[
                 html.Div([html.Span("👀"), html.P("Alguien ve un animal")]),
                 html.Div([html.Span("📸"), html.P("Le toma una foto")]),
                 html.Div([html.Span("📲"), html.P("La sube a NaturaLista")]),
                 html.Div([html.Span("🧮"), html.P("Contamos: de cada 1,000 fotos, ¿cuántas eran de cada animal?")]),
             ]),
             html.P(["Por ejemplo: antes del encierro, de cada 1,000 fotos de mamíferos en la península, ",
                     html.B(f"{EJ_COATI:.0f} eran de coatíes"), ". ¡Es el más fotografiado! Contar así es justo: "
                     "no importa si un año salió más o menos gente."], className="explica"),
             clase="cap-blanco"),

    # ── 3. La estrella ──
    capitulo("3", "🦨", "La estrella: el zorrillo manchado yucateco",
             "Un animal pequeñito que solo vive en esta región. Cuando nos encerramos, se dejó ver como nunca.",
             html.Div(ficha(ZORRILLO), id="ficha-zorrillo"),
             clase="cap-rosa"),

    # ── 4. La selva se dejó ver ──
    capitulo("4", "🌳", "La selva se dejó ver",
             "Toca una tarjeta para conocer a cada animal y ver cómo cambió durante el encierro.",
             tarjetas("sel-selva", SELVA, "mono_arana"),
             html.Div(id="ficha-selva"),
             clase="cap-verde"),

    # ── 5. Los que extrañaron a los turistas ──
    capitulo("5", "🏖️", "Los que extrañaron a los turistas",
             "El coatí es famoso en Cancún, Tulum y las zonas arqueológicas, donde lo fotografían miles de "
             "visitantes. Adivina: sin turistas, ¿qué pasó con sus fotos?",
             html.Div(className="opciones", children=[
                 boton("q2-mas", "📈 Aparecieron más"), boton("q2-menos", "📉 Aparecieron menos")]),
             html.Div(id="q2-resp", className="respuesta"),
             html.Div(id="turistas-bloque", className="oculto", children=[
                 tarjetas("sel-turistas", TURISTAS, "coati"),
                 html.Div(id="ficha-turistas"),
             ]),
             clase="cap-naranja"),

    # ── 6. La sorpresa del mar ──
    capitulo("6", "🌊", "La sorpresa del mar",
             "Sin lanchas ni turistas, el mar de la península se quedó tranquilo. ¿Quién aprovechó?",
             boton("btn-mar", "🫧 Descubrir quién", "btn btn-mar"),
             html.Div(id="ficha-mar"),
             clase="cap-azul"),

    # ── 7. Tu estado ──
    capitulo("7", "📍", "¿Y en tu estado?",
             "Elige tu estado para ver qué animales se dejaron ver más y cuáles se escondieron. "
             "Toca una barra para conocer a ese animal.",
             dcc.RadioItems(id="sel-estado", value="Yucatán", className="estados", inline=True, options=[
                 {"value": e, "label": html.Span([html.Span(ico, className="estado-ico"), e])}
                 for e, ico in ESTADOS.items()]),
             html.P(id="estado-resumen", className="estado-resumen"),
             html.Div(className="estado-grid", children=[
                 dcc.Graph(id="g-estado", config=CONFIG),
                 html.Div(id="ficha-estado"),
             ]),
             clase="cap-blanco"),

    # ── 8. ¿Volvió todo a la normalidad? ──
    capitulo("8", "🔄", "¿Volvió todo a la normalidad?",
             "Presiona cada momento y mira cómo se mueven las barras de nuestros protagonistas.",
             dcc.RadioItems(id="sel-periodo", value="antes", className="periodos", inline=True, options=[
                 {"value": p, "label": html.Span([PERIODO_TXT[p], html.Small(PERIODO_ANIOS[p])])}
                 for p in PERIODOS]),
             dcc.Graph(id="g-normalidad", config=CONFIG, animate=True, style={"height": "430px"}),
             html.P(id="normalidad-texto", className="explica"),
             clase="cap-arena"),

    # ── Misión ──
    html.Section(className="mision", children=[
        html.H2("🎒 Tu misión"),
        html.P("Los animales siguen ahí: en tu patio, en el parque, en la selva y en el mar. Cada foto que "
               "subes ayuda a la ciencia a saber cómo están. ¡Conviértete en explorador o exploradora!"),
        html.Ol(className="mision-pasos", children=[
            html.Li("Sal con un adulto a un parque, patio o reserva."),
            html.Li("Busca con calma: mira árboles, suelo y huellas."),
            html.Li("Toma una foto sin acercarte ni molestar al animal."),
            html.Li("Súbela a NaturaLista y ayuda a identificarlo."),
        ]),
        html.A("Ir a NaturaLista →", href="https://www.naturalista.mx/", target="_blank", className="btn btn-grande"),
    ]),

    html.Footer(children=[
        html.P(["📊 Datos: CONABIO, Sistema Nacional de Información sobre Biodiversidad (SNIB), ejemplares de "
                "mamíferos, corte 2026-03-01. Se usan las fotos de ciencia ciudadana (NaturaLista/iNaturalist) "
                "tomadas en Campeche, Quintana Roo y Yucatán. Antes = 2018–2019, durante = 2020–2021, "
                "después = 2022–2023."]),
        html.P(["⚠️ Medimos qué tan seguido aparece cada animal en las fotos (de cada 1,000), no contamos "
                "animales uno por uno: eso sería un censo. Por eso decimos “se dejó ver más”."]),
        html.P(["📸 Fotos de iNaturalist con licencia abierta: "] + [
            html.Span([html.A(v["nombre"], href=v["obs"], target="_blank"), f" {v['credito']}",
                       "; " if i < len(PROTAGONISTAS) - 1 else "."])
            for i, v in enumerate(PROTAGONISTAS.values())]),
        html.P("Proyecto académico (examen UA2). Escenario ficticio de divulgación."),
    ]),
])


# ─────────────────────────── 6. CALLBACKS ────────────────────────────

@app.callback(Output("q1-resp", "children"),
              Input("q1-a", "n_clicks"), Input("q1-b", "n_clicks"), Input("q1-c", "n_clicks"),
              prevent_initial_call=True)
def adivinanza_vacio(*_):
    acierto = ctx.triggered_id == "q1-b"
    fig = go.Figure(go.Bar(
        x=["Primavera 2019<br>(normal)", "Primavera 2020<br>(encierro)"], y=[PRIM_19, PRIM_20],
        marker=dict(color=[C["antes"], C["durante"]], cornerradius=10),
        text=[f"<b>{PRIM_19}</b> fotos", f"<b>{PRIM_20}</b> fotos"], textposition="outside", cliponaxis=False,
        textfont=dict(size=17), hovertemplate="%{y} fotos de mamíferos<extra></extra>"))
    fig.update_layout(template=PLANTILLA, height=280, bargap=0.45, margin=dict(l=0, r=0, t=30, b=0))
    fig.update_yaxes(visible=False, range=[0, PRIM_19 * 1.25])
    fig.update_xaxes(showgrid=False, tickfont=dict(size=14))
    return [
        html.P(("🎉 ¡Correcto! " if acierto else "🤔 ¡Casi! ") +
               f"Se subieron {abs(CAIDA)} % menos fotos: de {PRIM_19} a {PRIM_20}. Sin gente afuera, había "
               "menos ojos mirando… pero los animales seguían ahí.", className="acierto" if acierto else "fallo"),
        dcc.Graph(figure=fig, config=CONFIG),
    ]


@app.callback(Output("ficha-selva", "children"), Input("sel-selva", "value"))
def ver_selva(clave):
    return ficha(CLAVE_A_SP[clave])


@app.callback(Output("q2-resp", "children"), Output("turistas-bloque", "className"),
              Input("q2-mas", "n_clicks"), Input("q2-menos", "n_clicks"), prevent_initial_call=True)
def adivinanza_coati(*_):
    c = cambio(K_PEN.loc["Nasua narica", "antes"], K_PEN.loc["Nasua narica", "durante"])
    acierto = ctx.triggered_id == "q2-menos"
    msg = (("🎉 ¡Correcto! " if acierto else "🤔 ¡Casi! ") +
           f"El coatí apareció {txt_cambio(c).replace('−', '')} menos en las fotos durante el encierro. "
           "Sin turistas en playas y pirámides, casi nadie se lo topaba.")
    return html.P(msg, className="acierto" if acierto else "fallo"), "visible"


@app.callback(Output("ficha-turistas", "children"), Input("sel-turistas", "value"))
def ver_turistas(clave):
    return ficha(CLAVE_A_SP[clave])


@app.callback(Output("ficha-mar", "children"), Output("btn-mar", "className"),
              Input("btn-mar", "n_clicks"), prevent_initial_call=True)
def ver_mar(_):
    return ficha(CLAVE_A_SP["delfin"]), "btn btn-mar oculto"


@app.callback(Output("g-estado", "figure"), Output("estado-resumen", "children"), Input("sel-estado", "value"))
def grafica_estado(estado):
    n, k, tot = por_mil(D[D.estado == estado])
    ok = n[(n.antes >= 8) & (n.durante >= 8)].index  # evita saltos de especies con poquísimas fotos
    k = k.loc[ok].copy()
    k["dif"] = k.durante - k.antes
    sube = k.sort_values("dif", ascending=False).head(4)
    baja = k.sort_values("dif").head(3)
    t = pd.concat([baja.iloc[::-1], sube.iloc[::-1]])  # Plotly dibuja de abajo hacia arriba
    t = t[~t.index.duplicated()]
    etiquetas = [("⭐ " if sp in ENDEMICAS else "") + nombre(sp) for sp in t.index]
    fig = go.Figure()
    # En barras horizontales agrupadas la primera traza queda abajo: dibujamos 'durante' primero
    fig.add_bar(y=etiquetas, x=t.durante, orientation="h", name="Durante el encierro", customdata=list(t.index),
                marker=dict(color=C["durante"], cornerradius=6),
                hovertemplate="<b>%{y}</b><br>Durante: %{x:.1f} de cada 1,000<br><i>Toca para conocerlo</i>"
                              "<extra></extra>")
    fig.add_bar(y=etiquetas, x=t.antes, orientation="h", name="Antes", customdata=list(t.index),
                marker=dict(color=C["antes"], cornerradius=6),
                hovertemplate="<b>%{y}</b><br>Antes: %{x:.1f} de cada 1,000<extra></extra>")
    fig.update_layout(template=PLANTILLA, barmode="group", bargap=0.28, bargroupgap=0.06, height=470,
                      showlegend=True, legend=dict(orientation="h", y=1.07, x=0, font=dict(size=13), traceorder="reversed"),
                      margin=dict(l=0, r=10, t=40, b=10))
    fig.update_yaxes(showgrid=False, tickfont=dict(size=13))
    fig.update_xaxes(title_text="de cada 1,000 fotos de mamíferos", title_font_size=12)
    aviso = " Ojo: aquí hay pocas fotos, así que los cambios pueden ser casualidad." if tot["antes"] < 500 else ""
    resumen = (f"{ESTADOS[estado]} En {estado} la gente subió {int(tot['antes']):,} fotos de mamíferos antes del "
               f"encierro, {int(tot['durante']):,} durante y {int(tot['despues']):,} después.{aviso}")
    return fig, resumen


@app.callback(Output("ficha-estado", "children"), Input("g-estado", "clickData"), Input("sel-estado", "value"))
def ficha_estado(click, estado):
    if ctx.triggered_id == "g-estado" and click:
        return ficha(click["points"][0]["customdata"], estado)
    return html.Div(className="ficha-vacia", children=[
        html.Span("👈"), html.P("Toca una barra para conocer a ese animal.")])


ORDEN_NORMALIDAD = sorted(PROTAGONISTAS, key=lambda sp: K_PEN.loc[sp, "antes"])


@app.callback(Output("g-normalidad", "figure"), Output("normalidad-texto", "children"),
              Input("sel-periodo", "value"))
def normalidad(periodo):
    etiquetas = [PROTAGONISTAS[sp]["nombre"] for sp in ORDEN_NORMALIDAD]
    valores = [K_PEN.loc[sp, periodo] for sp in ORDEN_NORMALIDAD]
    fig = go.Figure(go.Bar(
        y=etiquetas, x=valores, orientation="h", marker=dict(color=C[periodo], cornerradius=6),
        text=[f"{v:.1f}" for v in valores], textposition="outside", cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>%{x:.1f} de cada 1,000 fotos<extra></extra>"))
    maximo = float(K_PEN.loc[ORDEN_NORMALIDAD].max().max())
    fig.update_layout(template=PLANTILLA, height=430, margin=dict(l=0, r=30, t=10, b=10),
                      transition=dict(duration=650, easing="cubic-in-out"))
    fig.update_xaxes(range=[0, maximo * 1.15], title_text="de cada 1,000 fotos de mamíferos", title_font_size=12)
    fig.update_yaxes(showgrid=False, tickfont=dict(size=14))
    textos = {
        "antes": "Así era antes del encierro: el coatí era, por mucho, el más fotografiado.",
        "durante": "Durante el encierro: el coatí bajó y animales de la selva como el mono araña, el armadillo "
                   "y el zorrillo yucateco subieron.",
        "despues": "Después: con los turistas de regreso, el coatí y el mapache de Cozumel volvieron a subir y "
                   "el zorrillo regresó a lo de antes. Algunos, como el armadillo y el pecarí, siguieron subiendo.",
    }
    return fig, textos[periodo]


if __name__ == "__main__":
    app.run(debug=True, port=8050)
