# 4. Memoria del proyecto y análisis retrospectivo

## 4.1 Cronología resumida

| Etapa | Qué se hizo | Decisión clave |
|---|---|---|
| Exploración | Descarga (373 MB → 4 GB descomprimido). Se descubrió que el ZIP trae 10 SQLite y que el principal contiene 1 M de registros de 30+ países. | Trabajar solo con `mamiferos.sqlite` y filtrar México. |
| Perfilado | Conteo de valores por columna (país, procedencia, NOM, UICN, endemismo, estado, año). | Identificar las 4 dimensiones de la historia: taxonomía, geografía, riesgo, tiempo/evidencia. |
| Primer conteo de especies | 1 510 especies "distintas" — muy por encima de las ~560 reconocidas para México. | Investigar → eran subespecies y subgéneros. Normalizar a binomio → 685. |
| Definición narrativa | Se probaron dos ángulos: (a) "especies en peligro" y (b) "lo que no sabemos". | Combinarlos: el riesgo es el conflicto; el vacío de información es lo que el público *puede* resolver → llamada a la acción concreta. |
| Diseño | Paleta y tipografía; validación de color. | Primer intento de paleta categórica falló la prueba de daltonismo (morado vs azul indistinguibles para deuteranopía). Se re‑eligieron tonos hasta pasar. |
| Desarrollo | Callbacks y filtrado cruzado. | "Los controles son el estado" en vez de un `dcc.Store` paralelo. |
| Pruebas | Script que ejecuta cada callback con combinaciones extremas (filtros vacíos, sin resultados, una sola especie) + prueba manual de cada clic en el navegador. | Se corrigió un error en el clic del treemap (se identificaba el nodo por `customdata`; se cambió a su `id`) y se verificaron los mensajes de "Sin datos". |
| Despliegue | Render + gunicorn. | Datos pre‑agregados para caber en el plan gratuito. |

## 4.2 Decisiones y su justificación (con alternativas descartadas)

### D1. Pre‑agregar en vez de consultar el SQLite en vivo
* **Alternativas:** cargar el SQLite completo; usar una base en la nube (PostgreSQL/DuckDB remoto).
* **Elegido:** parquet agregado (0.22 MB).
* **Por qué:** el SQLite pesa 2 GB (no cabe en GitHub ni en 512 MB de RAM). Las preguntas del panel
  solo necesitan conteos por especie × estado × año × evidencia.
* **Costo:** se pierde la ubicación puntual y el municipio. Aceptable: el panel no debe mostrar
  puntos, y el nivel estatal es el que conecta con el público ("mi estado").

### D2. Normalizar a especie (binomio)
* **Por qué:** con subespecies, los KPI y rankings exageraban la diversidad y aparecían "especies" con
  1 registro que en realidad son subespecies de especies comunes.
* **Costo:** se pierde el detalle subespecífico, relevante para especialistas pero no para este público.

### D3. Mapa de mosaicos en lugar de coropletas
* **Alternativa:** coropletas con GeoJSON de estados.
* **Por qué:** (1) la consigna excluye "mapa de puntitos" y un mosaico deja claro que no lo es;
  (2) en un coropletas Chihuahua domina visualmente y Tlaxcala o la CDMX casi no se ven, aunque el
  público de esos estados es tan importante como el de los grandes; (3) no requiere archivos
  geográficos externos y el clic es exacto.
* **Costo:** la forma de México es aproximada; se compensa con abreviaturas y nombre completo al pasar el cursor.

### D4. Contar especies (no registros) por defecto
* **Por qué:** los registros están muy sesgados por esfuerzo de muestreo (un solo proyecto de
  fototrampeo o la popularidad de NaturaLista en una ciudad). Contar especies es más honesto para
  hablar de diversidad. Se dejó "registros" como opción y el insight del mapa advierte del sesgo.

### D5. Filtrado cruzado con "omitir la propia dimensión"
* **Riesgo:** si cada gráfico aplicara también su propio filtro, al hacer clic en un estado el mapa
  quedaría con un solo cuadro coloreado y se perdería el contexto para comparar.
* **Solución:** cada gráfico ignora su propio filtro y en su lugar **resalta** la selección.

