"""
Mamíferos de México — una historia que todavía estamos escribiendo
Panel narrativo en Dash construido sobre los ejemplares del SNIB (CONABIO, corte 2026-03).

Estructura del archivo
    1. Configuración visual (paleta, fuentes, plantilla de Plotly)
    2. Carga de datos (parquet generados por data/prep.py)
    3. Utilidades de filtrado
    4. Layout (héroe + barra de filtros + 5 capítulos + llamada a la acción)
    5. Callbacks (filtros cruzados y drill-down)
"""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, ctx, dcc, html, no_update

# ─────────────────────────── 1. CONFIGURACIÓN VISUAL ────────────────────────────
BASE = Path(__file__).resolve().parent

C = {
    "fondo": "#F6F1E7",      # papel crema (cuaderno de campo)
    "superficie": "#FFFDF8",
    "tinta": "#1F2A24",
    "tinta_suave": "#5E6B63",
    "reticula": "#E6DFD0",
    "bosque": "#16805F",     # acento principal
    "ocre": "#DB7F1F",
}
# Categórica (tipo de evidencia) — validada con dataviz/validate_palette.js
EVIDENCIA_COL = {
    "Ejemplar de museo": "#16805F",
    "Observación en campo": "#DB7F1F",
    "Cita en literatura": "#3A64C8",
    "Fototrampeo / sensores": "#A34FA0",
}
EVIDENCIAS = list(EVIDENCIA_COL)
# Secuencial cálida para riesgo (más oscuro = más grave) + gris neutro
NOM_ORDEN = ["Probablemente extinta (E)", "En peligro (P)", "Amenazada (A)",
             "Protección especial (Pr)", "Sin categoría"]
NOM_COL = dict(zip(NOM_ORDEN, ["#5C1A14", "#A8402B", "#D9774A", "#EDB98A", "#CFC8B8"]))
# Secuencial verde para el mapa de mosaicos
VERDES = [[0, "#E8F1EA"], [0.35, "#9CC9AE"], [0.7, "#3E9A74"], [1, "#0B4F3A"]]

FUENTE_TITULO = "Fraunces, Georgia, serif"
FUENTE_TEXTO = "'Nunito Sans', 'Segoe UI', sans-serif"

PLANTILLA = go.layout.Template(layout=dict(
    font=dict(family=FUENTE_TEXTO, color=C["tinta"], size=13),
    paper_bgcolor=C["superficie"], plot_bgcolor=C["superficie"],
    margin=dict(l=10, r=10, t=10, b=10),
    xaxis=dict(gridcolor=C["reticula"], zeroline=False, linecolor=C["reticula"]),
    yaxis=dict(gridcolor=C["reticula"], zeroline=False, linecolor=C["reticula"]),
    hoverlabel=dict(bgcolor="white", font=dict(family=FUENTE_TEXTO, color=C["tinta"]),
                    bordercolor=C["reticula"]),
    legend=dict(orientation="h", y=-0.15, font_size=12),
))
CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}

# ─────────────────────────── 2. DATOS ────────────────────────────
ESP = pd.read_parquet(BASE / "data" / "especies.parquet")
HECHOS = pd.read_parquet(BASE / "data" / "hechos.parquet")
# Tabla ancha: cada fila agregada conoce los atributos de su especie (≈81 k filas)
DF = HECHOS.merge(ESP, on="esp_id", how="left")
DF["estado"] = DF["estado"].astype(str)
DF["evidencia"] = DF["evidencia"].astype(str)

ANIO_MIN, ANIO_MAX = 1900, int(DF.anio.max())
ORDENES_ES = {
    "Rodentia": "Roedores", "Chiroptera": "Murciélagos", "Carnivora": "Carnívoros",
    "Soricomorpha": "Musarañas y topos", "Cetacea": "Ballenas y delfines",
    "Artiodactyla": "Venados y pecaríes", "Lagomorpha": "Conejos y liebres",
    "Didelphimorphia": "Tlacuaches", "Primates": "Monos", "Pilosa": "Osos hormigueros",
    "Perissodactyla": "Tapires y caballos", "Cingulata": "Armadillos", "Sirenia": "Manatíes",
}
ESP["orden_es"] = ESP.orden.map(ORDENES_ES).fillna(ESP.orden)
DF["orden_es"] = DF.orden.map(ORDENES_ES).fillna(DF.orden)

# Mapa de mosaicos (tile-grid): cada estado = un cuadro del mismo tamaño.
# Evita el sesgo de área de un coropletas y cumple "no un mapa de puntitos".
MOSAICO = {
    "Baja California": ("BC", 0, 0), "Sonora": ("SON", 1, 0), "Chihuahua": ("CHIH", 2, 0),
    "Coahuila": ("COAH", 3, 0), "Nuevo León": ("NL", 4, 0),
    "Baja California Sur": ("BCS", 0, 1), "Sinaloa": ("SIN", 1, 1), "Durango": ("DGO", 2, 1),
    "Zacatecas": ("ZAC", 3, 1), "San Luis Potosí": ("SLP", 4, 1), "Tamaulipas": ("TAMPS", 5, 1),
    "Nayarit": ("NAY", 1, 2), "Aguascalientes": ("AGS", 2, 2), "Guanajuato": ("GTO", 3, 2),
    "Querétaro": ("QRO", 4, 2), "Hidalgo": ("HGO", 5, 2), "Veracruz": ("VER", 6, 2),
    "Yucatán": ("YUC", 9, 2),
    "Jalisco": ("JAL", 1, 3), "Michoacán": ("MICH", 2, 3), "Estado de México": ("MEX", 3, 3),
    "Ciudad de México": ("CDMX", 4, 3), "Tlaxcala": ("TLAX", 5, 3), "Puebla": ("PUE", 6, 3),
    "Tabasco": ("TAB", 7, 3), "Campeche": ("CAMP", 8, 3), "Quintana Roo": ("QROO", 9, 3),
    "Colima": ("COL", 1, 4), "Guerrero": ("GRO", 3, 4), "Morelos": ("MOR", 4, 4),
    "Oaxaca": ("OAX", 5, 4), "Chiapas": ("CHIS", 6, 4),
}
CELDA_A_ESTADO = {(c, r): e for e, (_, c, r) in MOSAICO.items()}
ESTADOS = sorted(MOSAICO) + ["Mar / sin estado"]

