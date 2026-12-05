# Relatoría Final de Aprendizaje — Proyecto Integrador E0 → E4 (`tag: e4`)

**Proyecto:** Observatorio Analítico del Mercado Inmobiliario y Renta Habitacional en México — *Trusted Data Lab*  
**Regiones cubiertas:** ZMVM (CDMX/Edomex) • Guadalajara – ZMG (Jalisco) • Colima – Villa de Álvarez  
**Institución:** Tecnológico Nacional de México (TecNM)  
**Materias integradas:** Ingeniería de Datos • Análisis Estadístico • Calidad en los Sistemas de Información  
**Autores:**
- **Juan Antonio Ortiz Hinojosa** — Ingeniería estadística, calidad geoespacial (GIS) y producto analítico.
- **Diego Alberto Virgen Cuéllar** — Líder SQA, contratos de datos (`Pandera`), linaje y DevSecOps.

**Documentos hermanos:** [`reporte-final.pdf`](reporte-final.pdf) • [`E4/ENTREGA.md`](E4/ENTREGA.md) • [`E4/reporte_inteligencia_cliente.pdf`](E4/reporte_inteligencia_cliente.pdf)

---

## 1. Historia cronológica del proyecto

| Etapa | Pregunta / Objetivo | Decisión técnica clave | Evidencia en el repositorio |
| :-: | :--- | :--- | :--- |
| **E0** | ¿Qué decisiones toma un actor real del mercado de renta y qué datos le faltan? | Entrevista de campo de 22 min con un administrador de 42 unidades; extractor ético de 36 meses (BANXICO SIE + INEGI) con auditoría `robots.txt`. | [`E0/propuesta.md`](E0/propuesta.md), [`E0/ENTREGA.md`](E0/ENTREGA.md), [`../src/extract_bronze.py`](../src/extract_bronze.py) |
| **E1** | Limpiar sin perder información y pronosticar 4 trimestres. | Puerta de Calidad declarativa en `Pandera` con **cuarentena documentada (0 borrados silenciosos)**; diagnóstico MCAR/MAR/MNAR; Winsorización P1–P99; comparación SES / Holt / Holt-Winters / SARIMA. | [`E1/limpieza.ipynb`](E1/limpieza.ipynb), [`E1/pronostico_series_tiempo.ipynb`](E1/pronostico_series_tiempo.ipynb), [`relatoria-E1.md`](relatoria-E1.md) |
| **E2** | Enriquecer con fuente especializada (GIS) y optimizar experimentalmente el pipeline. | Reproyección a **`EPSG:32614` (UTM 14N)**; DENUE a 500 m y transporte OSM; linaje `SHA-256` Oro → Bronce; experimento factorial **2³ con r = 3 (N = 24)** y fracción 2⁴⁻¹. | [`E2/geoespacial_linaje.ipynb`](E2/geoespacial_linaje.ipynb), [`E2/experimento_factorial_2k.ipynb`](E2/experimento_factorial_2k.ipynb), [`relatoria-E2.md`](relatoria-E2.md) |
| **E3** | Demostrar mejoras medibles y publicar el dataset abierto. | Vectorización + downcasting + cruce hash O(N); benchmark con `tracemalloc`; *Datasheet for Datasets* (CC BY 4.0 / ODbL); PCA y MANOVA; sistema UI en Figma. | [`E3/datasheet.md`](E3/datasheet.md), [`E3/analisis_multivariado_pca_manova.ipynb`](E3/analisis_multivariado_pca_manova.ipynb), [`relatoria-E3.md`](relatoria-E3.md) |
| **E4** | Cerrar el producto para clientes y jurado, con calidad certificable. | Expansión a **3 regiones / 32 zonas**; tablero ejecutivo de alto contraste; reportes PDF reproducibles (`src/build_reporte_final_e4.py`); auditoría final Sello TDL 6/6. | [`reporte-final.pdf`](reporte-final.pdf), [`../tablero/app.py`](../tablero/app.py), [`../src/build_reporte_final_e4.py`](../src/build_reporte_final_e4.py) |

