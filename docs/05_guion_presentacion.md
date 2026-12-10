# 5. Guion de presentación (5 min) y preparación para la modificación en vivo

> Antes de empezar: abrir la URL de Render 5 minutos antes (el plan gratuito "duerme").
> Tener abierto VS Code con `app.py` y una terminal con `python app.py` corriendo en local.

## Guion (≈ 5 minutos)

| Tiempo | Qué decir | Qué mostrar |
|---|---|---|
| 0:00–0:45 | **Escenario y público.** "Imaginé una campaña de una red ciudadana, #MamíferosDeMiEstado, dirigida a jóvenes de 18 a 30 que no son biólogos. El objetivo: que descubran que nuestros mamíferos son únicos y están en riesgo, y que se animen a registrar observaciones." | Héroe y KPI |
| 0:45–1:30 | **Gancho.** "685 especies; 252 solo existen aquí; 236 en riesgo." Cap. 1: "y no son jaguares: 68 % son roedores y murciélagos." | Clic en Murciélagos → entra a familias |
| 1:30–2:30 | **Interactividad de datos.** Cap. 2: clic en un estado → todo el panel cambia. Cap. 3: clic en "Amenazada". Mostrar chips de "Viendo:". | Mosaico, barras de riesgo |
| 2:30–3:15 | **Giro.** Cap. 4: modo proporción → "antes eran museos, hoy 91 % son observaciones de personas con celular". | Área apilada; arrastrar un rango de años |
| 3:15–4:00 | **Clímax y acción.** Cap. 5: "Olvidadas" → clic → ficha. "Tu turno": la llamada a la acción con el número de su estado. | Ranking, ficha, CTA |
| 4:00–5:00 | **Arquitectura.** SQLite 2 GB → `prep.py` → 2 parquet (0.22 MB, esquema estrella) → Dash con filtrado cruzado → gunicorn en Render. Mencionar "los controles son el estado" y "cada gráfico omite su propia dimensión". | Diagrama de `docs/02` |

## Mapa rápido del código (para responder preguntas)

| Si piden cambiar… | Dónde está |
|---|---|
| Colores / fuentes globales | `C`, `EVIDENCIA_COL`, `NOM_COL`, `VERDES`, `FUENTE_*` al inicio de `app.py`; variables CSS en `assets/style.css` (`:root`) |
| Textos de títulos y preguntas | llamadas a `capitulo(...)` dentro de `app.layout` |
| Insights (frases) | al final de cada función `grafico_*` (variable `texto`/`txt`) |
| Número de especies en el ranking | `.head(15)` en `grafico_ranking` |
| Altura de un gráfico | `style={"height": ...}` del `dcc.Graph` |
| Año mínimo | `ANIO_MIN` |
| Posición de un estado en el mosaico | diccionario `MOSAICO` |
| Lógica de filtrado | función `filtrar()` |
| Qué hace un clic | `clic_en_graficos()` |

## Modificaciones menores probables y cómo hacerlas

1. **"Muestra 10 especies en el ranking en vez de 15"** → en `grafico_ranking` cambiar las tres
   apariciones de `.head(15)` por `.head(10)`.
2. **"Cambia el color del mapa a azul"** → `VERDES = [[0, "#E8EEF8"], [0.5, "#6C93D1"], [1, "#183B7A"]]`.
3. **"Agrega un KPI de especies exóticas"** → en el layout añadir `kpi("k-exoticas", "especies exóticas")`;
   en `actualizar_kpis` añadir `Output("k-exoticas", "children")` y devolver `f"{int(esp.exotica.sum())}"`
   (en la misma posición del `return`). En CSS cambiar `repeat(4, 1fr)` por `repeat(5, 1fr)`.
4. **"Que el treemap muestre registros por defecto"** → `value="registros"` en `r-treemap`.
5. **"Agrega un filtro por ambiente (terrestre/marino)"** →
   * layout: `dcc.Dropdown(id="f-ambiente", options=sorted(ESP.ambiente.unique()))`
   * `FILTROS`: añadir `Input("f-ambiente", "value")`
   * `a_dict`: añadir parámetro `ambiente` y la clave `ambiente=ambiente`
   * `filtrar`: `if f.get("ambiente"): d = d[d.ambiente == f["ambiente"]]`
6. **"Cambia el año desde el que cuenta una especie como olvidada (2000 → 2010)"** → en
   `actualizar_kpis`, `(ult < 2000)` y el texto "anterior al año 2000".
7. **"Ordena el ranking de riesgo al revés"** → en `grafico_riesgo` quitar `autorange="reversed"`.
8. **"Cambia la fuente de títulos"** → URL de Google Fonts en `external_stylesheets` y `--serif` en CSS.

Tras cualquier cambio: guardar → la app local con `debug=True` se recarga sola. Para publicarlo:
`git add . && git commit -m "..." && git push` → Render redepliega automáticamente.