# ─────────────────────────── 3. FILTRADO ────────────────────────────

def filtrar(f: dict, omitir: tuple = ()) -> pd.DataFrame:
    """Aplica los filtros globales. `omitir` excluye dimensiones para que cada
    gráfico muestre el contexto completo de su propia dimensión (patrón cross-filter)."""
    d = DF
    if f.get("orden") and "orden" not in omitir:
        d = d[d.orden == f["orden"]]
    if f.get("familia") and "familia" not in omitir and "orden" not in omitir:
        d = d[d.familia == f["familia"]]
    if f.get("estado") and "estado" not in omitir:
        d = d[d.estado == f["estado"]]
    if f.get("nom") and "nom" not in omitir:
        d = d[d.nom059 == f["nom"]]
    if f.get("endemicas"):
        d = d[d.endemica]
    # Con los 4 tipos marcados no se filtra (así se conservan los ~2 mil registros "Sin dato")
    if set(f.get("evidencia", EVIDENCIAS)) != set(EVIDENCIAS) and "evidencia" not in omitir:
        d = d[d.evidencia.isin(f["evidencia"])]
    a0, a1 = f.get("anios") or (ANIO_MIN, ANIO_MAX)
    if "anios" not in omitir and (a0, a1) != (ANIO_MIN, ANIO_MAX):
        d = d[(d.anio >= a0) & (d.anio <= a1)]   # al acotar años se excluyen fechas desconocidas
    return d


def n_esp(d: pd.DataFrame) -> int:
    return d.esp_id.nunique()


def pct(a, b) -> str:
    return f"{(100 * a / b):.0f} %" if b else "—"


def vacio(msg="Sin datos para esta combinación de filtros. Prueba a quitar alguno.") -> go.Figure:
    fig = go.Figure(layout=dict(template=PLANTILLA))
    fig.add_annotation(text=msg, showarrow=False, font=dict(color=C["tinta_suave"]))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig

# ─────────────────────────── 4. LAYOUT ────────────────────────────
app = Dash(
    __name__,
    title="Mamíferos de México",
    suppress_callback_exceptions=True,  # hay dos páginas: no todos los componentes existen a la vez
    external_stylesheets=[
        "https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700"
        "&family=Nunito+Sans:wght@400;600;800&display=swap"
    ],
)
server = app.server  # para gunicorn


def kpi(id_, etiqueta):
    return html.Div(className="kpi", children=[
        html.Div(id=id_, className="kpi-valor"),
        html.Div(etiqueta, className="kpi-etiqueta"),
    ])


def capitulo(num, titulo, pregunta, cuerpo, id_insight):
    return html.Section(className="capitulo", children=[
        html.Div(className="cap-encabezado", children=[
            html.Span(f"Capítulo {num}", className="cap-num"),
            html.H2(titulo),
            html.P(pregunta, className="cap-pregunta"),
            html.P(id=id_insight, className="insight"),
        ]),
        cuerpo,
    ])


opciones_orden = [{"label": f"{ORDENES_ES.get(o, o)} ({o})", "value": o}
                  for o in ESP.orden.value_counts().index]
opciones_especie = [{"label": f"{r.nombre_comun} — {r.especie}", "value": int(r.esp_id)}
                    for r in ESP.sort_values("nombre_comun").itertuples()]

barra_filtros = html.Div(id="filtros", className="filtros", children=[
    html.Div(className="filtro", children=[html.Label("Grupo (orden)"),
        dcc.Dropdown(id="f-orden", options=opciones_orden, placeholder="Todos")]),
    html.Div(className="filtro", children=[html.Label("Familia"),
        dcc.Dropdown(id="f-familia", placeholder="Todas")]),
    html.Div(className="filtro", children=[html.Label("Estado"),
        dcc.Dropdown(id="f-estado", options=ESTADOS, placeholder="Todo México")]),
    html.Div(className="filtro", children=[html.Label("Riesgo (NOM-059)"),
        dcc.Dropdown(id="f-nom", options=NOM_ORDEN, placeholder="Cualquiera")]),
    html.Div(className="filtro filtro-ancho", children=[html.Label("Años de registro"),
        dcc.RangeSlider(id="f-anios", min=ANIO_MIN, max=ANIO_MAX, step=1,
                        value=[ANIO_MIN, ANIO_MAX], allowCross=False,
                        marks={y: str(y) for y in range(1900, ANIO_MAX + 1, 25)},
                        tooltip={"placement": "bottom"})]),
    html.Div(className="filtro", children=[html.Label("Tipo de evidencia"),
        dcc.Checklist(id="f-evidencia", options=EVIDENCIAS, value=EVIDENCIAS,
                      className="checks", inline=True)]),
    html.Div(className="filtro filtro-botones", children=[
        dcc.Checklist(id="f-endemicas", options=[{"label": " Solo endémicas", "value": "si"}],
                      value=[], className="switch"),
        html.Button("Limpiar filtros", id="btn-limpiar", className="btn-secundario"),
    ]),
    html.Div(id="resumen-filtros", className="resumen-filtros"),
])

