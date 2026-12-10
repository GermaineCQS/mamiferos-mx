# 3. Diseño visual y estructura narrativa

## 3.1 Arco narrativo

El panel sigue un arco clásico (planteamiento → conflicto → resolución) con una **pregunta por
capítulo**, en el orden en que una persona curiosa las haría:

| Momento | Sección | Pregunta | Mensaje clave (se recalcula con filtros) |
|---|---|---|---|
| **Gancho** | Héroe + KPI | — | "685 especies, 252 solo existen en México, 236 en riesgo". Título con tensión: *una historia que todavía estamos escribiendo*. |
| **Contexto** | Cap. 1 ¿Quiénes son? | ¿Qué tipo de mamíferos hay? | Roedores y murciélagos suman 68 % de las especies: son sobre todo pequeños y nocturnos (rompe la idea de "mamífero = jaguar"). |
| **Contexto personal** | Cap. 2 ¿Dónde viven? | ¿Qué hay en *mi* estado? | Oaxaca y Chiapas encabezan; pero más registros también reflejan dónde se ha buscado (sesgo de muestreo). |
| **Conflicto** | Cap. 3 ¿Cuáles están en riesgo? | ¿Están en peligro? | 44 % de las endémicas está en riesgo. "Si desaparecen aquí, desaparecen del planeta." |
| **Giro** | Cap. 4 ¿Cómo los hemos conocido? | ¿Quién genera este conocimiento? | Antes, museos; desde 2015, 91 % son observaciones en campo — gente con celular. |
| **Clímax / personalización** | Cap. 5 Las especies que necesitan tus ojos | ¿Qué falta? | Especies "olvidadas" sin registro desde hace décadas, con ficha individual. |
| **Resolución / llamada a la acción** | Tu turno | ¿Qué puedo hacer? | "En {tu estado} hay N especies sin registro desde 2000" + botón a NaturaLista. |

Buenas prácticas de storytelling aplicadas:

* **Títulos de acción**: cada capítulo tiene un *insight* en forma de frase completa, no un título
  descriptivo ("Ventas por mes"). El insight se **recalcula** con los filtros, de modo que la
  historia sigue siendo verdadera cuando el usuario explora.
* **Una idea por gráfico** y el gráfico elegido según la pregunta (ver 3.3).
* **De lo general a lo particular**: país → grupo → estado → especie (zoom narrativo).
* **Personalización**: el estado elegido cambia la llamada a la acción.
* **Contexto antes que detalle**: los KPI anclan la escala antes de los gráficos.
* **Reducción de ruido**: sin rejillas pesadas, sin 3D, colores apagados para lo no seleccionado.
* **Lenguaje del público**: nombres comunes primero, grupos en español ("murciélagos" en vez de
  *Chiroptera*), instrucciones de interacción explícitas bajo cada título.

## 3.2 Identidad visual

**Concepto:** *cuaderno de campo de naturalista*. Invita a la exploración y conecta con el mundo
de la observación al aire libre, más cercano a una revista de divulgación que a un reporte técnico.

| Elemento | Elección | Justificación para el público |
|---|---|---|
| Fondo | Crema `#F6F1E7` | Papel; más cálido y menos "corporativo" que el blanco puro. |
| Acento principal | Verde bosque `#16805F` | Naturaleza; asociado a conservación. |
| Acento secundario | Ocre `#DB7F1F` | Tierra; destaca la selección activa y el botón de acción. |
| Riesgo | Secuencial cálida (crema → terracota → vino) | Más oscuro = más grave; intuitivo sin leer la leyenda. |
| Titulares | **Fraunces** (serif editorial con carácter) | Tono de revista de divulgación (tipo National Geographic), atractivo para público joven. |
| Texto | **Nunito Sans** | Sans humanista, redondeada y legible en celular. |
| Componentes | Esquinas redondeadas, chips tipo "píldora" | Lenguaje de apps móviles que el público ya conoce. |

### Color con función (no decoración)

* **Categórica (tipo de evidencia):** `#16805F` museo, `#DB7F1F` observación, `#3A64C8` literatura,
  `#A34FA0` fototrampeo. Validada con un script de verificación de paleta: banda de luminosidad,
  croma mínimo, separación para daltonismo (protan/deutan/tritan) y separación en visión normal: **todas
  las verificaciones pasan**. Como la pareja más cercana está en la banda de 6–8 ΔE, se acompaña de
  leyenda y orden fijo (codificación secundaria).
* **Secuencial (mapa de mosaicos):** un solo tono verde, de claro a oscuro.
* **Riesgo:** gama cálida ordenada + **patrón de rayas** para distinguir "no endémica" sin depender
  del color.
* **Selección:** lo no seleccionado pasa a gris `#E4DED1`; la selección conserva su color.

## 3.3 Elección de cada visualización

| # | Visual | Pregunta | Por qué esta forma | Interacción de datos |
|---|---|---|---|---|
| 1 | **KPI** (4) | ¿De qué tamaño es la historia? | Un número grande ancla la escala; no requiere gráfico. | Se recalculan con todos los filtros. |
| 2 | **Treemap** orden → familia | ¿Quiénes son? | Jerarquía + proporción en un solo espacio; permite entrar a un nivel. | Clic en orden = filtra y entra a sus familias; clic en familia = filtra; métrica especies/registros. |
| 3 | **Mapa de mosaicos** (tile grid) | ¿Dónde? | Todos los estados del mismo tamaño: Tlaxcala pesa igual que Chihuahua (un coropletas exagera los estados grandes). Cumple "sin mapa de puntitos". | Clic en estado = filtra todo; 4 métricas. |
| 4 | **Barras horizontales apiladas** | ¿Cuántas en riesgo? | Categorías ordenadas por gravedad; comparación de longitudes es la tarea perceptual más precisa. | Clic en categoría = filtra. |
| 5 | **Área apilada** temporal | ¿Cómo las conocemos? | Cambio de composición en el tiempo; con modo % se ve el relevo museo → observación ciudadana. | Arrastrar = acota años de todo el panel; doble clic = reinicia; modo conteo/proporción. |
| 6 | **Ranking de barras** | ¿Cuáles faltan? | Lista ordenada legible con nombres largos; color = riesgo, ★ = endémica. | 3 vistas; clic en barra = abre ficha. |
| 7 | **Ficha de especie** (barras por año + barras por estado) | ¿Qué sé de esta especie? | Drill‑down al nivel más fino: especie × año × estado. | Buscador; resalta el estado filtrado. |
| 8 | **Tabla** desplegable | (accesibilidad) | Alternativa textual a los gráficos. | Refleja los filtros. |

## 3.4 Interactividad a nivel datos (no solo gráfica)

Ejemplo de recorrido de exploración que *cambia los datos*:

1. Clic en **Murciélagos** (treemap) → todo el panel se limita a 185 especies de murciélagos.
2. Clic en **Chiapas** (mosaico) → KPI, riesgo, serie de tiempo y ranking muestran solo murciélagos de Chiapas.
3. Clic en **Amenazada (A)** → solo murciélagos amenazados de Chiapas.
4. Arrastrar 1990–2025 en la serie de tiempo → solo registros de ese periodo.
5. Ranking "Olvidadas" → clic en la primera especie → ficha con su historia de registros.
6. La llamada a la acción dice cuántas especies de esa selección no se registran desde 2000 en Chiapas.
