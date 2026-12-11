"""
Página especial: «Cuando México se encerró, dejamos de ver»
¿Qué les pasó a los registros de mamíferos durante la pandemia de COVID-19?

Se monta en app.py como segunda página (ruta /pandemia) con `registrar(app, ...)`.
Datos: data/pandemia.parquet (especie x estado x año x mes x fuente, 2015-2024),
generado por data/prep.py.

Idea central: los registros miden a quien observa, no a los animales.
Dos comparaciones:
  · Primavera del encierro (marzo-junio 2020) contra la misma primavera de 2019: aísla el efecto del
    confinamiento sin mezclarlo con la estación del año ni con el crecimiento de la ciencia ciudadana.
  · Ventanas de dos años (Antes 2018-19 · Encierro 2020-21 · Después 2022-23) para la tendencia larga.

Estructura
    1. Paleta y constantes
    2. Datos y utilidades
    3. Layout (héroe + barra de selección + 6 pasos + cierre)
    4. Callbacks (selección cruzada: clic en mapa, grupos, fuentes y especies)
"""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, State, ctx, dcc, html, no_update

BASE = Path(__file__).resolve().parent

# ─────────────────────────── 1. PALETA ────────────────────────────
# Fuentes de datos (categórica, orden fijo). Validada con dataviz/validate_palette.js
# sobre #FFFDF8: CVD ΔE 12.6, visión normal ΔE 28.1 → PASA. Naranja y aqua tienen
# contraste < 3:1, por eso siempre van con leyenda y etiqueta directa.
FUENTES = ["Ciencia ciudadana", "Monitoreo NEM (Chiapas)", "Museos y colecciones",
           "Otros estudios y cámaras"]
FUENTE_COL = dict(zip(FUENTES, ["#257DE0", "#F47230", "#00B894", "#6A4CE2"]))
FUENTE_ICONO = dict(zip(FUENTES, ["📱", "🌳", "🏛️", "📷"]))
FUENTE_DESC = {
    FUENTES[0]: "Fotos que sube la gente a NaturaLista (iNaturalist) y Happywhale",
    FUENTES[1]: "Un solo proyecto de monitoreo de Natura y Ecosistemas Mexicanos en la selva de Chiapas",
    FUENTES[2]: "Ejemplares guardados en museos y citas en publicaciones",
    FUENTES[3]: "Otros estudios de campo y cámaras trampa",
}
P = {  # colores de la página
    "tinta": "#1F2A24", "suave": "#5E6B63", "reticula": "#ECE6DA", "superficie": "#FFFDF8",
    "encierro": "#D6336C",          # frambuesa: el periodo de encierro en toda la página
    "encierro_banda": "rgba(214, 51, 108, 0.10)",
    "jornada_banda": "rgba(214, 51, 108, 0.22)",
    "gris_anio": "#C9C2B4", "gris_2019": "#6F6A60",
    "endemica": "#E0A100", "no_endemica": "#E3DDD1",
    "cayo": "#B8413A", "subio": "#2B6CB0",
}
# Divergente: rojo ladrillo (cayó) ↔ gris neutro ↔ azul (subió)
DIVERGENTE = [[0, "#8E2B24"], [0.25, "#D9776A"], [0.5, "#EEEAE2"], [0.75, "#7FA6D6"], [1, "#1F4E8C"]]

PERIODOS = {"Antes": (2018, 2019), "Encierro": (2020, 2021), "Después": (2022, 2023)}
PERIODO_DESC = {"Antes": "2018–2019", "Encierro": "2020–2021", "Después": "2022–2023"}
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
EMOJI = {
    "Roedores": "🐭", "Murciélagos": "🦇", "Carnívoros": "🦊", "Musarañas y topos": "🐁",
    "Ballenas y delfines": "🐋", "Venados y pecaríes": "🦌", "Conejos y liebres": "🐰",
    "Tlacuaches": "🐀", "Monos": "🐒", "Osos hormigueros": "🐜", "Tapires y caballos": "🐴",
    "Armadillos": "🛡️", "Manatíes": "🌊",
}
FUENTE_TITULO = "Fraunces, Georgia, serif"
FUENTE_TEXTO = "'Nunito Sans', 'Segoe UI', sans-serif"
CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}

PLANTILLA = go.layout.Template(layout=dict(
    font=dict(family=FUENTE_TEXTO, color=P["tinta"], size=13),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=10, t=10, b=10),
    xaxis=dict(gridcolor=P["reticula"], zeroline=False, linecolor=P["reticula"], fixedrange=True),
    yaxis=dict(gridcolor=P["reticula"], zeroline=False, linecolor=P["reticula"], fixedrange=True,
               automargin=True),
    hoverlabel=dict(bgcolor="white", font=dict(family=FUENTE_TEXTO, color=P["tinta"]),
                    bordercolor=P["reticula"]),
    legend=dict(orientation="h", y=-0.18, font_size=12),
))

PD = None          # tabla ancha (se llena en registrar)
MOSAICO = {}


def fmt(n) -> str:
    return f"{int(round(n)):,}"


def cambio(antes, despues):
    """% de cambio; None si la base es muy pequeña para compararla con honestidad."""
    if antes < 20:
        return None
    return (despues - antes) / antes * 100


def signo(p) -> str:
    return "sin datos suficientes" if p is None or pd.isna(p) else f"{p:+.0f} %".replace("-", "−")


def filtrar(estado=None, grupo=None, fuentes=None, omitir=()):
    d = PD
    if estado and "estado" not in omitir:
        d = d[d.estado == estado]
    if grupo and "grupo" not in omitir:
        d = d[d.orden_es == grupo]
    if fuentes is not None and "fuentes" not in omitir:
        d = d[d.fuente.isin(fuentes)]
    return d


PRIMAVERA = (3, 6)  # marzo-junio: Jornada de Sana Distancia y primeras semanas del semáforo