### Resultados finales medidos

- **Datos:** 3,027 registros Bronce → **3,019 validados en Plata** (8 en cuarentena, 0 celdas nulas) → **108 filas Oro** con linaje `SHA-256` al 100 %.
- **Optimización E3 (3,027 registros):** tiempo medio 3,395.88 ms → **478.96 ms (−85.90 %, 7.09×)**; pico heap 13.301 → **3.528 MiB (−73.48 %)**; RAM del DataFrame 5,784.32 → **311.67 KiB (−94.61 %)**; errores infiltrados 207 → **0**. Fuente: [`reporte_optimizacion_e3.json`](../data/gold/inmobiliario/reporte_optimizacion_e3.json).
- **E1:** Holt-Winters gana el backtesting en ZMVM (**MAPE 0.68 %, Ljung-Box p = 0.2512**). Pronóstico SARIMA Q4-2027: ZMVM **$391.54/m²** (IC 95 % [377.13, 405.95]), ZMG **$318.43/m²** ([303.20, 333.66]), Colima **$217.01/m²** ([200.68, 233.33]).
- **E2:** El factor B (validación vectorizada) explica el **73.07 %** de la varianza (F = 2,525.25); supuestos cumplidos (Shapiro-Wilk p = 0.4711, Levene p = 0.6206); confirmación **233.80 → 111.84 ms/1k (−52.17 %)**.
- **E3:** 2 PCs explican **83.64 %** (ZMVM), **78.44 %** (ZMG) y **94.54 %** (Colima); MANOVA por sub-zona significativa en las tres regiones (Wilks 0.0397 / 0.0429 / 0.0447; p < 0.0001).

---

## 2. Defectos más costosos o instructivos que corregimos

| # | Defecto | Etapa / ID | Por qué fue instructivo | Corrección |
| :-: | :--- | :-: | :--- | :--- |
| 1 | Distancias calculadas en grados (`EPSG:4326`) | E2 / `DEF-JAO-06`, `HALL-IN-02` | Un error silencioso: el código "funcionaba" pero las métricas de accesibilidad eran físicamente falsas. | Reproyección a `EPSG:32614` antes de medir. |
| 2 | Mosaicos con marca de agua "API KEY REQUIRED" y error 403 | E2 / `DEF-JAO-07`, `HALL-IN-01` (Crítico) | Rompía la regla de costo $0 y 0 llaves. | `Esri.WorldImagery` + overlays de referencia públicos. |
| 3 | Inconsistencia `precio_m2` tras imputar superficie MAR | E1 / `DEF-JAO-04`, `HALL-IN-03` | Imputar una columna exige recalcular sus derivadas. | Recálculo vectorizado inmediato. |
| 4 | Pipeline base con `iterrows` y búsqueda lineal | E3 | El factorial 2³ señaló dónde optimizar; el benchmark lo confirmó (7.09×). | Vectorización, `Series.map()` y downcasting. |
| 5 | `add_vline` con anotación sobre eje categórico Plotly | E4 / `DEF-JAO-09` | Solo apareció al probar la UI con `Streamlit AppTest`. | `add_shape` + `add_annotation(yref="paper")`. |
| 6 | `st.expander` anidados | E4 / `DEF-DAV-09` | Restricción de la API de Streamlit al reorganizar la UI para clientes. | Expanders de primer nivel. |
| 7 | Comas sin comillas en comentarios de las bitácoras PSP | E4 (auditoría final) | El generador del reporte no podía leer los CSV: la calidad de los datos de proceso también se audita. | Reescritura con `csv.writer` (campos citados). |

---

## 3. Retrospectiva PSP cuantitativa (E0 – E4)

Calculada directamente de [`calidad/tiempo-*.csv`](../calidad/) y [`calidad/defectos-*.csv`](../calidad/) (el mismo cálculo se ejecuta en `compute_psp_summary()` del generador del PDF):