### D6. Exóticas fuera de los rankings de "olvidadas"
* **Problema observado:** en la vista "Olvidadas" aparecían búfalo de agua, antílope sable y órix
  (animales de ranchos cinegéticos y zoológicos) que el SNIB no marca como exóticos.
* **Solución:** lista manual de no nativas en `prep.py` y exclusión de exóticas en las vistas
  "Olvidadas" y "Menos registradas". Queda documentada y es fácil de auditar.

### D7. Mensajes que se recalculan
* **Por qué:** un insight fijo ("Oaxaca tiene más especies") se vuelve falso cuando el usuario
  filtra murciélagos de Baja California. Generar el texto a partir de los datos filtrados mantiene la
  narrativa veraz en cualquier recorrido.
* **Detalle:** se tuvo que contemplar el caso de especies extintas (la foca monje del Caribe, último
  registro en 1889) para no preguntar "¿seguirá ahí?" sobre una especie declarada extinta.

### D8. Serie de tiempo con modo proporción
* **Problema observado:** en conteos absolutos, el auge de NaturaLista (2018–2024) aplasta visualmente
  todo el siglo XX.
* **Solución:** conmutador "Número / Proporción (%)". En proporción se ve con claridad el relevo de
  museo a observación en campo, que es el giro de la historia.

### D9. Corrección del endemismo (después de la entrega)
* **Problema:** el SNIB marca el endemismo por taxón, a veces solo en una subespecie (p. ej. el mapache
  de Cozumel, *Procyon lotor insularis*). Al colapsar a especie, la primera versión marcaba la especie
  entera como endémica si **una** subespecie lo era: mapache, coatí, venado cola blanca y conejo
  aparecían como endémicos. Resultado: 252 endémicas.
* **Solución:** `es_endemica()` en `data/prep.py` decide con los registros identificados a nivel especie
  (y solo si no hay, con la mayoría de subespecies). Resultado: **201 endémicas** (51 especies corregidas);
  40 % de ellas en riesgo.
* **Lección:** validar las marcas agregadas con especies conocidas ("¿el venado cola blanca es endémico?").

### D10. Página especial «Cuando México se encerró, dejamos de ver» (`/pandemia`)
* **Pregunta:** ¿qué les pasó a los registros de mamíferos durante el confinamiento por COVID‑19?
* **Datos:** `data/pandemia.parquet` (especie × estado × año × mes × fuente, 2015–2024). La fuente separa
  ciencia ciudadana (NaturaLista/iNaturalist, Happywhale), el proyecto de monitoreo de NEM en Chiapas,
  museos y otros estudios.
* **Comparación justa:** primavera 2020 (mar–jun) contra los mismos meses de 2019, para no mezclar la
  estación del año ni el crecimiento de la ciencia ciudadana. Comparar abril contra abril exageraba la
  caída (−62 %) porque algunos abriles tienen un pico, probablemente por el City Nature Challenge;
  la primavera completa da **−28 %**, después de un enero‑febrero de 2020 con +63 %.
* **Hallazgo que corrige la lectura ingenua:** el total de 2020–2021 parece un “boom” (+78 %), pero
  ≈12,400 registros vienen de un solo proyecto en la selva de Chiapas; sin él, +27 %.
* **Límite explícito en la página:** los registros miden a quien observa, no a los animales.
* **Paleta:** 4 colores de fuente validados con `validate_palette.js` (CVD ΔE 12.6), frambuesa para el
  encierro, oro para endémicas y divergente ladrillo↔azul para el cambio.

### D11. Rediseño: una sola historia, «La península sin turistas»
* **Por qué:** al revisar D10 vimos que las gráficas (mosaicos, waffle, ranking con filtros) eran difíciles
  de leer para el público real que queríamos: **estudiantes de secundaria y prepa**. Se eliminaron el
  panel general y `/pandemia`; ahora la app es **una sola página** (`app.py`) contada como aventura.
* **Recorte geográfico:** solo **Campeche, Quintana Roo y Yucatán**. La península depende del turismo, así
  que «sin turistas» es una pregunta clara y cercana. Solo fotos de ciencia ciudadana, sin exóticas.
