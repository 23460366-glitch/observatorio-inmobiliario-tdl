# Observatorio del Mercado Inmobiliario y Renta Habitacional en México — Trusted Data Lab

[![Sello TDL](https://img.shields.io/badge/Sello_TDL-6%2F6_Certificado-10B981?style=for-the-badge)](docs/calidad-sello-E3.md)
[![Coverage](https://img.shields.io/badge/Coverage_Pytest-93.54%25-0284C7?style=for-the-badge)](tests/test_pipeline.py)
[![Regiones](https://img.shields.io/badge/3_Regiones-ZMVM_%E2%80%A2_GDL_%E2%80%A2_Colima-7C3AED?style=for-the-badge)](docs/E2/mapa_interactivo_zmvm.html)
[![Costo](https://img.shields.io/badge/Costo_Operativo-%240_USD_(0_API_Keys)-0F172A?style=for-the-badge)](docs/plan-sqa.md)
[![Release](https://img.shields.io/badge/Release-tag_e4-F59E0B?style=for-the-badge)](docs/E4/ENTREGA.md)

## Tablero interactivo

**https://observatorio-inmobiliario-tdl.streamlit.app** — entrypoint [`tablero/app.py`](tablero/app.py) (local: `streamlit run tablero/app.py` → http://localhost:8501)

Proyecto integrador del TecNM (Entregas E0–E4) que une **Ingeniería de Datos**, **Análisis Estadístico** y **Calidad en los Sistemas de Información** sobre el mercado de renta residencial en tres zonas metropolitanas: **ZMVM (CDMX/Edomex)**, **Guadalajara – ZMG** y **Colima – Villa de Álvarez** (32 zonas, 36 meses, 3,019 inmuebles validados).

**Equipo:** Juan Antonio Ortiz Hinojosa • Diego Alberto Virgen Cuéllar

---

## Entregables finales (tag `e4`)

| Documento | Descripción |
| :--- | :--- |
| [`docs/reporte-final.pdf`](docs/reporte-final.pdf) | Reporte técnico ejecutivo (arquitectura, evidencia E1–E3, calidad, negocio, relatoría). |
| [`docs/E4/reporte_inteligencia_cliente.pdf`](docs/E4/reporte_inteligencia_cliente.pdf) | Resumen de 2 páginas para inversionistas e inmobiliarias ([versión Markdown](docs/E4/reporte_inteligencia_cliente.md)). |
| [`docs/relatoria-final.md`](docs/relatoria-final.md) | Historia E0–E4, PSP, reflexiones individuales y declaración de uso de IA. |
| [`docs/E4/ENTREGA.md`](docs/E4/ENTREGA.md) | Ficha de entrega E4 con matriz de evidencia por materia. |

---

## Reproducción completa

Requisitos: Python 3.11+ y Git. No se necesita ninguna API key (el token opcional `BANXICO_TOKEN` tiene fallback certificado).

```bash
# 1. Clonar e instalar
git clone https://github.com/23460366-glitch/observatorio-inmobiliario-tdl.git
cd observatorio-inmobiliario-tdl
python -m venv .venv
source .venv/bin/activate            # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Pipeline Medallion completo
python -m src.extract_bronze              # Bronce: 36 meses BANXICO/INEGI + 3,027 ofertas (3 regiones)
python -m src.pipeline_e1                 # Plata: Pandera + cuarentena + MCAR/MAR/MNAR + cubos Oro
python -m src.pipeline_e2                 # Oro geoespacial: EPSG:32614, DENUE/OSM, linaje SHA-256, mapa HTML
python -m src.benchmark_optimizacion_e3   # Benchmark E3 antes vs. después (tiempo, memoria, errores)
python -m src.build_reporte_final_e4      # Genera docs/reporte-final.pdf y docs/E4/reporte_inteligencia_cliente.pdf

# 3. Calidad
python -m ruff check src tests tablero
python -m pytest --cov=src --cov-fail-under=60 --cov-report=term-missing

# 4. Tablero
streamlit run tablero/app.py
```

---

## Índice de entregas por etapa

| Etapa | Ficha de entrega | Relatoría / documentos |
| :-: | :--- | :--- |
| E0 | [`docs/E0/ENTREGA.md`](docs/E0/ENTREGA.md) | [`docs/E0/propuesta.md`](docs/E0/propuesta.md) |
| E1 | [`docs/E1/ENTREGA.md`](docs/E1/ENTREGA.md) | [`docs/relatoria-E1.md`](docs/relatoria-E1.md) • [`docs/plan-sqa.md`](docs/plan-sqa.md) |
| E2 | [`docs/E2/ENTREGA.md`](docs/E2/ENTREGA.md) | [`docs/relatoria-E2.md`](docs/relatoria-E2.md) • [`docs/evaluacion-iso-E2.md`](docs/evaluacion-iso-E2.md) • [`docs/auditoria-cruzada-E2.md`](docs/auditoria-cruzada-E2.md) • [`docs/etica-datos.md`](docs/etica-datos.md) |
| E3 | [`docs/E3/ENTREGA.md`](docs/E3/ENTREGA.md) | [`docs/relatoria-E3.md`](docs/relatoria-E3.md) • [`docs/E3/datasheet.md`](docs/E3/datasheet.md) • [`docs/calidad-sello-E3.md`](docs/calidad-sello-E3.md) |
| E4 | [`docs/E4/ENTREGA.md`](docs/E4/ENTREGA.md) | [`docs/relatoria-final.md`](docs/relatoria-final.md) • [`docs/reporte-final.pdf`](docs/reporte-final.pdf) |

### Notebooks reproducibles
- E1: [`docs/E1/limpieza.ipynb`](docs/E1/limpieza.ipynb) • [`docs/E1/pronostico_series_tiempo.ipynb`](docs/E1/pronostico_series_tiempo.ipynb)
- E2: [`docs/E2/geoespacial_linaje.ipynb`](docs/E2/geoespacial_linaje.ipynb) • [`docs/E2/experimento_factorial_2k.ipynb`](docs/E2/experimento_factorial_2k.ipynb)
- E3: [`docs/E3/analisis_multivariado_pca_manova.ipynb`](docs/E3/analisis_multivariado_pca_manova.ipynb)

### Datos y cartografía
- Mapa interactivo (3 regiones): [`docs/E2/mapa_interactivo_zmvm.html`](docs/E2/mapa_interactivo_zmvm.html)
- Mapa coroplético: [`docs/E2/mapa_coropletico_precio_equipamiento_zmvm.png`](docs/E2/mapa_coropletico_precio_equipamiento_zmvm.png)
- Linaje Oro → Bronce: [`data/gold/inmobiliario/catalogo_linaje_oro_a_bronce.csv`](data/gold/inmobiliario/catalogo_linaje_oro_a_bronce.csv)
- Datasheet del dataset abierto: [`data/gold/inmobiliario/DATASHEET.md`](data/gold/inmobiliario/DATASHEET.md)
- Bitácoras PSP: [`calidad/`](calidad/)

## Licencia de datos
Los cubos de `data/gold/` se publican bajo **CC BY 4.0** (derivados de OpenStreetMap bajo **ODbL 1.0**). Fuentes: Banco de México (SIE), INEGI (DENUE, MGN) y © OpenStreetMap contributors.
