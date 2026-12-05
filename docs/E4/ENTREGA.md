# Ficha de Entrega Técnica — Entrega Final E4 (`tag: e4`)

**Proyecto Integrador:** Observatorio Analítico del Mercado Inmobiliario y Renta Habitacional en México — *Trusted Data Lab*  
**Regiones:** ZMVM (CDMX/Edomex) • Guadalajara – ZMG (Jalisco) • Colima – Villa de Álvarez (32 zonas)  
**Institución:** Tecnológico Nacional de México (TecNM)  
**Tag de liberación:** `e4`  
**Tablero público:** https://observatorio-inmobiliario-tdl.streamlit.app (entrypoint: [`tablero/app.py`](../../tablero/app.py); local: `streamlit run tablero/app.py` → http://localhost:8501)  
**Repositorio:** https://github.com/23460366-glitch/observatorio-inmobiliario-tdl  
**Sistema de diseño UI:** [Figma — TDL PropTech Design System](https://www.figma.com/design/pa6rEWBaRk6WBv6QFYgOiX)

> [!NOTE]
> La URL de Streamlit Community Cloud corresponde al despliegue de la rama `main` con entrypoint `tablero/app.py`. Si el despliegue no está activo al momento de la revisión, el tablero se reproduce localmente con los comandos de la sección 5.

---

## 1. Integrantes y bitácoras PSP (E0 – E4)

| Integrante | Rol en E4 | Bitácora de tiempo | Bitácora de defectos |
| :--- | :--- | :--- | :--- |
| **Juan Antonio Ortiz Hinojosa** | Expansión Guadalajara–ZMG, UX ejecutiva del tablero, generador de reportes PDF. | [`tiempo-juan-antonio-ortiz-hinojosa.csv`](../../calidad/tiempo-juan-antonio-ortiz-hinojosa.csv) | [`defectos-juan-antonio-ortiz-hinojosa.csv`](../../calidad/defectos-juan-antonio-ortiz-hinojosa.csv) |
| **Diego Alberto Virgen Cuéllar** | Benchmark E3 sobre 3 regiones, linaje de 108 filas Oro, relatoría final y auditoría del tag. | [`tiempo-diego-alberto-virgen-cuellar.csv`](../../calidad/tiempo-diego-alberto-virgen-cuellar.csv) | [`defectos-diego-alberto-virgen-cuellar.csv`](../../calidad/defectos-diego-alberto-virgen-cuellar.csv) |

**Resumen PSP del equipo:** 32 sesiones • 2,150 min planeados vs 2,210 min reales (error 2.79 %) • 18/18 defectos cerrados antes de cada tag • 7.06 min promedio de corrección.

---

## 2. Entregables centrales E4

| # | Entregable | Archivo | Resultado verificado |
| :-: | :--- | :--- | :--- |
| 1 | Reporte técnico ejecutivo (6 secciones) | [`docs/reporte-final.pdf`](../reporte-final.pdf) | 9 páginas, > 1 MB, gráficas generadas desde los datos; reproducible con [`src/build_reporte_final_e4.py`](../../src/build_reporte_final_e4.py). |
| 2 | Reporte de inteligencia para clientes (≤ 2 páginas, sin jerga) | [`reporte_inteligencia_cliente.pdf`](reporte_inteligencia_cliente.pdf) • [`reporte_inteligencia_cliente.md`](reporte_inteligencia_cliente.md) | 2 páginas; Colima, Guadalajara y CDMX; recomendaciones por perfil. |
| 3 | Relatoría final E0–E4 | [`docs/relatoria-final.md`](../relatoria-final.md) | Historia por etapa, defectos clave, PSP, reflexiones individuales y declaración de IA. |
| 4 | README reproducible | [`README.md`](../../README.md) | Comandos probados de instalación, pipeline, pruebas y tablero. |

---

## 3. Matriz de evidencia por materia

| Materia | Requisito de rúbrica | Evidencia | Resultado |
| :--- | :--- | :--- | :--- |
| **Ingeniería de Datos** | Pipeline Medallion reproducible, fuentes abiertas, cuarentena, linaje | [`src/extract_bronze.py`](../../src/extract_bronze.py), [`src/pipeline_e1.py`](../../src/pipeline_e1.py), [`src/pipeline_e2.py`](../../src/pipeline_e2.py), [`catalogo_linaje_oro_a_bronce.csv`](../../data/gold/inmobiliario/catalogo_linaje_oro_a_bronce.csv), [`cuarentena_inmobiliario.csv`](../../data/silver/inmobiliario/cuarentena_inmobiliario.csv) | 3,027 Bronce → 3,019 Plata (8 en cuarentena, 0 nulos) → 108 filas Oro con `SHA-256` (100 %). |
| **Ingeniería de Datos** | Optimización medida (tiempo, memoria, errores) | [`src/benchmark_optimizacion_e3.py`](../../src/benchmark_optimizacion_e3.py), [`reporte_optimizacion_e3.json`](../../data/gold/inmobiliario/reporte_optimizacion_e3.json) | −85.90 % tiempo (7.09×), −73.48 % heap, −94.61 % RAM, 207 → 0 errores. |
| **Ingeniería de Datos** | Dataset abierto + Datasheet | [`docs/E3/datasheet.md`](../E3/datasheet.md), [`DATASHEET.md`](../../data/gold/inmobiliario/DATASHEET.md) | CC BY 4.0 / ODbL 1.0, 0 PII. |
| **Ingeniería de Datos** | Cartografía y tablero | [`mapa_interactivo_zmvm.html`](../E2/mapa_interactivo_zmvm.html), [`tablero/app.py`](../../tablero/app.py) | 32 zonas, 3 regiones, sin API keys. |
| **Análisis Estadístico** | E1 — Series de tiempo | [`pronostico_series_tiempo.ipynb`](../E1/pronostico_series_tiempo.ipynb), [`src/analytics_e3_e4.py`](../../src/analytics_e3_e4.py) | ADF, 4 modelos; Holt-Winters ZMVM MAPE 0.68 % (Ljung-Box p = 0.2512); pronóstico 12 m con IC 95 %. |
| **Análisis Estadístico** | E2 — Factorial 2³ y fracción 2⁴⁻¹ | [`experimento_factorial_2k.ipynb`](../E2/experimento_factorial_2k.ipynb) | N = 24; factor B 73.07 % de varianza; supuestos cumplidos; −52.17 % en confirmación. |
| **Análisis Estadístico** | E3 — Mardia, PCA, MANOVA | [`analisis_multivariado_pca_manova.ipynb`](../E3/analisis_multivariado_pca_manova.ipynb) | 2 PCs: 83.64 % / 78.44 % / 94.54 %; Wilks p < 0.0001 en las 3 regiones. |
| **Calidad en SI** | Plan SQA, fiabilidad, seguridad | [`plan-sqa.md`](../plan-sqa.md), [`etica-datos.md`](../etica-datos.md), [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) | MTBF 191.86 h, MTTR 8.50 min, disponibilidad 99.93 %, 0 secretos. |
| **Calidad en SI** | ISO/IEC 25010 y 25012, auditoría cruzada | [`evaluacion-iso-E2.md`](../evaluacion-iso-E2.md), [`auditoria-cruzada-E2.md`](../auditoria-cruzada-E2.md) | 0 hallazgos abiertos. |
| **Calidad en SI** | Procesos, PSP y Sello TDL | [`calidad-sello-E3.md`](../calidad-sello-E3.md), [`tests/test_pipeline.py`](../../tests/test_pipeline.py) | Sello TDL 6/6; cobertura `pytest` > 90 % en `src/`. |

---

## 4. Checklist Sello Trusted Data Lab (6/6)

| Criterio | Umbral | Valor auditado | Estado |
| :--- | :-: | :-: | :-: |
| Disponibilidad | ≥ 95 % | 99.93 % | ✅ |
| Completitud ISO/IEC 25012 | ≥ 95 % | 100.00 % (0 nulos) | ✅ |
| Cobertura `pytest --cov=src` | ≥ 60 % | > 90 % | ✅ |
| Secretos expuestos | 0 | 0 | ✅ |
| Hallazgos críticos abiertos | 0 | 0 | ✅ |
| Linaje / reproducibilidad | 100 % | 108/108 filas Oro con `SHA-256` | ✅ |

---

## 5. Reproducción rápida

```bash
git clone https://github.com/23460366-glitch/observatorio-inmobiliario-tdl.git
cd observatorio-inmobiliario-tdl
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.extract_bronze
python -m src.pipeline_e1
python -m src.pipeline_e2
python -m src.benchmark_optimizacion_e3
python -m src.build_reporte_final_e4
python -m ruff check src tests tablero
python -m pytest --cov=src --cov-fail-under=60
streamlit run tablero/app.py
```

---

## 6. Hallazgos e issues cerrados

| ID | Origen | Severidad | Descripción | Estado |
| :-: | :--- | :-: | :--- | :-: |
| `HALL-IN-01` | Auditoría cruzada E2 | Crítico | Mosaicos con error 403 / marca de agua de API key → `Esri.WorldImagery`. | Cerrado |
| `HALL-IN-02` | Auditoría cruzada E2 | Mayor | Distancias en grados → reproyección `EPSG:32614`. | Cerrado |
| `HALL-IN-03` | Auditoría cruzada E2 | Mayor | Recalcular `precio_m2` tras imputación MAR. | Cerrado |
| `HALL-IN-04` | Auditoría cruzada E2 | Menor | `FutureWarning` de `pandera` / `statsmodels`. | Cerrado |
| `DEF-JAO-01`…`09` | PSP Juan Antonio | — | 9 defectos (parseo, datos, GIS, UI Plotly). | 9/9 cerrados |
| `DEF-DAV-01`…`09` | PSP Diego Alberto | — | 9 defectos (red, CI, encoding, Streamlit). | 9/9 cerrados |
| Auditoría E4 | Generador de reportes | Menor | Comas sin comillas en 2 filas de bitácoras PSP → reescritas con `csv.writer`. | Cerrado |