* **Métrica para niños:** «de cada 1,000 fotos de mamíferos, ¿cuántas eran de esta especie?» comparando
  antes (2018–19), durante (2020–21) y después (2022–23). Es una proporción, así que no la afecta que en
  2020 saliera menos gente. Siempre decimos «se dejó ver más», nunca «su población creció»: no es un censo.
* **Estructura (8 capítulos):** adivinanza de cuántas fotos se perdieron (primavera 2019 = 520 vs 2020 = 346,
  −33 %) → cómo medimos → la estrella (zorrillo manchado yucateco, 3.6 → 10.9) → tarjetas de la selva →
  adivinanza del coatí (253 → 199, el animal «de turistas») → sorpresa del mar (delfín) → «¿y en tu estado?»
  con clic en barra para abrir la ficha (*drill‑down*) → animación antes/durante/después → misión NaturaLista.
* **Fotos y datos curiosos:** cada protagonista tiene foto de iNaturalist **tomada en la península**, grado
  investigación y licencia CC BY / CC BY‑NC, con crédito y enlace. Se descartaron fotos poco claras para
  niños (coatí albino, armadillo en el agua).
* **Ruido:** en «tu estado» solo entran especies con ≥ 8 fotos antes y durante (evita murciélagos que pasan
  de 4 a 38 fotos). Campeche muestra un aviso por tener pocas fotos.
* **Hilo narrativo explícito:** la página abre con «¿Por qué hicimos esta página?» (tres preguntas guía),
  cada capítulo cierra con un recuadro «¿Qué significa esto?» y al final hay una **conclusión** que responde
  las tres preguntas con las cifras reales y propone acciones (menos ruido, no alimentar animales, etc.).
  Las frases se revisaron contra los datos por estado: por ejemplo, el mono araña bajó en Campeche, así que
  no se generaliza «los monos subieron».
* **Fotos en «¿Y en tu estado?»:** los 9 animales extra que pueden aparecer en esa gráfica también tienen foto
  de la península y dato curioso (`EXTRAS` en `app.py`).
* **Diseño:** Baloo 2 + Nunito, cada capítulo con su color (selva, playa, mar) y tres colores de tiempo
  fijos en toda la página: gris arena = antes, rosa = durante, turquesa = después.

## 4.3 Qué salió bien

* La reducción de datos (2 GB → 0.22 MB) hizo la app rápida y gratuita de alojar.
* La narrativa conecta datos con una acción concreta, en lugar de terminar en "los mamíferos están en peligro".
* El patrón de controles‑como‑estado simplificó los callbacks y la depuración.

## 4.4 Qué haría diferente / limitaciones

* **Sesgo de muestreo:** "especie sin registro desde 2000" puede significar que nadie la ha buscado
  *o* que la identificación es difícil (musarañas, murciélagos pequeños). Una versión futura debería
  normalizar por esfuerzo de muestreo.
* **Moda para el estatus:** si una especie tiene estatus distinto según subpoblación, se toma la moda;
  se pierde ese matiz.
* **Registros sin año** (≈9 %) desaparecen al acotar años. Está documentado, pero podría indicarse en
  el panel con un contador.
* **Plan gratuito:** arranque en frío de ~1 min. Para uso real: plan de pago o despliegue estático
  (p. ej. exportar a un tablero en el navegador con DuckDB‑WASM).
* **Validación con usuarios:** no se hicieron pruebas con el público objetivo; el siguiente paso sería
  probar con 5 estudiantes y medir si llegan al botón de acción.
* **Mantenimiento de la lista de exóticas:** es manual; idealmente se cruzaría con un catálogo oficial
  (p. ej. el Sistema de Información sobre Especies Invasoras de CONABIO).

## 4.5 Lecciones aprendidas

1. **Perfilar antes de diseñar.** El conteo inicial de 1 510 especies habría producido una historia
   falsa si se hubiera usado sin revisar.
2. **El color se valida, no se elige "a ojo".** La primera paleta "bonita" fallaba para daltonismo.
3. **Interactividad con propósito.** Cada interacción responde a una pregunta del público
   ("¿y en mi estado?", "¿y esta especie?"), no es decorativa.
4. **El público define el alcance.** Muchas columnas interesantes (vegetación, colector, institución)
   quedaron fuera porque no sirven al objetivo de comunicación.