PANEL = html.Div(className="pagina", children=[
    # ── Héroe / gancho ──
    html.Header(className="heroe", children=[
        html.P("Red Ciudadana de Mastozoología · campaña #MamíferosDeMiEstado", className="kicker"),
        html.H1(["Los mamíferos de México: ", html.Em("una historia que todavía estamos escribiendo")]),
        html.P(className="bajada", children=[
            "Casi 600 mil registros, más de dos siglos de expediciones y miles de fotos de "
            "celular. Recorre los cinco capítulos, filtra lo que te dé curiosidad y descubre "
            "qué especies de tu estado necesitan que alguien vuelva a buscarlas."]),
        html.Div(className="kpis", children=[
            kpi("k-especies", "especies registradas"),
            kpi("k-endemicas", "solo existen en México"),
            kpi("k-riesgo", "en riesgo según NOM-059"),
            kpi("k-registros", "registros en el SNIB"),
        ]),
    ]),
    barra_filtros,
    html.Main(children=[
        capitulo(1, "¿Quiénes son?",
                 "Toca un grupo para entrar a sus familias; toca una familia para filtrar todo el panel.",
                 html.Div(className="tarjeta", children=[
                     dcc.RadioItems(id="r-treemap", inline=True, className="radio",
                                    value="especies",
                                    options=[{"label": "Número de especies", "value": "especies"},
                                             {"label": "Número de registros", "value": "registros"}]),
                     dcc.Graph(id="g-treemap", config=CONFIG, style={"height": "460px"})]),
                 "i-treemap"),
        capitulo(2, "¿Dónde viven?",
                 "Cada cuadro es un estado, todos del mismo tamaño para comparar justo. Toca uno para filtrar.",
                 html.Div(className="tarjeta", children=[
                     dcc.RadioItems(id="r-mapa", inline=True, className="radio", value="especies",
                                    options=[{"label": "Especies", "value": "especies"},
                                             {"label": "Endémicas", "value": "endemicas"},
                                             {"label": "En riesgo (NOM-059)", "value": "riesgo"},
                                             {"label": "Registros", "value": "registros"}]),
                     dcc.Graph(id="g-mapa", config=CONFIG, style={"height": "430px"}),
                     html.P("No se muestran registros marinos sin estado asignado "
                            "(disponibles con el filtro “Mar / sin estado”).", className="nota")]),
                 "i-mapa"),
        capitulo(3, "¿Cuáles están en riesgo?",
                 "Especies por categoría de la NOM-059-SEMARNAT. Toca una barra para filtrar por esa categoría.",
                 html.Div(className="tarjeta", children=[
                     dcc.Graph(id="g-riesgo", config=CONFIG, style={"height": "340px"})]),
                 "i-riesgo"),
        capitulo(4, "¿Cómo los hemos conocido?",
                 "Registros por año y tipo de evidencia. Arrastra sobre el gráfico para acotar los años de todo el panel.",
                 html.Div(className="tarjeta", children=[
                     dcc.RadioItems(id="r-tiempo", inline=True, className="radio", value="n",
                                    options=[{"label": "Número de registros", "value": "n"},
                                             {"label": "Proporción por tipo (%)", "value": "pct"}]),
                     dcc.Graph(id="g-tiempo", config={**CONFIG, "modeBarButtonsToRemove": ["lasso2d"]},
                               style={"height": "380px"})]),
                 "i-tiempo"),
        capitulo(5, "Las especies que necesitan tus ojos",
                 "Elige una vista, toca una especie (o búscala) y abre su ficha.",
                 html.Div(className="tarjeta dos-columnas", children=[
                     html.Div(children=[
                         dcc.RadioItems(id="r-ranking", inline=True, className="radio",
                                        value="olvidadas",
                                        options=[{"label": "Olvidadas", "value": "olvidadas"},
                                                 {"label": "Menos registradas", "value": "raras"},
                                                 {"label": "Más registradas", "value": "comunes"}]),
                         dcc.Graph(id="g-ranking", config=CONFIG, style={"height": "520px"}),
                     ]),
                     html.Div(className="ficha", children=[
                         dcc.Dropdown(id="f-especie", options=opciones_especie,
                                      placeholder="🔍 Buscar especie por nombre…"),
                         html.Div(id="ficha-cabecera"),
                         dcc.Graph(id="g-ficha-tiempo", config=CONFIG, style={"height": "200px"}),
                         dcc.Graph(id="g-ficha-estados", config=CONFIG, style={"height": "240px"}),
                     ]),
                 ]),
                 "i-ranking"),
        # ── Llamada a la acción ──
        html.Section(className="cta", children=[
            html.H2("Tu turno"),
            html.P(id="cta-texto"),
            html.A("Sube tu observación a NaturaLista →", href="https://www.naturalista.mx/",
                   target="_blank", className="btn-primario"),
        ]),
        html.Details(className="tabla-datos", children=[
            html.Summary("Ver los datos de las especies filtradas (tabla)"),
            html.Div(id="tabla"),
        ]),
    ]),
    html.Footer(children=[
        html.P(["Fuente: CONABIO, Sistema Nacional de Información sobre Biodiversidad (SNIB), "
                "ejemplares de mamíferos, corte 2026-03-01. Se incluyen solo registros en México, "
                "identificados a especie y no fósiles. Escenario y organización ficticios con fines "
                "académicos (examen UA2)."]),
    ]),
])