def primavera(d, col):
    """Registros de marzo-junio 2019 (columna Antes) y 2020 (columna Encierro) por `col`."""
    cols = col if isinstance(col, list) else [col]
    v = d[d.anio.isin([2019, 2020]) & d.mes.between(*PRIMAVERA)]
    t = v.groupby(cols + ["anio"], observed=True).n.sum().unstack(fill_value=0)
    t = t.reindex(columns=[2019, 2020], fill_value=0)
    t.columns = ["Antes", "Encierro"]
    return t


def por_periodo(d, col=None):
    if col is None:
        return d.groupby("periodo", observed=True).n.sum().reindex(PERIODOS, fill_value=0)
    return d.groupby([col, "periodo"], observed=True).n.sum().unstack(fill_value=0).reindex(
        columns=list(PERIODOS), fill_value=0)


def vacia(msg="No hay registros con esta selección.\nPrueba quitando algún filtro."):
    fig = go.Figure()
    fig.add_annotation(text=msg.replace("\n", "<br>"), showarrow=False, font=dict(size=15, color=P["suave"]),
                       x=0.5, y=0.5, xref="paper", yref="paper")
    fig.update_layout(template=PLANTILLA, xaxis_visible=False, yaxis_visible=False)
    return fig


def contexto(estado, grupo):
    partes = []
    if grupo:
        partes.append(f"{EMOJI.get(grupo, '')} {grupo.lower()}".strip())
    if estado:
        partes.append(f"en {estado}")
    return " ".join(partes)


# ─────────────────────────── 3. LAYOUT ────────────────────────────

def paso(num, color, titulo, pregunta, pista, id_insight, cuerpo):
    return html.Section(className="pd-paso", style={"--acento": color}, children=[
        html.Div(className="pd-paso-enc", children=[
            html.Span(str(num), className="pd-num"),
            html.Div(children=[
                html.H2(titulo),
                html.P(pregunta, className="pd-pregunta"),
            ]),
        ]),
        html.P(id=id_insight, className="pd-insight"),
        html.P(["👆 ", pista], className="pd-pista"),
        cuerpo,
    ])


def dato(id_, etiqueta, color):
    return html.Div(className="pd-dato", style={"--acento": color}, children=[
        html.Div(id=id_, className="pd-dato-valor"),
        html.Div(etiqueta, className="pd-dato-etiqueta"),
    ])


def pildora(f):
    return {"label": html.Span([html.I(style={"background": FUENTE_COL[f]}), f" {FUENTE_ICONO[f]} {f}"],
                               title=FUENTE_DESC[f]),
            "value": f}