| Integrante | Sesiones | Planeado (min) | Real (min) | Error de estimación | Defectos (cerrados) | Tiempo total de corrección | Media por defecto |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| Juan Antonio Ortiz Hinojosa | 16 | 1,090 | 1,125 (18.75 h) | 3.21 % | 9 (9) | 65 min | 7.22 min |
| Diego Alberto Virgen Cuéllar | 16 | 1,060 | 1,085 (18.08 h) | 2.36 % | 9 (9) | 62 min | 6.89 min |
| **Equipo** | **32** | **2,150** | **2,210 (36.83 h)** | **2.79 %** (meta ≤ 15 %) | **18 (18)** | **127 min** | **7.06 min** |

**Lectura:** el error de estimación por etapa (equipo) pasó de 3.94 % en E0 a 3.81 % en E1, 3.23 % en E2 y **0.00 % en E3 y E4**; el 100 % de los defectos se eliminó antes de cada tag (*Defect Removal Yield* = 100 %, meta OQ-02 ≥ 85 %). Casi todos los defectos se inyectaron al codificar y son de tipo `50-Interfaz_Configuracion`, lo que nos dice que el riesgo principal está en las versiones de las librerías, no en la lógica estadística.

---

## 4. Reflexiones individuales

### Juan Antonio Ortiz Hinojosa
- **Ingeniería de Datos:** Aprendí que la proyección métrica y la vectorización no son detalles de estilo: sin `EPSG:32614` las distancias eran falsas, y sin vectorizar el pipeline no habría aguantado tres ciudades.
- **Análisis Estadístico:** Lo más difícil no fue ajustar SARIMA, Holt-Winters o el PCA, sino explicarlos. Convertir intervalos de confianza y componentes en "banda segura" y "cuadrantes de inversión" me obligó a entender de verdad qué significa cada número.
- **Calidad en SI:** Registrar tiempos y defectos en PSP mientras trabajaba me hizo estimar mejor (de +4.69 % en E0 a 0.00 % en E3–E4), y las pruebas de UI con `AppTest` encontraron errores que yo no habría visto a mano.

### Diego Alberto Virgen Cuéllar
- **Ingeniería de Datos:** Los contratos declarativos con cuarentena y el linaje `SHA-256` convirtieron un script de limpieza en algo que un tercero puede auditar fila por fila.
- **Análisis Estadístico:** El factorial 2³ me enseñó a decidir dónde optimizar con datos y no por intuición: el factor de validación explicaba el 73 % de la varianza, y por ahí atacamos en E3.
- **Calidad en SI:** IEEE 730, ISO/IEC 25010/25012, la auditoría cruzada y la CI en GitHub Actions no frenaron el proyecto; nos dejaron entregar cada etapa sin hallazgos críticos abiertos y a costo $0.

---

## 5. Declaración transparente de uso de IA generativa

Durante E0–E4 usamos IA generativa (un asistente de código y la integración Figma MCP) como copiloto para: (1) refactorizaciones sintácticas y vectorización con Pandas/NumPy, (2) maquetación CSS/SVG del sistema de diseño, (3) esqueletos de pruebas `pytest` y (4) borradores de redacción técnica y de los generadores PDF.

Las decisiones de arquitectura, la formulación de preguntas e hipótesis, la verificación de supuestos estadísticos (ADF, Ljung-Box, Shapiro-Wilk, Levene, Mardia, MANOVA), la curaduría de datos de las tres regiones, las bitácoras PSP y la auditoría normativa las tomamos y revisamos nosotros. Cada cifra de este documento y de `reporte-final.pdf` sale de archivos del repositorio y se regenera con `python -m src.build_reporte_final_e4`. Cuando la IA propuso cifras que no venían de los datos (por ejemplo, un intervalo de confianza de Yield o rangos de ganancia del What-If en el borrador del reporte para clientes), las detectamos y las reemplazamos por valores calculados a partir de los CSV.