# ── Navegación entre páginas: / (panel general) y /pandemia (especial) ──
import pandemia  # noqa: E402  (necesita ESP, MOSAICO y ORDENES_ES ya cargados)

PANDEMIA = pandemia.registrar(app, ESP, MOSAICO, ORDENES_ES)
PAGINAS = [("/", "🗺️ Mamíferos de México", PANEL),
           ("/pandemia", "🏠 Cuando México se encerró", PANDEMIA)]

app.layout = html.Div([
    dcc.Location(id="url"),
    html.Nav(id="nav", className="nav"),
    html.Div(id="contenido"),
])
app.validation_layout = html.Div([dcc.Location(id="url"), html.Nav(id="nav"), html.Div(id="contenido"),
                                  PANEL, PANDEMIA])


@app.callback(Output("contenido", "children"), Output("nav", "children"), Input("url", "pathname"))
def enrutar(ruta):
    ruta = ruta if ruta in {r for r, _, _ in PAGINAS} else "/"
    nav = [dcc.Link(nombre, href=r, className="nav-link" + (" activa" if r == ruta else ""))
           for r, nombre, _ in PAGINAS]
    return next(pag for r, _, pag in PAGINAS if r == ruta), nav


# ─────────────────────────── 5. CALLBACKS ────────────────────────────
FILTROS = [Input("f-orden", "value"), Input("f-familia", "value"), Input("f-estado", "value"),
           Input("f-nom", "value"), Input("f-endemicas", "value"), Input("f-evidencia", "value"),
           Input("f-anios", "value")]


def a_dict(orden, familia, estado, nom, endemicas, evidencia, anios):
    return dict(orden=orden, familia=familia, estado=estado, nom=nom,
                endemicas=bool(endemicas), evidencia=evidencia or [], anios=tuple(anios))


@app.callback(Output("f-familia", "options"), Input("f-orden", "value"))
def opciones_familia(orden):
    d = ESP if not orden else ESP[ESP.orden == orden]
    return sorted(d.familia.unique())


# --- Interacciones de los gráficos que escriben en los filtros (drill-down) ---
@app.callback(
    Output("f-orden", "value"), Output("f-familia", "value"), Output("f-estado", "value"),
    Output("f-nom", "value"), Output("f-anios", "value"), Output("f-evidencia", "value"),
    Output("f-endemicas", "value"),
    Input("g-treemap", "clickData"), Input("g-mapa", "clickData"), Input("g-riesgo", "clickData"),
    Input("g-tiempo", "relayoutData"), Input("btn-limpiar", "n_clicks"),
    State("f-orden", "value"), State("f-familia", "value"), State("f-estado", "value"),
    State("f-nom", "value"),
    prevent_initial_call=True,
)
def clic_en_graficos(c_tree, c_mapa, c_riesgo, relayout, _limpiar, orden, familia, estado, nom):
    disparador = ctx.triggered_id
    sin_cambio = [no_update] * 7
    if disparador == "btn-limpiar":
        return None, None, None, None, [ANIO_MIN, ANIO_MAX], EVIDENCIAS, []

    if disparador == "g-treemap" and c_tree:
        nodo = c_tree["points"][0].get("id", "")      # "raiz" | "o/<orden>" | "f/<orden>/<familia>"
        partes = nodo.split("/")
        r = sin_cambio.copy()
        if partes[0] == "raiz":
            r[0], r[1] = None, None
        elif partes[0] == "o":
            # clic en el orden ya activo = subir un nivel (quitar filtro)
            r[0], r[1] = (None, None) if partes[1] == orden and not familia else (partes[1], None)
        elif partes[0] == "f":
            r[0], r[1] = partes[1], (None if partes[2] == familia else partes[2])
        return r

    if disparador == "g-mapa" and c_mapa:
        p = c_mapa["points"][0]
        e = CELDA_A_ESTADO.get((int(p["x"]), int(p["y"])))
        if e:
            r = sin_cambio.copy()
            r[2] = None if e == estado else e
            return r

    if disparador == "g-riesgo" and c_riesgo:
        cat = c_riesgo["points"][0]["y"]
        r = sin_cambio.copy()
        r[3] = None if cat == nom else cat
        return r

    if disparador == "g-tiempo" and relayout:
        r = sin_cambio.copy()
        if "xaxis.range[0]" in relayout:
            a0 = max(ANIO_MIN, int(float(str(relayout["xaxis.range[0]"])[:4])))
            a1 = min(ANIO_MAX, int(float(str(relayout["xaxis.range[1]"])[:4])))
            r[4] = [a0, a1]
            return r
        if relayout.get("xaxis.autorange"):
            r[4] = [ANIO_MIN, ANIO_MAX]
            return r
    return sin_cambio


