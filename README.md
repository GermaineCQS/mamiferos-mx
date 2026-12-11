# La península sin turistas

Historia interactiva en **Dash** para estudiantes de secundaria y prepa: ¿qué mamíferos se dejaron
ver en **Campeche, Quintana Roo y Yucatán** antes, durante y después del encierro por COVID‑19?
Datos del **SNIB (CONABIO, corte 2026‑03‑01)**. Examen extemporáneo UA2.

**En línea:** https://mamiferos-mx.onrender.com  
**Código:** https://github.com/GermaineCQS/mamiferos-mx

## Qué es

Una sola página contada en 8 capítulos, con adivinanzas, tarjetas con foto de cada animal, datos
curiosos, un selector de estado con *drill‑down* (clic en una barra → ficha del animal) y una
animación antes / durante / después. Termina con una misión: subir tus propias fotos a NaturaLista.

**Cómo medimos:** de cada 1,000 fotos de mamíferos que la gente subió, ¿cuántas eran de cada especie?
Es una proporción (no la engaña que en 2020 saliera menos gente) y **no es un censo**: por eso la
página dice «se dejó ver más», no «hay más animales».

Fotos: iNaturalist, observaciones hechas en la península con licencia CC BY / CC BY‑NC (créditos al
pie de la página).

> Las versiones anteriores (panel «Mamíferos de México» y la página `/pandemia`) siguen en el historial
> de git; la decisión del rediseño está en la memoria (D11).

## Documentación

| Documento | Contenido |
|---|---|
| [docs/01_escenario_y_requerimientos.md](docs/01_escenario_y_requerimientos.md) | Escenario, público objetivo, objetivo de comunicación, requerimientos, plan de desarrollo |
| [docs/02_datos_y_arquitectura.md](docs/02_datos_y_arquitectura.md) | Perfilado, ETL, modelo de datos, arquitectura de callbacks, despliegue |
| [docs/03_diseno_y_narrativa.md](docs/03_diseno_y_narrativa.md) | Arco narrativo, identidad visual, justificación de cada gráfico |
| [docs/04_memoria_del_proyecto.md](docs/04_memoria_del_proyecto.md) | Memoria y análisis retrospectivo de decisiones |
| [docs/05_guion_presentacion.md](docs/05_guion_presentacion.md) | Guion de 5 min y mapa del código para cambios en vivo |

## Ejecutar en local

```bash
pip install -r requirements.txt
python app.py            # http://127.0.0.1:8050
```

### Regenerar los datos (opcional)

Los parquet ya vienen en `data/`. Para reconstruirlos desde la fuente oficial:

```bash
# descargar y descomprimir http://www.snib.mx/ejemplares/mamiferos.20260301.sqlite.zip
python data/prep.py ruta/a/mamiferos.sqlite
```

## Desplegar en Render (gratis)

1. Subir este repositorio a GitHub.
2. En <https://dashboard.render.com> → **New → Blueprint** → elegir el repositorio
   (Render lee `render.yaml`). *Alternativa:* **New → Web Service** con
   * Build command: `pip install -r requirements.txt`
   * Start command: `gunicorn app:server --workers 2 --timeout 120 --bind 0.0.0.0:$PORT`
   * Instance type: Free
3. Esperar el build (~3 min) y copiar la URL `https://….onrender.com` en este README.
4. Cada `git push` redepliega automáticamente.

> El plan gratuito se suspende tras 15 min sin visitas; la primera carga posterior tarda ~1 min.

## Fuente y licencia de datos

CONABIO. Sistema Nacional de Información sobre Biodiversidad (SNIB). Ejemplares de mamíferos,
versión 2026‑03‑01. Los registros conservan las licencias de cada proyecto de origen
(ver `mamiferoslicencia.csv` en el ZIP original). La organización y la campaña del escenario son ficticias.