def construir_layout(opciones_estado, opciones_grupo):
    return html.Div(className="pagina pd", children=[
        html.Header(className="pd-heroe", children=[
            html.P("#MamíferosDeMiEstado · Especial de datos", className="kicker pd-kicker"),
            html.H1(["Cuando México se encerró, ", html.Em("dejamos de ver")]),
            html.P(className="bajada", children=[
                "En la primavera de 2020 casi todo el país se quedó en casa. ¿Qué pasó con los "
                "registros de mamíferos? Explora la página a tu ritmo: toca estados, grupos de "
                "animales, colores y especies, y todo se actualiza contigo."]),
            html.Div(className="pd-datos", children=[
                dato("pd-k-abril", "registros ciudadanos en la primavera del encierro (mar–jun 2020) frente a la de 2019",
                     P["encierro"]),
                dato("pd-k-nem", "del aumento de 2020–2021 lo aportó un solo proyecto en Chiapas", FUENTE_COL[FUENTES[1]]),
                dato("pd-k-end", "de cada 100 mamíferos que fotografía la gente son endémicos", P["endemica"]),
            ]),
            html.Div(className="pd-periodos", children=[
                html.Span([html.B("Antes"), " 2018–2019"], className="pd-per pd-per-antes"),
                html.Span("→", className="pd-flecha"),
                html.Span([html.B("Encierro"), " 2020–2021"], className="pd-per pd-per-encierro"),
                html.Span("→", className="pd-flecha"),
                html.Span([html.B("Después"), " 2022–2023"], className="pd-per pd-per-despues"),
                html.Span("Para medir el golpe del encierro comparamos la primavera de 2020 (marzo–junio) con la "
                          "de 2019: los mismos meses, para que no influya la estación del año. Para la tendencia "
                          "larga usamos ventanas de dos años.", className="pd-per-nota"),
            ]),
        ]),
        # ── Barra de selección (fija) ──
        html.Div(className="pd-barra", children=[
            html.Div(className="pd-control pd-control-fuentes", children=[
                html.Label("¿De quién son los registros?"),
                dcc.Checklist(id="pd-fuentes", options=[pildora(f) for f in FUENTES], value=[FUENTES[0]],
                              className="pd-pildoras", inline=True),
            ]),
            html.Div(className="pd-control", children=[
                html.Label("Estado"),
                dcc.Dropdown(id="pd-estado", options=opciones_estado, placeholder="🇲🇽 Todo México"),
            ]),
            html.Div(className="pd-control", children=[
                html.Label("Grupo de animales"),
                dcc.Dropdown(id="pd-grupo", options=opciones_grupo, placeholder="🐾 Todos"),
            ]),
            html.Button("↺ Empezar de nuevo", id="pd-reset", className="btn-secundario pd-reset"),
            html.Div(id="pd-resumen", className="pd-resumen"),
        ]),
        # ── Paso 1: mes a mes ──
        paso(1, P["encierro"], "La primavera en silencio",
             "Mes por mes, ¿cuántos mamíferos se registraron antes, durante y después del encierro?",
             "Cambia la vista con los botones. Pasa el mouse sobre las líneas para ver cada mes.",
             "pd-i-mes",
             html.Div(className="tarjeta", children=[
                 dcc.RadioItems(id="pd-vista-mes", className="radio", inline=True, value="anio", options=[
                     {"label": "📅 Año contra año", "value": "anio"},
                     {"label": "📈 Línea del tiempo completa", "value": "linea"}]),
                 dcc.Graph(id="pd-g-mes", config=CONFIG, style={"height": "400px"}),
                 html.P("Banda rosa intensa: Jornada Nacional de Sana Distancia (23 de marzo – 30 de mayo de 2020). "
                        "Abril suele tener un pico en algunos años, probablemente por el reto ciudadano anual "
                        "City Nature Challenge; por eso comparamos toda la primavera y no un solo mes.",
                        className="nota"),
             ])),
        # ── Paso 2: quién ──
        paso(2, FUENTE_COL[FUENTES[1]], "¿Quién siguió saliendo?",
             "Cada color es un tipo de fuente. Si solo ves el total, parece que en 2020 hubo un boom…",
             "Activa el interruptor para quitar el proyecto de Chiapas. Toca un color para ver solo esa fuente en toda la página.",
             "pd-i-quien",
             html.Div(className="tarjeta", children=[
                 dcc.Checklist(id="pd-sin-nem", className="pd-switch", value=[], options=[
                     {"label": " 🔍 Quitar el proyecto de monitoreo de Chiapas", "value": "si"}]),
                 dcc.Graph(id="pd-g-quien", config=CONFIG, style={"height": "380px"}),
                 html.Div(className="pd-leyenda-fuentes", children=[
                     html.Div([html.I(style={"background": FUENTE_COL[f]}),
                               html.B(f"{FUENTE_ICONO[f]} {f}"), html.Span(FUENTE_DESC[f])])
                     for f in FUENTES]),
             ])),
        # ── Paso 3 y 4: dónde y a quién ──
        html.Div(className="pd-dos", children=[
            paso(3, P["subio"], "¿Dónde dejamos de ver?",
                 "Cambio de registros en la primavera del encierro (mar–jun 2020) contra la de 2019.",
                 "Toca un estado para ver solo ese estado en toda la página. Tócalo otra vez para quitarlo.",
                 "pd-i-mapa",
                 html.Div(className="tarjeta", children=[
                     dcc.Graph(id="pd-g-mapa", config=CONFIG, style={"height": "390px"}),
                     html.Div(className="pd-escala", children=[
                         html.Span("▼ Cayó", style={"color": P["cayo"]}),
                         html.Div(className="pd-escala-barra"),
                         html.Span("Subió ▲", style={"color": P["subio"]}),
                         html.Span("▦ gris claro = muy pocos registros para comparar", className="nota")]),
                 ])),
            paso(4, "#8A5A2B", "¿A quién dejamos de ver?",
                 "Cambio por grupo de animales: primavera 2020 contra primavera 2019.",
                 "Toca una barra para ver solo ese grupo de animales.",
                 "pd-i-grupos",
                 html.Div(className="tarjeta", children=[
                     dcc.Graph(id="pd-g-grupos", config=CONFIG, style={"height": "430px"}),
                 ])),
        ]),
        # ── Paso 5: endémicos ──
        paso(5, P["endemica"], "¿Y los que solo viven en México?",
             "Imagina 100 registros. ¿Cuántos son de especies endémicas, que no existen en ningún otro país?",
             "Cambia de periodo y mira cómo se mueven los cuadritos dorados.",
             "pd-i-end",
             html.Div(className="tarjeta pd-end", children=[
                 html.Div(children=[
                     dcc.RadioItems(id="pd-periodo", className="radio", inline=True, value="Encierro", options=[
                         {"label": f"{p} ({PERIODO_DESC[p]})", "value": p} for p in PERIODOS]),
                     dcc.Graph(id="pd-g-waffle", config=CONFIG, style={"height": "360px"}),
                 ]),
                 html.Div(id="pd-end-lista", className="pd-end-lista"),
             ])),
        # ── Paso 6: especies ──
        paso(6, "#2E8B57", "Las especies que más cambiaron",
             "¿Qué mamíferos desaparecieron del radar en la primavera del encierro y cuáles se vieron más?",
             "Elige una lista y toca una especie para ver su historia año por año.",
             "pd-i-esp",
             html.Div(className="tarjeta pd-especies", children=[
                 html.Div(children=[
                     dcc.RadioItems(id="pd-rank", className="radio", inline=True, value="cayo", options=[
                         {"label": "📉 Se dejaron de ver", "value": "cayo"},
                         {"label": "📈 Se vieron más", "value": "subio"}]),
                     dcc.Graph(id="pd-g-rank", config=CONFIG, style={"height": "430px"}),
                 ]),
                 html.Div(id="pd-ficha", className="pd-ficha"),
             ])),
        # ── Cierre ──
        html.Section(className="pd-cierre", children=[
            html.H2("Lo que aprendimos"),
            html.Div(className="pd-aprendizajes", children=[
                html.Div([html.Span("1"), html.P([html.B("Cuando nadie sale, nadie registra. "),
                         "El encierro se nota como un hueco en abril y mayo de 2020, sobre todo en las ciudades."])]),
                html.Div([html.Span("2"), html.P([html.B("Un total puede engañar. "),
                         "El “boom” de 2020–2021 viene casi todo de un solo proyecto en la selva de Chiapas."])]),
                html.Div([html.Span("3"), html.P([html.B("Los endémicos siguen escondidos. "),
                         "Son pocos en las fotos de la gente: ahí es donde más falta mirar."])]),
            ]),
            html.P(className="pd-advertencia", children=[
                "⚠️ Ojo: estos datos cuentan ", html.B("cuántas veces alguien registró"), " un mamífero, no cuántos "
                "animales había. No podemos saber si los animales “salieron más” durante el encierro; sí podemos "
                "ver que nosotros dejamos de mirar."]),
            html.A("Ayuda a llenar el hueco: sube tu observación a NaturaLista →", href="https://www.naturalista.mx/",
                   target="_blank", className="btn-primario"),
        ]),
        html.Details(className="tabla-datos", children=[
            html.Summary("Ver los números de la selección actual (tabla)"),
            html.Div(id="pd-tabla"),
        ]),
        html.Footer(children=[html.P(
            "Fuente: CONABIO, SNIB, ejemplares de mamíferos (corte 2026-03-01), registros en México de 2015 a 2024 "
            "identificados a especie. Ciencia ciudadana = NaturaLista/iNaturalist y Happywhale. Endémica = marcada así "
            "por el SNIB a nivel especie. Escenario ficticio con fines académicos (examen UA2).")]),
    ])