@app.callback(
    Output("k-especies", "children"), Output("k-endemicas", "children"),
    Output("k-riesgo", "children"), Output("k-registros", "children"),
    Output("resumen-filtros", "children"), Output("cta-texto", "children"),
    Output("tabla", "children"),
    *FILTROS,
)
def actualizar_kpis(*args):
    f = a_dict(*args)
    d = filtrar(f)
    esp = ESP[ESP.esp_id.isin(d.esp_id.unique())]
    total = len(esp)
    end = int(esp.endemica.sum())
    riesgo = int((esp.nom059 != "Sin categoría").sum())

    chips = []
    etiquetas = {"orden": "Grupo", "familia": "Familia", "estado": "Estado", "nom": "Riesgo"}
    for k, et in etiquetas.items():
        if f[k]:
            v = ORDENES_ES.get(f[k], f[k]) if k == "orden" else f[k]
            chips.append(html.Span(f"{et}: {v}", className="chip"))
    if f["endemicas"]:
        chips.append(html.Span("Solo endémicas", className="chip"))
    if f["anios"] != (ANIO_MIN, ANIO_MAX):
        chips.append(html.Span(f"Años {f['anios'][0]}–{f['anios'][1]}", className="chip"))
    if set(f["evidencia"]) != set(EVIDENCIAS):
        chips.append(html.Span(f"Evidencia: {len(f['evidencia'])} de 4 tipos", className="chip"))
    resumen = [html.Span("Viendo: ", className="resumen-et")] + (
        chips or [html.Span("todo México, todos los mamíferos", className="chip chip-neutro")])

    # Llamada a la acción personalizada con el filtro de estado
    ult = d[d.anio > 0].groupby("esp_id").anio.max()
    olvidadas = int((ult < 2000).sum())
    lugar = f["estado"] or "México"
    cta = [f"En {lugar} hay ", html.Strong(f"{olvidadas} especies"),
           " de esta selección cuyo último registro es anterior al año 2000. "
           "No significa que hayan desaparecido: significa que nadie ha vuelto a documentarlas. "
           "Una foto con fecha y ubicación es un dato científico."]

    # Tabla accesible (alternativa textual a los gráficos)
    reg = d.groupby("esp_id").agg(registros=("n", "sum"), ultimo=("anio", "max"))
    t = esp.merge(reg, left_on="esp_id", right_index=True).sort_values("registros", ascending=False)
    filas = [html.Tr([html.Td(r.nombre_comun), html.Td(html.I(r.especie)), html.Td(r.orden_es),
                      html.Td("Sí" if r.endemica else "No"), html.Td(r.nom059),
                      html.Td(f"{r.registros:,}"), html.Td(r.ultimo or "—")])
             for r in t.head(100).itertuples()]
    tabla = html.Table(className="tabla", children=[
        html.Thead(html.Tr([html.Th(h) for h in
                            ["Nombre común", "Especie", "Grupo", "Endémica", "NOM-059",
                             "Registros", "Último año"]])),
        html.Tbody(filas)]) if filas else html.P("Sin especies.")
    nota = html.P(f"Mostrando {min(100, len(t))} de {len(t)} especies.", className="nota")

    return (f"{total:,}", f"{end:,}", f"{riesgo:,}", f"{int(d.n.sum()):,}",
            resumen, cta, [nota, tabla])


@app.callback(Output("g-treemap", "figure"), Output("i-treemap", "children"),
              Input("r-treemap", "value"), *FILTROS)
def grafico_treemap(metrica, *args):
    f = a_dict(*args)
    d = filtrar(f, omitir=("orden", "familia"))
    if d.empty:
        return vacio(), ""
    if metrica == "especies":
        g = d.groupby(["orden", "orden_es", "familia"]).esp_id.nunique().rename("v").reset_index()
    else:
        g = d.groupby(["orden", "orden_es", "familia"]).n.sum().rename("v").reset_index()
    go_ = g.groupby(["orden", "orden_es"]).v.sum().reset_index()
    total = go_.v.sum()

    ids = ["raiz"] + [f"o/{o}" for o in go_.orden] + [f"f/{r.orden}/{r.familia}" for r in g.itertuples()]
    labels = ["Mamíferos"] + list(go_.orden_es) + list(g.familia)
    parents = [""] + ["raiz"] * len(go_) + [f"o/{o}" for o in g.orden]
    values = [total] + list(go_.v) + list(g.v)
    custom = [["raiz", None]] + [["orden", o] for o in go_.orden] + [["familia", fa] for fa in g.familia]
    # Resaltado del filtro activo: lo no seleccionado se atenúa
    paleta_orden = ["#16805F", "#2F8F6F", "#4C9F80", "#6AAE91", "#87BCA2", "#A2C9B3",
                    "#BCD6C4", "#7C9A6D", "#93A97E", "#AAB98F", "#C0C8A2", "#D2D6B5", "#E0E2C8"]
    col_o = {o: paleta_orden[i % len(paleta_orden)] for i, o in enumerate(go_.sort_values("v", ascending=False).orden)}
    colores = [C["superficie"]]
    for o in go_.orden:
        colores.append(col_o[o] if not f["orden"] or o == f["orden"] else "#E4DED1")
    for r in g.itertuples():
        activo = (not f["orden"] or r.orden == f["orden"]) and (not f["familia"] or r.familia == f["familia"])
        colores.append(col_o[r.orden] if activo else "#E4DED1")

    fig = go.Figure(go.Treemap(
        ids=ids, labels=labels, parents=parents, values=values, customdata=custom,
        branchvalues="total", marker=dict(colors=colores, line=dict(color=C["superficie"], width=2)),
        textfont=dict(family=FUENTE_TEXTO, color="white"),
        texttemplate="<b>%{label}</b><br>%{value:,}", maxdepth=2,
        # Si hay un orden filtrado, el treemap "entra" a ese orden y muestra sus familias
        level=f"o/{f['orden']}" if f["orden"] and f"o/{f['orden']}" in ids else "raiz",
        hovertemplate="<b>%{label}</b><br>%{value:,} " + metrica +
                      "<br>%{percentRoot:.1%} del total<extra></extra>",
        pathbar=dict(visible=False),
    ))
    fig.update_layout(template=PLANTILLA, uniformtext=dict(minsize=11, mode="hide"))

    unidad = "especies" if metrica == "especies" else "registros"
    if f["orden"] and f["orden"] in set(g.orden):
        # Dentro de un orden, el insight habla de sus familias
        fam = g[g.orden == f["orden"]].sort_values("v", ascending=False)
        nombre_o = ORDENES_ES.get(f["orden"], f["orden"])
        sub = fam.v.sum()
        return fig, (f"{nombre_o}: {sub:,} {unidad} en {len(fam)} familias. La familia "
                     f"{fam.familia.iat[0]} aporta {pct(fam.v.iat[0], sub)} del total. "
                     "Toca una familia para ver dónde viven y cuáles están en riesgo.")
    top2 = go_.nlargest(2, "v")
    share = top2.v.sum() / total
    texto = (f"{top2.orden_es.iat[0]} y {top2.orden_es.iat[1].lower()} suman el {share:.0%} de "
             f"{'las especies' if metrica == 'especies' else 'los registros'}: los mamíferos de "
             "México son, sobre todo, pequeños y nocturnos.") if len(top2) == 2 else ""
    return fig, texto


