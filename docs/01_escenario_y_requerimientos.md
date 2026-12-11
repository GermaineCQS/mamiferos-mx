# 1. Escenario, público, objetivos y análisis de requerimientos

## 1.1 Escenario hipotético

La **Red Ciudadana de Mastozoología** (organización ficticia) lanza en diciembre de 2026 la campaña
**#MamíferosDeMiEstado**, en alianza con plataformas de ciencia ciudadana como NaturaLista.
La campaña se difunde en redes sociales, en ferias universitarias de ciencia y en clubes de
senderismo. El enlace de cada publicación lleva a este panel.

El problema que motiva la campaña sale directamente de los datos del SNIB:

* México alberga **685 especies** de mamíferos registradas, de las cuales **201 son endémicas**
  (no existen en ningún otro país) y **236 están en alguna categoría de riesgo** de la NOM-059.
* **40 %** de las especies endémicas está en riesgo, frente a ~32 % de las no endémicas.
* **100 especies** no tienen un solo registro desde el año 2000: no sabemos si siguen ahí.
* Desde 2015, **91 %** de los registros nuevos son observaciones en campo, la mayoría tomadas por
  personas con un celular. Es decir: el conocimiento ya depende del público.

## 1.2 Público objetivo

| Atributo | Descripción |
|---|---|
| Quién | Jóvenes de 18 a 30 años: estudiantes universitarios (no necesariamente de biología), excursionistas, fotógrafos aficionados. |
| Conocimiento previo | Bajo o medio. Conocen al jaguar o al ajolote, pero no la NOM-059, ni qué es una especie endémica, ni el SNIB. |
| Dispositivo | Celular y laptop; llegan desde un enlace en redes. Tiempo de atención corto (2–5 min). |
| Motivación | Curiosidad por la naturaleza, orgullo regional ("¿qué hay en mi estado?"), sentido de utilidad. |
| Barreras | Les intimidan las tablas técnicas y los términos taxonómicos en latín. |

**Persona:** *Valeria, 22 años, estudia Diseño en Puebla, sube fotos de sus caminatas a Instagram.
Nunca ha usado NaturaLista. Si en 3 minutos descubre que en su estado hay especies que nadie ha
documentado en 25 años, quizá la próxima foto la suba también como observación científica.*

## 1.3 Objetivo de comunicación

> **Que la persona usuaria descubra que los mamíferos de México son diversos, únicos y en riesgo,
> que entienda que gran parte de lo que sabemos lo aportan hoy personas comunes, y que se sienta
> invitada a registrar observaciones en su propio estado.**

Objetivos específicos (medibles en una versión real con analítica web):

1. **Saber**: identificar al menos un dato sorprendente (endemismo, riesgo, especies "olvidadas").
2. **Explorar**: usar al menos un filtro o clic de drill‑down (su estado, un grupo, una especie).
3. **Actuar**: hacer clic en el botón "Sube tu observación a NaturaLista".

## 1.4 Análisis de requerimientos

### Requerimientos del examen → cómo se cumplen

| Requerimiento | Solución en el panel |
|---|---|
| Estructura narrativa / storytelling | Arco de 5 capítulos + gancho + llamada a la acción (ver `03_diseno_y_narrativa.md`). Cada capítulo tiene una pregunta y un *insight* escrito como frase completa que se recalcula con los filtros. |
| Diseño coherente con público y objetivo | Estética de "cuaderno de campo": papel crema, verde bosque, ocre; Fraunces (serif editorial) + Nunito Sans (sans amigable). Lenguaje coloquial, nombres comunes antes que científicos. |
| Interactividad a nivel datos | Filtros globales (orden, familia, estado, riesgo, años, evidencia, endémicas) **y** filtrado cruzado desde los propios gráficos: clic en treemap → orden/familia; clic en mosaico → estado; clic en barra de riesgo → categoría; arrastrar en la serie de tiempo → rango de años; clic en ranking → ficha de especie (drill‑down a la dimensión especie‑año‑estado). |
| Mínimo 4 elementos visuales | 7 gráficos + 4 KPI + tabla: treemap, mapa de mosaicos, barras de riesgo, área apilada temporal, ranking, ficha (barras por año y por estado). |
| Sin "mapa con puntitos" | La geografía se muestra como **mapa de mosaicos (tile grid map)**: un cuadro de igual tamaño por estado, coloreado por la métrica elegida. |
| Acceso en línea | Despliegue en Render (servicio web gratuito) con `gunicorn app:server`; ver `README.md`. |
| Documentación | Este directorio `docs/`. |

### Requerimientos funcionales

* RF1. Mostrar indicadores clave (especies, endémicas, en riesgo, registros) que reaccionen a los filtros.
* RF2. Permitir filtrar por taxonomía, geografía, categoría de riesgo, periodo y tipo de evidencia.
* RF3. Permitir seleccionar elementos dentro de los gráficos para filtrar el resto del panel.
* RF4. Mostrar el detalle de una especie (estatus, serie de tiempo, estados).
* RF5. Ofrecer una vista tabular accesible de las especies filtradas.
* RF6. Mostrar un mensaje de acción personalizado según el estado seleccionado.
* RF7. Botón para limpiar todos los filtros.

### Requerimientos no funcionales

* RNF1. Tiempo de respuesta < 1 s por interacción → los datos se pre‑agregan (81 k filas en memoria).
* RNF2. Despliegue en un plan gratuito (512 MB RAM) → archivos parquet de ~230 KB en lugar del SQLite de 2 GB.
* RNF3. Responsivo: usable en celular (rejillas que colapsan a 1–2 columnas).
* RNF4. Accesibilidad: paleta validada para daltonismo, identidad nunca solo por color (patrón de rayas
  en barras no endémicas, ★ para endémicas, leyendas y etiquetas directas), tabla alternativa.
* RNF5. Reproducibilidad: un script (`data/prep.py`) regenera los datos desde el archivo oficial.

## 1.5 Plan de desarrollo

| Fase | Actividades | Entregable |
|---|---|---|
| 1. Descubrimiento | Descarga del ZIP del SNIB, inspección del esquema SQLite (89 columnas, 1 000 085 registros), perfilado de columnas clave. | Notas de perfilado |
| 2. Definición | Escenario, público, objetivo, preguntas narrativas, boceto de capítulos. | Este documento |
| 3. ETL | Script `data/prep.py`: filtrado, normalización, categorías cortas, modelo estrella. | `especies.parquet`, `hechos.parquet` |
| 4. Diseño visual | Paleta, tipografías, elección de formas por pregunta, validación de color. | `assets/style.css` |
| 5. Desarrollo | Layout, callbacks de filtrado cruzado, textos dinámicos. | `app.py` |
| 6. Pruebas | Script de pruebas de callbacks con combinaciones extremas de filtros (0 errores) + prueba manual en navegador. | — |
| 7. Despliegue | Repositorio GitHub + Render. | URL pública |
| 8. Documentación y presentación | Documentos de arquitectura, memoria, guion. | `docs/` |
