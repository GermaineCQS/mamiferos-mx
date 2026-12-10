# 2. Manipulación y arquitectura de datos

## 2.1 Fuente

* **Dataset:** CONABIO – SNIB, *Ejemplares de mamíferos con coordenadas y válidos geográficamente*,
  versión 2026‑03‑01. <http://www.snib.mx/ejemplares/mamiferos.20260301.sqlite.zip>
* **Formato:** ZIP de 373 MB con varios SQLite (SpatiaLite). Se usa `mamiferos.sqlite` (2 GB), que
  contiene todos los ejemplares; los archivos por zona UTM, Centroamérica y EUA son subconjuntos.
* **Tabla:** `mamiferos`, **1 000 085 filas × 89 columnas** (taxonomía original y válida, fechas,
  procedencia, estatus de conservación, ubicación, vegetación, ANP, geometría).

### Hallazgos del perfilado

| Hallazgo | Consecuencia |
|---|---|
| Solo 62.7 % de los registros están en México (también hay Colombia, Bahamas, Costa Rica…). | Filtrar `paismapa = 'MEXICO'`. |
| Texto mezcla UTF‑8 y Latin‑1 (p. ej. `Endémica`). | Decodificador propio que intenta UTF‑8 y si falla usa Latin‑1. |
| `especievalida` incluye subespecies y subgéneros (`Neotoma (Neotoma) stephensi`, `Ursus americanus amblyceps`). 1 510 "especies" crudas. | Normalizar a binomio *Género epíteto* → **685 especies**. |
| `nom059`, `iucn`, `cites` traen notas largas (`"Amenazada (A) (Publicado en NOM-059… como …)"`). | Extraer solo la clave con expresión regular: `E/P/A/Pr`, `EX…LC`, `I/II/III`. |
| 16 742 registros fósiles. | Excluirlos: la historia es sobre fauna viva. |
| ~34 mil registros sin especie identificada. | Excluirlos. |
| `procedenciaejemplar` (Darwin Core *basisOfRecord*) tiene 7 valores técnicos. | Agrupar en 4 categorías comprensibles. |
| 42 mil registros sin estado (casi todos marinos). | Categoría `Mar / sin estado`. |
| Algunos animales de rancho/zoológico (búfalo, antílope sable, órix…) no están marcados como exóticos. | Lista manual `NO_NATIVAS_EXTRA` documentada en el código. |
| 9 % de registros sin año de colecta. | Se conservan con `anio = 0`; se excluyen solo cuando el usuario acota años. |

## 2.2 Pipeline ETL (`data/prep.py`)

```
mamiferos.sqlite (2 GB, 1 000 085 filas)
   │  SELECT de 18 columnas  (decodificación UTF‑8/Latin‑1)
   ▼
Filtrado: México ∧ especie identificada ∧ no fósil         → 587 906 registros
   ▼
Normalización: binomio, categorías NOM/UICN/CITES cortas, nombre común principal,
               estado legible, evidencia agrupada, año numérico, bandera ANP
   ▼
Dimensión ESPECIES (moda por especie)                     → 685 filas  (32 KB)
Tabla de HECHOS agregada:                                 → 81 103 filas (190 KB)
   esp_id × estado × año × evidencia × en_anp  → n registros
```

Reducción: **2 GB → 0.22 MB** (≈ 9 000×) sin perder ningún registro de los usados: la suma de `n`
reproduce exactamente los 587 906 registros.

Mapeo de evidencia:

| `procedenciaejemplar` | Categoría del panel |
|---|---|
| PreservedSpecimen, MaterialSample, LivingSpecimen | Ejemplar de museo |
| HumanObservation | Observación en campo |
| MaterialCitation | Cita en literatura |
| MachineObservation | Fototrampeo / sensores |

## 2.3 Modelo de datos (esquema estrella)