@app.callback(Output("g-mapa", "figure"), Output("i-mapa", "children"),
              Input("r-mapa", "value"), *FILTROS)
def grafico_mapa(metrica, *args):
    f = a_dict(*args)
    d = filtrar(f, omitir=("estado",))
    d = d[d.estado.isin(MOSAICO)]
    if d.empty:
        return vacio(), ""
    if metrica == "registros":
        s = d.groupby("estado").n.sum()
    elif metrica == "endemicas":
        s = d[d.endemica].groupby("estado").esp_id.nunique()
    elif metrica == "riesgo":
        s = d[d.nom059 != "Sin categoría"].groupby("estado").esp_id.nunique()
    else:
        s = d.groupby("estado").esp_id.nunique()
    s = s.reindex(list(MOSAICO), fill_value=0)

    filas, cols = 5, 10
    z = [[None] * cols for _ in range(filas)]
    texto = [[""] * cols for _ in range(filas)]
    nombres = [[""] * cols for _ in range(filas)]
    for e, (ab, c, r) in MOSAICO.items():
        z[r][c] = int(s[e])
        texto[r][c] = f"<b>{ab}</b><br>{int(s[e]):,}"
        nombres[r][c] = e
    fig = go.Figure(go.Heatmap(
        z=z, x=list(range(cols)), y=list(range(filas)), text=texto, customdata=nombres,
        texttemplate="%{text}", textfont=dict(size=12, family=FUENTE_TEXTO),
        colorscale=VERDES, xgap=4, ygap=4, showscale=True,
        colorbar=dict(thickness=10, len=0.7, outlinewidth=0, tickfont_size=11),
        hovertemplate="<b>%{customdata}</b><br>%{z:,}<extra></extra>", hoverongaps=False,
    ))
    if f["estado"] in MOSAICO:
        _, c, r = MOSAICO[f["estado"]]
        fig.add_shape(type="rect", x0=c - 0.5, x1=c + 0.5, y0=r - 0.5, y1=r + 0.5,
                      line=dict(color=C["ocre"], width=4))
    fig.update_layout(template=PLANTILLA)
    fig.update_xaxes(visible=False, range=[-0.6, cols - 0.4])
    fig.update_yaxes(visible=False, autorange="reversed", scaleanchor="x")

    etiqueta = {"especies": "especies", "endemicas": "especies endémicas",
                "riesgo": "especies en riesgo", "registros": "registros"}[metrica]
    top = s.nlargest(2)
    bajo = s[s > 0].nsmallest(1)
    txt = (f"{top.index[0]} ({top.iat[0]:,}) y {top.index[1]} ({top.iat[1]:,}) encabezan en "
           f"{etiqueta}; {bajo.index[0]} queda al final con {bajo.iat[0]:,}. "
           "Más registros no siempre es más diversidad: también refleja dónde se ha buscado.")
    return fig, txt