# ─────────────────────────── 4. CALLBACKS ────────────────────────────

def registrar(app, esp, mosaico, ordenes_es):
    """Carga los datos, registra los callbacks y devuelve el layout de la página."""
    global PD, MOSAICO
    MOSAICO = mosaico
    pan = pd.read_parquet(BASE / "data" / "pandemia.parquet")
    e = esp[["esp_id", "especie", "nombre_comun", "orden", "endemica", "exotica"]].copy()
    e["orden_es"] = e.orden.map(ordenes_es).fillna(e.orden)
    PD = pan.merge(e, on="esp_id", how="left")
    PD["estado"] = PD.estado.astype(str)
    PD["fuente"] = PD.fuente.astype(str)
    PD["periodo"] = None
    for p, (a, b) in PERIODOS.items():
        PD.loc[PD.anio.between(a, b), "periodo"] = p

    opciones_estado = sorted(mosaico) + ["Mar / sin estado"]
    grupos = PD.groupby("orden_es").n.sum().sort_values(ascending=False).index
    opciones_grupo = [{"label": f"{EMOJI.get(g, '🐾')} {g}", "value": g} for g in grupos]
    layout = construir_layout(opciones_estado, opciones_grupo)

    SEL = [Input("pd-estado", "value"), Input("pd-grupo", "value"), Input("pd-fuentes", "value")]

    # ── Clics en las gráficas → escriben en los controles (los controles son el estado) ──
    @app.callback(
        Output("pd-estado", "value"), Output("pd-grupo", "value"), Output("pd-fuentes", "value"),
        Input("pd-g-mapa", "clickData"), Input("pd-g-grupos", "clickData"),
        Input("pd-g-quien", "clickData"), Input("pd-reset", "n_clicks"),
        State("pd-estado", "value"), State("pd-grupo", "value"),
        prevent_initial_call=True,
    )
    def clic(c_mapa, c_grupo, c_quien, _reset, estado, grupo):
        t = ctx.triggered_id
        if t == "pd-reset":
            return None, None, [FUENTES[0]]
        if t == "pd-g-mapa" and c_mapa:
            nuevo = c_mapa["points"][0].get("customdata")
            if not nuevo:
                return no_update, no_update, no_update
            return (None if nuevo == estado else nuevo), no_update, no_update
        if t == "pd-g-grupos" and c_grupo:
            nuevo = c_grupo["points"][0].get("customdata")
            return no_update, (None if nuevo == grupo else nuevo), no_update
        if t == "pd-g-quien" and c_quien:
            f = c_quien["points"][0].get("customdata")
            if f in FUENTES:
                return no_update, no_update, [f]
        return no_update, no_update, no_update

    # ── Resumen de la selección + datos del héroe ──
    @app.callback(
        Output("pd-resumen", "children"), Output("pd-k-abril", "children"), Output("pd-k-nem", "children"),
        Output("pd-k-end", "children"), Output("pd-tabla", "children"), *SEL)
    def resumen(estado, grupo, fuentes):
        fuentes = fuentes or []
        chips = [html.Span("Viendo:", className="resumen-et")]
        chips += [html.Span(f"{FUENTE_ICONO[f]} {f}", className="pd-chip",
                            style={"background": FUENTE_COL[f]}) for f in fuentes] or [
            html.Span("ninguna fuente (elige al menos una)", className="chip chip-neutro")]
        chips.append(html.Span(f"📍 {estado}" if estado else "📍 Todo México", className="chip chip-neutro"))
        chips.append(html.Span(f"{EMOJI.get(grupo, '🐾')} {grupo}" if grupo else "🐾 Todos los grupos",
                               className="chip chip-neutro"))

        d = filtrar(estado, grupo, fuentes)
        prim = primavera(d.assign(todo=1), "todo").sum()
        c_prim = cambio(prim.Antes, prim.Encierro) if len(d) else None
        k_abril = signo(c_prim) if c_prim is not None else "—"

        # aporte del proyecto NEM al aumento total (todas las fuentes) Encierro vs Antes
        t = por_periodo(filtrar(estado, grupo), "fuente")
        aumento = t["Encierro"].sum() - t["Antes"].sum()
        nem = (t.loc[FUENTES[1], "Encierro"] - t.loc[FUENTES[1], "Antes"]) if FUENTES[1] in t.index else 0
        k_nem = f"{min(nem / aumento * 100, 100):.0f} %" if aumento > 0 and nem > 0 else "0 %"

        cc = filtrar(estado, grupo, [FUENTES[0]], omitir=("grupo",))
        cc = cc[cc.periodo.notna()]
        k_end = f"{cc[cc.endemica].n.sum() / cc.n.sum() * 100:.0f}" if cc.n.sum() else "—"

        tabla = por_periodo(d, "orden_es") if len(d) else pd.DataFrame()
        if len(tabla):
            prim = primavera(d, "orden_es").reindex(tabla.index, fill_value=0)
            filas = [html.Tr([html.Th("Grupo")] + [html.Th(f"{p} ({PERIODO_DESC[p]})") for p in PERIODOS]
                             + [html.Th("Mar–jun 2019"), html.Th("Mar–jun 2020"), html.Th("Cambio primavera")])]
            for g, r in tabla.sort_values("Antes", ascending=False).iterrows():
                pr = prim.loc[g]
                filas.append(html.Tr([html.Td(f"{EMOJI.get(g, '🐾')} {g}")] + [html.Td(fmt(r[p])) for p in PERIODOS]
                                     + [html.Td(fmt(pr.Antes)), html.Td(fmt(pr.Encierro)),
                                        html.Td(signo(cambio(pr.Antes, pr.Encierro)))]))
            tabla = html.Table(className="tabla", children=[html.Thead(filas[0]), html.Tbody(filas[1:])])
        else:
            tabla = html.P("Sin datos para esta selección.")
        return chips, k_abril, k_nem, k_end, tabla

    # ── Paso 1: mes a mes ──
    @app.callback(Output("pd-g-mes", "figure"), Output("pd-i-mes", "children"),
                  *SEL, Input("pd-vista-mes", "value"))
    def g_mes(estado, grupo, fuentes, vista):
        d = filtrar(estado, grupo, fuentes or [])
        d = d[d.mes > 0]
        if d.n.sum() == 0:
            return vacia(), ""
        t = d.groupby(["anio", "mes"]).n.sum()
        fig = go.Figure()
        if vista == "anio":
            fig.add_vrect(x0=3.73, x1=5.97, fillcolor=P["jornada_banda"], line_width=0, layer="below")
            fig.add_annotation(x=4.85, y=1.02, yref="paper", text="Jornada de Sana Distancia (2020)",
                               showarrow=False, font=dict(size=11, color=P["encierro"]), yanchor="bottom")
            for a in range(2018, 2024):
                s = t.get(a, pd.Series(dtype=int)).reindex(range(1, 13), fill_value=0)
                destacado = a in (2019, 2020)
                color = P["encierro"] if a == 2020 else (P["gris_2019"] if a == 2019 else P["gris_anio"])
                fig.add_scatter(
                    x=list(range(1, 13)), y=s.values, name=str(a), mode="lines+markers" if destacado else "lines",
                    line=dict(color=color, width=4 if a == 2020 else (2.5 if a == 2019 else 1.5)),
                    marker=dict(size=8, line=dict(color="white", width=2)),
                    opacity=1 if destacado else 0.9,
                    hovertemplate=f"<b>%{{customdata}} {a}</b><br>%{{y:,}} registros<extra></extra>",
                    customdata=MESES)
                if destacado:
                    fig.add_annotation(x=12, y=s.values[-1], text=f"<b>{a}</b>", showarrow=False, xanchor="left",
                                       xshift=8, font=dict(color=color, size=13))
            fig.update_xaxes(tickvals=list(range(1, 13)), ticktext=MESES, range=[0.7, 12.8], showgrid=False)
            fig.update_layout(legend=dict(title_text="Año: ", y=-0.14), hovermode="closest")
        else:
            idx = pd.MultiIndex.from_product([range(2015, 2025), range(1, 13)])
            s = t.reindex(idx, fill_value=0)
            fechas = [pd.Timestamp(a, m, 15) for a, m in s.index]
            fig.add_vrect(x0="2020-01-01", x1="2021-12-31", fillcolor=P["encierro_banda"], line_width=0, layer="below")
            fig.add_vrect(x0="2020-03-23", x1="2020-05-30", fillcolor=P["jornada_banda"], line_width=0, layer="below")
            fig.add_annotation(x="2021-01-01", y=1.02, yref="paper", text="Encierro 2020–2021", showarrow=False,
                               font=dict(size=11, color=P["encierro"]), yanchor="bottom")
            colores = {FUENTE_COL[f] for f in (fuentes or [])}
            color = colores.pop() if len(colores) == 1 else P["tinta"]
            fig.add_scatter(x=fechas, y=s.values, mode="lines", line=dict(color=color, width=2),
                            fill="tozeroy", fillcolor="rgba(37,125,224,0.08)" if color == FUENTE_COL[FUENTES[0]] else "rgba(31,42,36,0.06)",
                            hovertemplate="<b>%{x|%b %Y}</b><br>%{y:,} registros<extra></extra>", showlegend=False)
            fig.update_xaxes(showgrid=False, dtick="M12", tickformat="%Y")
            fig.update_layout(hovermode="x unified")
        fig.update_layout(template=PLANTILLA, margin=dict(l=10, r=40, t=30, b=10))
        fig.update_yaxes(title_text="Registros por mes", title_font_size=12)

        def meses(anio, m0, m1):
            return sum(t.get((anio, m), 0) for m in range(m0, m1 + 1))
        ene_feb = cambio(meses(2019, 1, 2), meses(2020, 1, 2))
        prim = cambio(meses(2019, *PRIMAVERA), meses(2020, *PRIMAVERA))
        donde = contexto(estado, grupo)
        de = f" de {donde}" if donde else ""
        if prim is None:
            txt = "Con tan pocos registros en esta selección no se puede comparar la primavera de 2019 con la de 2020."
        elif ene_feb is not None and ene_feb > 0 and prim < ene_feb:
            txt = (f"En enero y febrero de 2020 se registraban {ene_feb:.0f} % más mamíferos{de} que un año antes. "
                   f"Llegó el encierro y de marzo a junio el cambio fue {signo(prim)} frente a 2019.")
        else:
            txt = f"De marzo a junio de 2020 los registros{de} cambiaron {signo(prim)} frente a los mismos meses de 2019."
        return fig, txt

    # ── Paso 2: quién siguió saliendo ──
    @app.callback(Output("pd-g-quien", "figure"), Output("pd-i-quien", "children"),
                  Input("pd-estado", "value"), Input("pd-grupo", "value"), Input("pd-fuentes", "value"),
                  Input("pd-sin-nem", "value"))
    def g_quien(estado, grupo, fuentes, sin_nem):
        d = filtrar(estado, grupo)
        lista = [f for f in FUENTES if not (sin_nem and f == FUENTES[1])]
        d = d[d.fuente.isin(lista)]
        if d.n.sum() == 0:
            return vacia(), ""
        t = d.groupby(["anio", "fuente"]).n.sum().unstack(fill_value=0).reindex(
            index=range(2015, 2025), columns=lista, fill_value=0)
        fuentes = fuentes or []
        fig = go.Figure()
        fig.add_vrect(x0=2019.5, x1=2021.5, fillcolor=P["encierro_banda"], line_width=0, layer="below")
        fig.add_annotation(x=2020.5, y=1.02, yref="paper", text="Encierro", showarrow=False,
                           font=dict(size=11, color=P["encierro"]), yanchor="bottom")
        for f in lista:
            fig.add_bar(x=t.index, y=t[f], name=f"{FUENTE_ICONO[f]} {f}", customdata=[f] * len(t),
                        marker=dict(color=FUENTE_COL[f], line=dict(color=P["superficie"], width=1.5),
                                    ),
                        hovertemplate=f"<b>{f}</b><br>%{{x}}: %{{y:,}} registros<extra></extra>")
        total = t.sum(axis=1)
        fig.add_scatter(x=t.index, y=total, mode="text", text=[f"{v/1000:.1f} mil" if v >= 1000 else fmt(v) for v in total],
                        textposition="top center", textfont=dict(size=11, color=P["suave"]),
                        hoverinfo="skip", showlegend=False)
        fig.update_layout(template=PLANTILLA, barmode="stack", bargap=0.25, margin=dict(l=10, r=10, t=30, b=10),
                          legend=dict(y=-0.14))
        fig.update_xaxes(dtick=1, showgrid=False)
        fig.update_yaxes(title_text="Registros por año", title_font_size=12, range=[0, total.max() * 1.15])

        per = por_periodo(d)
        donde = contexto(estado, grupo)
        c = cambio(per["Antes"], per["Encierro"])
        if sin_nem:
            todo = por_periodo(filtrar(estado, grupo))
            c_todo = cambio(todo["Antes"], todo["Encierro"])
            txt = (f"Sin el proyecto de Chiapas, el cambio de 2018–19 a 2020–21{' en ' + donde if donde else ''} "
                   f"pasa de {signo(c_todo)} a {signo(c)}: buena parte del “boom” era un solo proyecto.")
            if c_todo == c:
                txt = (f"Aquí el proyecto de Chiapas no aporta registros: el cambio de 2018–19 a 2020–21 "
                       f"es {signo(c)}.")
        else:
            t_all = por_periodo(filtrar(estado, grupo), "fuente")
            nem = t_all.loc[FUENTES[1]] if FUENTES[1] in t_all.index else pd.Series({p: 0 for p in PERIODOS})
            txt = (f"Juntando todas las fuentes, los registros{' de ' + donde if donde else ''} cambiaron {signo(c)} "
                   f"durante el encierro. Pero {fmt(nem['Encierro'])} de ellos vienen de un solo proyecto en Chiapas.")
            if nem["Encierro"] == 0:
                txt = (f"Juntando todas las fuentes, los registros{' de ' + donde if donde else ''} cambiaron "
                       f"{signo(c)} durante el encierro.")
        return fig, txt

    # ── Paso 3: mapa de mosaicos ──
    @app.callback(Output("pd-g-mapa", "figure"), Output("pd-i-mapa", "children"), *SEL)
    def g_mapa(estado, grupo, fuentes):
        d = filtrar(estado, grupo, fuentes or [], omitir=("estado",))
        t = primavera(d, "estado") if len(d) else pd.DataFrame(columns=["Antes", "Encierro"])
        filas = []
        for e_, (ab, col, fila) in MOSAICO.items():
            a = t.loc[e_, "Antes"] if e_ in t.index else 0
            b = t.loc[e_, "Encierro"] if e_ in t.index else 0
            filas.append(dict(estado=e_, ab=ab, col=col, fila=fila, antes=a, enc=b, c=cambio(a, b)))
        m = pd.DataFrame(filas)
        ncol, nfila = m.col.max() + 1, m.fila.max() + 1
        z = [[None] * ncol for _ in range(nfila)]
        zg = [[None] * ncol for _ in range(nfila)]
        txt = [[""] * ncol for _ in range(nfila)]
        hov = [[""] * ncol for _ in range(nfila)]
        cd = [[None] * ncol for _ in range(nfila)]
        for r in m.itertuples():
            if pd.isna(r.c):
                zg[r.fila][r.col] = 1
            else:
                z[r.fila][r.col] = max(min(r.c, 100), -100)
            etiqueta = "·" if pd.isna(r.c) else signo(r.c).replace(" ", "")
            txt[r.fila][r.col] = f"<b>{r.ab}</b><br>{etiqueta}"
            hov[r.fila][r.col] = (f"<b>{r.estado}</b><br>Mar–jun 2019: {fmt(r.antes)} · Mar–jun 2020: {fmt(r.enc)}"
                                  f"<br>Cambio: {signo(r.c)}<br><i>Toca para filtrar</i>")
            cd[r.fila][r.col] = r.estado
        fig = go.Figure()
        fig.add_heatmap(z=zg, colorscale=[[0, "#F1EDE5"], [1, "#F1EDE5"]], showscale=False, xgap=4, ygap=4,
                        customdata=cd, text=hov, hovertemplate="%{text}<extra></extra>")
        fig.add_heatmap(z=z, colorscale=DIVERGENTE, zmin=-100, zmax=100, zmid=0, showscale=False, xgap=4, ygap=4,
                        customdata=cd, text=hov, hovertemplate="%{text}<extra></extra>")
        for r in m.itertuples():
            fuerte = not pd.isna(r.c) and abs(r.c) > 55
            fig.add_annotation(x=r.col, y=r.fila, text=txt[r.fila][r.col], showarrow=False,
                               font=dict(size=10, color="white" if fuerte else P["tinta"]))
            if r.estado == estado:
                fig.add_shape(type="rect", x0=r.col - 0.5, x1=r.col + 0.5, y0=r.fila - 0.5, y1=r.fila + 0.5,
                              line=dict(color=P["tinta"], width=3))
        fig.update_layout(template=PLANTILLA, margin=dict(l=0, r=0, t=0, b=0))
        fig.update_xaxes(visible=False, range=[-0.6, ncol - 0.4])
        fig.update_yaxes(visible=False, autorange="reversed", scaleanchor="x")

        ok = m.dropna(subset=["c"])
        if estado:
            r = m[m.estado == estado]
            texto = (f"{estado}: {signo(r.c.iat[0])} en la primavera del encierro." if len(r) and not pd.isna(r.c.iat[0])
                     else f"{estado} tiene muy pocos registros en esta selección para comparar.")
        elif len(ok):
            peor = ok.loc[ok.c.idxmin()]
            mejor = ok.loc[ok.c.idxmax()]
            caen = int((ok.c < 0).sum())
            texto = (f"En la primavera de 2020 los registros bajaron en {caen} de {len(ok)} estados con datos "
                     f"suficientes. "
                     f"La mayor caída fue en {peor.estado} ({signo(peor.c)}); la mayor subida, en {mejor.estado} "
                     f"({signo(mejor.c)}).")
        else:
            texto = "No hay estados con suficientes registros para comparar en esta selección."
        return fig, texto

    # ── Paso 4: grupos de animales ──
    @app.callback(Output("pd-g-grupos", "figure"), Output("pd-i-grupos", "children"), *SEL)
    def g_grupos(estado, grupo, fuentes):
        d = filtrar(estado, grupo, fuentes or [], omitir=("grupo",))
        if d.n.sum() == 0:
            return vacia(), ""
        t = primavera(d, "orden_es")
        t["c"] = [cambio(a, b) for a, b in zip(t.Antes, t.Encierro)]
        t = t.dropna(subset=["c"]).sort_values("c")
        if t.empty:
            return vacia("Muy pocos registros para comparar grupos."), ""
        etiquetas = [f"{EMOJI.get(g, '🐾')} {g}" for g in t.index]
        colores = [P["cayo"] if c < 0 else P["subio"] for c in t.c]
        opac = [1 if (not grupo or g == grupo) else 0.3 for g in t.index]
        fig = go.Figure(go.Bar(
            y=etiquetas, x=t.c, orientation="h", customdata=t.index,
            marker=dict(color=colores, opacity=opac, cornerradius=4),
            text=[signo(c) for c in t.c], textposition="outside", cliponaxis=False,
            textfont=dict(color=P["tinta"], size=12),
            hovertext=[f"Mar–jun 2019: {fmt(a)} · Mar–jun 2020: {fmt(b)}" for a, b in zip(t.Antes, t.Encierro)],
            hovertemplate="<b>%{y}</b><br>%{hovertext}<br>Cambio: %{text}<br><i>Toca para filtrar</i><extra></extra>"))
        lim = max(abs(t.c.min()), abs(t.c.max()), 10) * 1.6
        fig.update_layout(template=PLANTILLA, margin=dict(l=10, r=30, t=10, b=30), bargap=0.35)
        fig.update_xaxes(range=[-lim, lim], zeroline=True, zerolinecolor=P["suave"], zerolinewidth=1.5,
                         ticksuffix=" %", title_text="← cayó · subió →", title_font_size=12)
        fig.update_yaxes(automargin=True, showgrid=False)
        peor, mejor = t.index[0], t.index[-1]
        if t.c.iat[0] < 0:
            texto = (f"El grupo que más se dejó de registrar fue {EMOJI.get(peor, '🐾')} {peor.lower()} "
                     f"({signo(t.c.iat[0])}).")
        else:
            texto = "Ningún grupo bajó en esta selección."
        if t.c.iat[-1] > 0:
            texto += f" El que más subió: {EMOJI.get(mejor, '🐾')} {mejor.lower()} ({signo(t.c.iat[-1])})."
        return fig, texto

    # ── Paso 5: endémicos (waffle de 100 cuadros) ──
    @app.callback(Output("pd-g-waffle", "figure"), Output("pd-i-end", "children"),
                  Output("pd-end-lista", "children"), *SEL, Input("pd-periodo", "value"))
    def g_end(estado, grupo, fuentes, periodo):
        d = filtrar(estado, grupo, fuentes or [])
        d = d[d.periodo.notna()]
        tot = d.groupby("periodo").n.sum().reindex(PERIODOS, fill_value=0)
        end = d[d.endemica].groupby("periodo").n.sum().reindex(PERIODOS, fill_value=0)
        if tot[periodo] == 0:
            return vacia(), "", ""
        pct = {p: (end[p] / tot[p] * 100 if tot[p] else 0) for p in PERIODOS}
        k = int(round(pct[periodo]))
        xs, ys, col = [], [], []
        for i in range(100):
            xs.append(i % 10)
            ys.append(i // 10)
            col.append(P["endemica"] if i < k else P["no_endemica"])
        fig = go.Figure(go.Scatter(
            x=xs, y=ys, mode="markers", marker=dict(symbol="square", size=24, color=col,
                                                    line=dict(color=P["superficie"], width=2)),
            hovertemplate=[("🟨 Especie endémica" if i < k else "⬜ Especie que también vive en otros países")
                           + "<extra></extra>" for i in range(100)]))
        fig.update_layout(template=PLANTILLA, margin=dict(l=0, r=0, t=0, b=0), showlegend=False)
        fig.update_xaxes(visible=False, range=[-0.7, 9.7])
        fig.update_yaxes(visible=False, range=[9.7, -0.7], scaleanchor="x")

        cuando = {"Antes": "Antes del encierro", "Encierro": "Durante el encierro",
                  "Después": "Después del encierro"}[periodo]
        texto = (f"{cuando} ({PERIODO_DESC[periodo]}), solo {pct[periodo]:.1f} de cada 100 registros "
                 f"fueron de especies endémicas. Antes: {pct['Antes']:.1f} · Encierro: {pct['Encierro']:.1f} · "
                 f"Después: {pct['Después']:.1f}.")
        top = (d[(d.periodo == periodo) & d.endemica].groupby(["especie", "nombre_comun"]).n.sum()
               .sort_values(ascending=False).head(6))
        lista = [html.H4("🏅 Endémicas más registradas en este periodo")]
        if len(top):
            maxv = top.max()
            for (sp, nc), v in top.items():
                lista.append(html.Div(className="pd-end-fila", children=[
                    html.Div([html.B(nc.capitalize()), html.I(f" {sp}")]),
                    html.Div(className="pd-end-barra", children=[
                        html.Span(style={"width": f"{v / maxv * 100:.0f}%"}), html.Small(fmt(v))]),
                ]))
        else:
            lista.append(html.P("Ninguna endémica registrada con esta selección. ¡Ahí falta mirar!", className="nota"))
        return fig, texto, lista

    # ── Paso 6: especies que más cambiaron ──
    @app.callback(Output("pd-g-rank", "figure"), Output("pd-i-esp", "children"),
                  *SEL, Input("pd-rank", "value"))
    def g_rank(estado, grupo, fuentes, modo):
        d = filtrar(estado, grupo, fuentes or [])
        d = d[~d.exotica]
        t = primavera(d, ["esp_id", "nombre_comun", "especie", "endemica"]) if len(d) else pd.DataFrame()
        if t.empty or t.values.sum() == 0:
            return vacia(), ""
        t["dif"] = t.Encierro - t.Antes
        t = t[(t.Antes + t.Encierro) >= 10]
        t = (t.sort_values("dif").head(12) if modo == "cayo" else t.sort_values("dif", ascending=False).head(12))
        t = t[t.dif < 0] if modo == "cayo" else t[t.dif > 0]
        if t.empty:
            return vacia("Ninguna especie cambió lo suficiente con esta selección."), ""
        t = t.iloc[::-1]  # Plotly dibuja de abajo hacia arriba: el mayor cambio queda arriba
        r = t.reset_index()
        etiquetas = [f"{'⭐ ' if e else ''}{n.capitalize()}" for n, e in zip(r.nombre_comun, r.endemica)]
        color = P["cayo"] if modo == "cayo" else P["subio"]
        fig = go.Figure()
        fig.add_bar(y=etiquetas, x=r.Antes, orientation="h", name="Mar–jun 2019", customdata=r.esp_id,
                    marker=dict(color=P["gris_anio"], cornerradius=3),
                    hovertemplate="<b>%{y}</b><br>Mar–jun 2019: %{x:,}<extra></extra>")
        fig.add_bar(y=etiquetas, x=r.Encierro, orientation="h", name="Mar–jun 2020 (encierro)", customdata=r.esp_id,
                    marker=dict(color=color, cornerradius=3),
                    hovertemplate="<b>%{y}</b><br>Mar–jun 2020: %{x:,}<br><i>Toca para ver su historia</i><extra></extra>")
        fig.update_layout(template=PLANTILLA, barmode="group", bargap=0.3, bargroupgap=0.08,
                          margin=dict(l=10, r=10, t=10, b=10), legend=dict(y=-0.08))
        fig.update_yaxes(automargin=True, showgrid=False)
        fig.update_xaxes(ticksuffix="")
        top = r.iloc[-1]
        if modo == "cayo":
            texto = (f"La especie que más se dejó de registrar fue {top.nombre_comun.lower()} "
                     f"({top.especie}): de {fmt(top.Antes)} registros en la primavera de 2019 a "
                     f"{fmt(top.Encierro)} en la de 2020. ⭐ = endémica.")
        else:
            texto = (f"La que más subió fue {top.nombre_comun.lower()} ({top.especie}): de {fmt(top.Antes)} a "
                     f"{fmt(top.Encierro)} registros entre ambas primaveras. Revisa en el paso 2 de qué fuente vienen. ⭐ = endémica.")
        return fig, texto

    @app.callback(Output("pd-ficha", "children"), Input("pd-g-rank", "clickData"),
                  Input("pd-estado", "value"), Input("pd-rank", "value"))
    def ficha(click, estado, _modo):
        if ctx.triggered_id != "pd-g-rank" or not click:
            return html.Div(className="ficha-vacia", children=[
                html.P("Toca una especie"),
                html.P("y aquí verás cuántas veces se registró cada año y quién la registró.")])
        esp_id = click["points"][0]["customdata"]
        d = PD[PD.esp_id == esp_id]
        if estado:
            d = d[d.estado == estado]
        if d.empty:
            return no_update
        info = d.iloc[0]
        t = d.groupby(["anio", "fuente"]).n.sum().unstack(fill_value=0).reindex(
            index=range(2015, 2025), columns=FUENTES, fill_value=0)
        fig = go.Figure()
        fig.add_vrect(x0=2019.5, x1=2021.5, fillcolor=P["encierro_banda"], line_width=0, layer="below")
        for f in FUENTES:
            if t[f].sum():
                fig.add_bar(x=t.index, y=t[f], name=f"{FUENTE_ICONO[f]} {f}",
                            marker=dict(color=FUENTE_COL[f], line=dict(color=P["superficie"], width=1)),
                            hovertemplate=f"{f}<br>%{{x}}: %{{y:,}}<extra></extra>")
        fig.update_layout(template=PLANTILLA, barmode="stack", height=260, margin=dict(l=10, r=10, t=10, b=10),
                          legend=dict(y=-0.25, font_size=11))
        fig.update_xaxes(dtick=1, showgrid=False, tickangle=0, tickfont_size=10)
        insignias = [html.Span("⭐ Endémica de México", className="insignia ins-endemica")] if info.endemica else [
            html.Span("También vive en otros países", className="insignia ins-neutra")]
        insignias.append(html.Span(f"{EMOJI.get(info.orden_es, '🐾')} {info.orden_es}", className="insignia ins-neutra"))
        if estado:
            insignias.append(html.Span(f"📍 {estado}", className="insignia ins-neutra"))
        return html.Div(children=[
            html.H3(info.nombre_comun.capitalize()),
            html.P(info.especie, className="cientifico"),
            html.Div(insignias, className="insignias"),
            dcc.Graph(figure=fig, config=CONFIG),
            html.P("La franja rosa marca el encierro (2020–2021).", className="nota"),
        ])

    return layout
