"""
Pipeline ETL: SNIB mamiferos.sqlite  ->  data/especies.parquet + data/hechos.parquet
                                          + data/pandemia.parquet

Uso:
    python data/prep.py ruta/a/mamiferos.sqlite

El SQLite original (~2 GB) NO se versiona ni se despliega; solo los
parquet resultantes (~1-2 MB) que consumen app.py y pandemia.py.
"""
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent

COLS = [
    "procedenciaejemplar", "aniocolecta", "ordenvalido", "familiavalida",
    "generovalido", "especievalida", "nombrecomun", "ambiente", "iucn",
    "nom059", "cites", "endemismo", "exoticainvasora", "paismapa",
    "estadomapa", "anp", "ejemplarfosil", "taxonextinto",
    "mescolecta", "coleccion", "institucion",
]

# Página "Cuando México se encerró": ventana de años y fuente de cada registro
PANDEMIA_ANIOS = range(2015, 2025)   # 2025 queda fuera: el corte (2026-03) aún no lo completa
FUENTES = ["Ciencia ciudadana", "Monitoreo NEM (Chiapas)", "Museos y colecciones",
           "Otros estudios y cámaras"]

# Agrupación de la columna procedenciaejemplar (Darwin Core basisOfRecord)
EVIDENCIA = {
    "PreservedSpecimen": "Ejemplar de museo",
    "MaterialSample": "Ejemplar de museo",
    "LivingSpecimen": "Ejemplar de museo",
    "MaterialCitation": "Cita en literatura",
    "HumanObservation": "Observación en campo",
    "MachineObservation": "Fototrampeo / sensores",
}

NOM_ORDEN = ["Probablemente extinta (E)", "En peligro (P)", "Amenazada (A)",
             "Protección especial (Pr)", "Sin categoría"]
NOM_MAP = {"E": NOM_ORDEN[0], "P": NOM_ORDEN[1], "A": NOM_ORDEN[2], "Pr": NOM_ORDEN[3]}

ESTADOS = {  # nombre en SNIB -> nombre corto para el panel
    "AGUASCALIENTES": "Aguascalientes", "BAJA CALIFORNIA": "Baja California",
    "BAJA CALIFORNIA SUR": "Baja California Sur", "CAMPECHE": "Campeche",
    "CHIAPAS": "Chiapas", "CHIHUAHUA": "Chihuahua", "CIUDAD DE MEXICO": "Ciudad de México",
    "COAHUILA DE ZARAGOZA": "Coahuila", "COLIMA": "Colima", "DURANGO": "Durango",
    "GUANAJUATO": "Guanajuato", "GUERRERO": "Guerrero", "HIDALGO": "Hidalgo",
    "JALISCO": "Jalisco", "MEXICO": "Estado de México", "MICHOACAN DE OCAMPO": "Michoacán",
    "MORELOS": "Morelos", "NAYARIT": "Nayarit", "NUEVO LEON": "Nuevo León",
    "OAXACA": "Oaxaca", "PUEBLA": "Puebla", "QUERETARO": "Querétaro",
    "QUINTANA ROO": "Quintana Roo", "SAN LUIS POTOSI": "San Luis Potosí",
    "SINALOA": "Sinaloa", "SONORA": "Sonora", "TABASCO": "Tabasco",
    "TAMAULIPAS": "Tamaulipas", "TLAXCALA": "Tlaxcala",
    "VERACRUZ DE IGNACIO DE LA LLAVE": "Veracruz", "YUCATAN": "Yucatán",
    "ZACATECAS": "Zacatecas",
}


# Especies no nativas que el SNIB no marca como exóticas (ganado, fauna de ranchos
# cinegéticos o de zoológicos). Se marcan manualmente para no presentarlas como
# "especies olvidadas" de la fauna mexicana.
NO_NATIVAS_EXTRA = {
    "Bos frontalis", "Boselaphus tragocamelus", "Bubalus bubalis", "Dama dama",
    "Felis silvestris", "Hippotragus equinus", "Macaca arctoides", "Oryx beisa",
    "Oryx gazella", "Canis familiaris",
}


def decode(b: bytes) -> str:
    """El SQLite mezcla UTF-8 y Latin-1; probamos ambos."""
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("latin-1")


def binomial(nombre: str) -> str:
    """'Neotoma (Neotoma) stephensi relicta' -> 'Neotoma stephensi'."""
    limpio = re.sub(r"\([^)]*\)", " ", nombre).split()
    return " ".join(limpio[:2])


def categoria(texto: str, patron: str) -> str | None:
    m = re.search(patron, texto or "")
    return m.group(1) if m else None


def fuente(r) -> str:
    """Quién generó el registro: separa la ciencia ciudadana del gran proyecto de
    monitoreo de Natura y Ecosistemas Mexicanos (NEM) en la selva de Chiapas."""
    if r.coleccion.startswith("iNaturalist") or r.institucion.startswith("Happywhale"):
        return FUENTES[0]
    if r.institucion.startswith("NEM "):
        return FUENTES[1]
    if r.evidencia in ("Ejemplar de museo", "Cita en literatura"):
        return FUENTES[2]
    return FUENTES[3]