@app.callback(Output("g-riesgo", "figure"), Output("i-riesgo", "children"), *FILTROS)
def grafico_riesgo(*args):
    f = a_dict(*args)
    d = filtrar(f, omitir=("nom",))
    if d.empty:
        return vacio(), ""
    esp = ESP[ESP.esp_id.isin(d.esp_id.unique())]
    t = esp.groupby(["nom059", "endemica"]).size().unstack(fill_value=0).reindex(NOM_ORDEN, fill_value=0)
    for col in (True, False):
        if col not in t:
            t[col] = 0
    fig = go.Figure()
    for endem, nombre, opac in ((True, "Endémicas de México", 1.0), (False, "También fuera de México", 0.55)):
        colores = [NOM_COL[c] if not f["nom"] or c == f["nom"] else "#E4DED1" for c in t.index]
        fig.add_bar(y=t.index, x=t[endem], name=nombre, orientation="h",
                    marker=dict(color=colores, opacity=opac, line=dict(color=C["superficie"], width=2),
                                pattern=dict(shape="" if endem else "/", fgcolor="white", size=6)),
                    text=t[endem].where(t[endem] > 0, ""), textposition="inside",
                    insidetextanchor="middle",
                    textfont=dict(color="white" if endem else C["tinta"], size=12),
                    hovertemplate="<b>%{y}</b><br>" + nombre + ": %{x}<extra></extra>")
    fig.update_layout(template=PLANTILLA, barmode="stack", bargap=0.3,
                      legend=dict(orientation="h", y=1.12, x=0),
                      margin=dict(l=10, r=10, t=40, b=50))
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)", automargin=True)
    fig.update_xaxes(title_text="Número de especies")

    endem = esp[esp.endemica]
    en_riesgo_end = (endem.nom059 != "Sin categoría").sum()
    no_end = esp[~esp.endemica]
    txt = (f"{pct(en_riesgo_end, len(endem))} de las especies endémicas está en alguna categoría de riesgo, "
           f"frente a {pct((no_end.nom059 != 'Sin categoría').sum(), len(no_end))} de las que también viven en otros países. "
           "Si desaparecen aquí, desaparecen del planeta.") if len(endem) else ""
    return fig, txt


@app.callback(Output("g-tiempo", "figure"), Output("i-tiempo", "children"),
              Input("r-tiempo", "value"), *FILTROS)
def grafico_tiempo(modo, *args):
    f = a_dict(*args)
    d = filtrar(f, omitir=("anios",))
    d = d[(d.anio >= ANIO_MIN)]
    if d.empty:
        return vacio(), ""
    t = d.pivot_table(index="anio", columns="evidencia", values="n", aggfunc="sum", fill_value=0)
    t = t.reindex(range(ANIO_MIN, ANIO_MAX + 1), fill_value=0)
    fig = go.Figure()
    for ev in EVIDENCIAS:
        if ev in t and t[ev].sum() > 0:
            fig.add_scatter(x=t.index, y=t[ev], name=ev, mode="lines", stackgroup="uno",
                            groupnorm="percent" if modo == "pct" else "",
                            line=dict(width=1.5, color=EVIDENCIA_COL[ev]),
                            hovertemplate=ev + (": %{y:.0f} %<extra></extra>" if modo == "pct" else ": %{y:,}<extra></extra>"))
    a0, a1 = f["anios"]
    if (a0, a1) != (ANIO_MIN, ANIO_MAX):
        fig.add_vrect(x0=a0, x1=a1, fillcolor=C["ocre"], opacity=0.08, line_width=0)
    fig.update_layout(template=PLANTILLA, hovermode="x unified", dragmode="zoom",
                      legend=dict(orientation="h", y=1.12, x=0),
                      margin=dict(l=10, r=10, t=40, b=10))
    fig.update_yaxes(title_text="% de registros del año" if modo == "pct" else "Registros por año",
                     fixedrange=True, automargin=True)
    fig.update_xaxes(range=[a0 - 0.5, a1 + 0.5] if (a0, a1) != (ANIO_MIN, ANIO_MAX) else None)

    obs = t.get("Observación en campo", pd.Series(0, index=t.index))
    mus = t.get("Ejemplar de museo", pd.Series(0, index=t.index))
    reciente = t.loc[2015:].sum()
    if reciente.sum() > 0:
        ganador = reciente.idxmax()
        txt = (f"Durante el siglo XX, los museos construyeron el conocimiento ({int(mus.loc[:1999].sum()):,} ejemplares). "
               f"Desde 2015, la evidencia dominante es “{ganador.lower()}” ({pct(reciente.max(), reciente.sum())} de los registros): "
               f"{int(obs.loc[2015:].sum()):,} observaciones, muchas hechas con un celular.")
    else:
        txt = "No hay registros recientes (2015 en adelante) para esta selección: una oportunidad para la ciencia ciudadana."
    return fig, txt


@app.callback(Output("g-ranking", "figure"), Output("i-ranking", "children"),
              Input("r-ranking", "value"), *FILTROS)