```
           ┌──────────────────────────┐
           │ especies (dimensión)     │
           │ esp_id (PK)              │
           │ especie, nombre_comun    │
           │ orden, familia, genero   │
           │ ambiente                 │
           │ nom059, iucn, cites      │
           │ endemica, exotica,       │
           │ extinta                  │
           └────────────┬─────────────┘
                        │ 1 : N
           ┌────────────┴─────────────┐
           │ hechos                   │
           │ esp_id (FK)              │
           │ estado (category)        │
           │ anio (int16)             │
           │ evidencia (category)     │
           │ en_anp (bool)            │
           │ n (int32)  ← medida      │
           └──────────────────────────┘
```

Al iniciar, `app.py` une ambas tablas en memoria (`DF`, ~81 k filas). Cada interacción filtra
ese DataFrame con pandas y agrega; el costo por callback es de milisegundos.

## 2.4 Arquitectura de la aplicación

```
 Navegador (React de Dash + Plotly.js)
      │  eventos: value de filtros, clickData, relayoutData
      ▼
 Servidor Flask/Dash  ── gunicorn (2 workers) ── Render (plan gratuito)
      │
      ├─ filtrar(f, omitir)      ← función única de filtrado
      ├─ callbacks de gráficos   ← cada uno omite SU dimensión (cross‑filter)
      ├─ callback de drill‑down  ← clics en gráficos escriben en los filtros
      └─ DF en memoria (parquet)
```

### Flujo de callbacks

| Callback | Entradas | Salidas |
|---|---|---|
| `clic_en_graficos` | clic en treemap, mosaico, barra de riesgo; zoom en serie de tiempo; botón limpiar | valores de los filtros |
| `opciones_familia` | orden | opciones del filtro familia |
| `actualizar_kpis` | 7 filtros | 4 KPI, chips de "Viendo:", texto de llamada a la acción, tabla |
| `grafico_treemap` | métrica + filtros (omite orden/familia) | treemap + insight |
| `grafico_mapa` | métrica + filtros (omite estado) | mapa de mosaicos + insight |
| `grafico_riesgo` | filtros (omite NOM) | barras apiladas + insight |
| `grafico_tiempo` | modo + filtros (omite años) | área apilada + insight |
| `grafico_ranking` | vista + filtros | ranking + insight |
| `clic_ranking` | clic en ranking | especie seleccionada |
| `ficha_especie` | especie, estado | cabecera, barras por año, barras por estado |

**Patrón clave — "los controles son el estado":** los clics en gráficos no guardan un estado
paralelo; escriben directamente en los `Dropdown`/`RangeSlider`. Así hay una sola fuente de verdad,
el usuario ve siempre qué filtro está activo y puede quitarlo desde el control.

**Patrón cross‑filter:** cada gráfico se calcula con todos los filtros *excepto el de su propia
dimensión* (`omitir=`), y en su lugar resalta la selección (atenuando lo demás, contorno ocre en el
mosaico, banda sombreada en la serie de tiempo). Así el usuario no pierde el contexto.

## 2.5 Estructura del repositorio

```
├── app.py                 # aplicación Dash (layout + callbacks)
├── assets/style.css       # estilos (Dash los carga automáticamente)
├── data/
│   ├── prep.py            # ETL reproducible desde el SQLite oficial
│   ├── especies.parquet   # dimensión
│   └── hechos.parquet     # hechos agregados
├── docs/                  # documentación
├── requirements.txt       # dependencias con versión fija
├── render.yaml / Procfile # despliegue
└── README.md
```

## 2.6 Despliegue

* **Plataforma:** Render, servicio web Python, plan gratuito.
* **Build:** `pip install -r requirements.txt`
* **Start:** `gunicorn app:server --workers 2 --timeout 120 --bind 0.0.0.0:$PORT`
* **Limitación conocida:** en el plan gratuito el servicio se suspende tras 15 min sin tráfico; la
  primera visita posterior tarda ~30–60 s en "despertar". Mitigación: abrir el enlace unos minutos
  antes de la revisión/presentación.