def es_endemica(g: pd.DataFrame) -> bool:
    """El SNIB marca el endemismo por taxón, a veces solo en una subespecie
    (p. ej. el mapache de Cozumel, Procyon lotor insularis). Decide la marca de los
    registros identificados a nivel especie; si no hay, la mayoría de subespecies."""
    nominal = g[g.especievalida.str.replace(r"\([^)]*\)", " ", regex=True).str.split().str.len() <= 2]
    base = nominal if len(nominal) else g
    return bool((base.endemismo == "Endémica").mean() > 0.5)


def moda(s: pd.Series):
    s = s.dropna()
    return s.mode().iat[0] if len(s) else None


def main(sqlite_path: str) -> None:
    con = sqlite3.connect(sqlite_path)
    con.text_factory = decode
    df = pd.read_sql(f"SELECT {', '.join(COLS)} FROM mamiferos", con)
    print("Registros totales:", len(df))

    # 1. Alcance: solo México, con especie identificada, sin fósiles
    df = df[(df.paismapa == "MEXICO") & (df.especievalida != "") & (df.ejemplarfosil != "SI")].copy()
    print("Registros México válidos:", len(df))

    # 2. Normalización taxonómica a nivel especie (se colapsan subespecies)
    df["especie"] = df.especievalida.map(binomial)

    # 3. Categorías de conservación cortas
    df["nom"] = df.nom059.map(lambda t: categoria(t, r"\((E|P|A|Pr)\)")).map(NOM_MAP)
    df["iucn_cat"] = df.iucn.map(lambda t: categoria(t, r"\((EX|EW|CR|EN|VU|NT|LC|DD)\)"))
    df["cites_ap"] = df.cites.map(lambda t: categoria(t, r"Apéndice (I{1,3})"))
    df["nombre_comun"] = df.nombrecomun.str.split(",").str[0].str.strip().replace("", None)

    # 4. Dimensión ESPECIES (una fila por especie)
    g = df.groupby("especie")
    esp = pd.DataFrame({
        "orden": g.ordenvalido.agg(moda),
        "familia": g.familiavalida.agg(moda),
        "genero": g.generovalido.agg(moda),
        "nombre_comun": g.nombre_comun.agg(moda),
        "ambiente": g.ambiente.agg(moda),
        "nom059": g.nom.agg(moda),
        "iucn": g.iucn_cat.agg(moda),
        "cites": g.cites_ap.agg(moda),
        "exotica": g.exoticainvasora.agg(lambda s: (s != "").any()),
        "extinta": g.taxonextinto.agg(lambda s: (s == "SI").any()),
    })
    esp["endemica"] = df.groupby("especie")[["especievalida", "endemismo"]].apply(es_endemica)
    esp = esp.reset_index()
    esp.loc[esp.especie.isin(NO_NATIVAS_EXTRA), "exotica"] = True
    esp["nom059"] = esp.nom059.fillna("Sin categoría")
    esp["ambiente"] = esp.ambiente.fillna("").str.split(";").str[0].replace("", "Sin dato")
    esp["nombre_comun"] = esp.nombre_comun.fillna(esp.especie)
    esp["orden"] = esp.orden.replace("", "Sin orden")
    esp["familia"] = esp.familia.replace("", "Sin familia")
    esp.insert(0, "esp_id", range(len(esp)))

    # 5. Tabla de HECHOS agregada (especie x estado x año x evidencia x ANP)
    df["estado"] = df.estadomapa.map(ESTADOS).fillna("Mar / sin estado")
    df["evidencia"] = df.procedenciaejemplar.map(EVIDENCIA).fillna("Sin dato")
    df["anio"] = pd.to_numeric(df.aniocolecta, errors="coerce").fillna(0).astype("int16")
    df["en_anp"] = df.anp != ""
    df = df.merge(esp[["especie", "esp_id"]], on="especie")
    hechos = (df.groupby(["esp_id", "estado", "anio", "evidencia", "en_anp"])
                .size().rename("n").reset_index())
    for c in ("estado", "evidencia"):
        hechos[c] = hechos[c].astype("category")
    hechos["esp_id"] = hechos.esp_id.astype("int16")
    hechos["n"] = hechos.n.astype("int32")

    # 6. Tabla PANDEMIA: especie x estado x año x mes x fuente (2015-2024)
    v = df[df.anio.isin(PANDEMIA_ANIOS)].copy()
    v["mes"] = pd.to_numeric(v.mescolecta, errors="coerce").fillna(0).astype("int8")
    v["coleccion"] = v.coleccion.fillna("")
    v["institucion"] = v.institucion.fillna("")
    v["fuente"] = v.apply(fuente, axis=1)
    pan = v.groupby(["esp_id", "estado", "anio", "mes", "fuente"]).size().rename("n").reset_index()
    for c in ("estado", "fuente"):
        pan[c] = pan[c].astype("category")
    pan["esp_id"] = pan.esp_id.astype("int16")
    pan["n"] = pan.n.astype("int32")
    pan.to_parquet(OUT / "pandemia.parquet", index=False)
    print(f"pandemia.parquet: {len(pan)} filas | registros {pan.n.sum()} | endémicas {int(esp.endemica.sum())}")

    esp.to_parquet(OUT / "especies.parquet", index=False)
    hechos.to_parquet(OUT / "hechos.parquet", index=False)
    print(f"especies.parquet: {len(esp)} filas | hechos.parquet: {len(hechos)} filas "
          f"| registros representados: {hechos.n.sum()}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "mamiferos.sqlite")