def grafico_ranking(vista, *args):
    f = a_dict(*args)
    d = filtrar(f)
    if d.empty:
        return vacio(), ""
    g = d.groupby("esp_id").agg(registros=("n", "sum"), ultimo=("anio", "max")).reset_index()
    g = g.merge(ESP, on="esp_id")
    if vista in ("olvidadas", "raras"):
        g = g[~g.exotica]          # las especies exóticas no forman parte de la historia de conservación
    if vista == "olvidadas":
        g = g[g.ultimo > 0]
        g["valor"] = ANIO_MAX - g.ultimo
        g = g.sort_values(["valor", "registros"], ascending=[False, True]).head(15)
        eje, fmt = "Años desde el último registro", "%{x} años (último: %{customdata[2]})"
    elif vista == "raras":
        g["valor"] = g.registros
        g = g.sort_values("registros").head(15)
        eje, fmt = "Registros totales", "%{x:,} registros"
    else:
        g["valor"] = g.registros
        g = g.sort_values("registros", ascending=False).head(15)
        eje, fmt = "Registros totales", "%{x:,} registros"
    g = g.iloc[::-1]
    etiquetas = [f"{n[:28]}{'…' if len(n) > 28 else ''}{' ★' if e else ''}"
                 for n, e in zip(g.nombre_comun, g.endemica)]
    fig = go.Figure(go.Bar(
        y=etiquetas, x=g.valor, orientation="h",
        marker=dict(color=[NOM_COL[c] for c in g.nom059], line=dict(color=C["tinta"], width=0.5)),
        customdata=list(zip(g.esp_id, g.especie, g.ultimo, g.nom059)),
        hovertemplate="<b>%{y}</b><br><i>%{customdata[1]}</i><br>" + fmt +
                      "<br>NOM-059: %{customdata[3]}<extra></extra>",
    ))
    fig.update_layout(template=PLANTILLA, bargap=0.25, margin=dict(l=10, r=20, t=10, b=40))
    fig.update_xaxes(title_text=eje)
    fig.update_yaxes(gridcolor="rgba(0,0,0,0)", tickfont_size=12, automargin=True)

    texto = ("Color = categoría de riesgo NOM-059 · ★ = endémica. ")
    if vista == "olvidadas" and len(g):
        r = g.iloc[-1]
        nombre = r.especie if r.nombre_comun == r.especie else f"{r.nombre_comun.capitalize()} ({r.especie})"
        if r.extinta or r.iucn == "EX" or r.nom059.startswith("Probablemente"):
            texto += (f"{nombre} no se registra desde {r.ultimo} y se considera extinta: "
                      "ese es el final que queremos evitar para las demás.")
        else:
            texto += (f"{nombre} no se registra desde {r.ultimo}. "
                      "¿Seguirá ahí? Solo hay una forma de saberlo.")
    return fig, texto


@app.callback(Output("f-especie", "value"), Input("g-ranking", "clickData"), prevent_initial_call=True)
def clic_ranking(c):
    return int(c["points"][0]["customdata"][0]) if c else no_update


def insignia(texto, clase):
    return html.Span(texto, className=f"insignia {clase}")


@app.callback(Output("ficha-cabecera", "children"), Output("g-ficha-tiempo", "figure"),
              Output("g-ficha-estados", "figure"), Input("f-especie", "value"), Input("f-estado", "value"))
def ficha_especie(esp_id, estado_sel):
    if esp_id is None:
        msg = vacio("Toca una barra del ranking o busca una especie para ver su ficha.")
        return html.Div(className="ficha-vacia", children=[
            html.P("🦊 Ficha de especie"),
            html.P("Aquí verás su estatus de conservación, cuándo se ha registrado y en qué estados.")
        ]), msg, vacio("")
    e = ESP[ESP.esp_id == esp_id].iloc[0]
    d = DF[DF.esp_id == esp_id]
    insignias = []
    if e.endemica:
        insignias.append(insignia("★ Endémica de México", "ins-endemica"))
    insignias.append(insignia(f"NOM-059: {e.nom059}", "ins-nom"))
    if e.iucn:
        insignias.append(insignia(f"UICN: {e.iucn}", "ins-neutra"))
    if e.cites:
        insignias.append(insignia(f"CITES Apéndice {e.cites}", "ins-neutra"))
    if e.exotica:
        insignias.append(insignia("Exótica", "ins-neutra"))
    ult = int(d[d.anio > 0].anio.max()) if (d.anio > 0).any() else None
    cab = html.Div(children=[
        html.H3(e.nombre_comun.capitalize()),
        html.P(html.I(e.especie), className="cientifico"),
        html.P(f"{e.orden_es} · familia {e.familia} · {e.ambiente.lower()}", className="nota"),
        html.Div(insignias, className="insignias"),
        html.P([html.Strong(f"{int(d.n.sum()):,} registros"),
                f" en {d[d.estado.isin(MOSAICO)].estado.nunique()} estados · último registro: {ult or 'sin fecha'}"]),
    ])
    t = d[d.anio >= ANIO_MIN].groupby("anio").n.sum().reindex(range(ANIO_MIN, ANIO_MAX + 1), fill_value=0)
    f1 = go.Figure(go.Bar(x=t.index, y=t.values, marker_color=C["bosque"],
                          hovertemplate="%{x}: %{y:,} registros<extra></extra>"))
    f1.update_layout(template=PLANTILLA, margin=dict(l=10, r=10, t=30, b=10), bargap=0,
                     title=dict(text="Registros por año", font=dict(size=13), x=0, y=0.97))
    f1.update_yaxes(fixedrange=True)

    s = d.groupby("estado").n.sum().sort_values(ascending=False).head(8).iloc[::-1]
    col = [C["ocre"] if st == estado_sel else "#9CC9AE" for st in s.index]
    f2 = go.Figure(go.Bar(y=s.index, x=s.values, orientation="h", marker_color=col,
                          hovertemplate="%{y}: %{x:,} registros<extra></extra>"))
    f2.update_layout(template=PLANTILLA, margin=dict(l=10, r=10, t=30, b=10),
                     title=dict(text="Estados con más registros", font=dict(size=13), x=0, y=0.97))
    f2.update_yaxes(gridcolor="rgba(0,0,0,0)", automargin=True)
    return cab, f1, f2


if __name__ == "__main__":
    app.run(debug=True, port=8050)
