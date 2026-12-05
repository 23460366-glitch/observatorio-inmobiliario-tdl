#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Suite de Pruebas Automatizadas (Unitarias, Integridad de Datos, Cuarentena, Linaje y Estadística)
Observatorio del Mercado Inmobiliario y Renta Habitacional en la ZMVM — Trusted Data Lab
Autores:
  - Juan Antonio Ortiz Hinojosa
  - Diego Alberto Virgen Cuéllar
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
import pytest

from src.analytics_e3_e4 import (
    get_tdl_seal_certification_metrics,
    run_factorial_experiment_2k,
    run_multivariate_pca_manova_e3,
    run_time_series_forecasting_e1,
    simulate_live_ingestion_batch,
)
from src.benchmark_optimizacion_e3 import (
    load_or_run_e3_optimization_report,
    run_e3_pipeline_optimization_benchmark,
)
from src.build_reporte_final_e4 import (
    compute_psp_summary,
    main as main_build_reporte_final_e4,
)
from src.extract_bronze import (
    check_robots_txt,
    fetch_banxico_macro_series,
    generate_36_month_periods,
    generate_rental_market_bronze_series,
    main as main_extract_bronze,
)
from src.pipeline_e1 import (
    build_gold_layer_datasets,
    build_pandera_pre_silver_schema,
    detect_and_treat_outliers,
    diagnose_and_impute_missing_values,
    load_and_integrate_sources,
    main as main_pipeline_e1,
    normalize_banxico_date_to_ym,
    parse_currency_or_float,
    run_full_e1_pipeline,
    run_quality_gate_with_quarantine,
    transform_scale_discretize_and_hierarchies,
)
from src.pipeline_e2 import (
    build_colima_geospatial_gold_and_map,
    compute_sha256_short,
    create_colonia_polygon,
    enrich_silver_with_geopandas_and_lineage,
    extract_geospatial_bronze_source,
    generate_cartographic_visualizations,
    main as main_pipeline_e2,
    run_full_e2_pipeline,
    update_gold_layer_with_full_lineage,
)

BASE_DIR = Path(__file__).resolve().parent.parent


def test_bronze_extraction_and_periods():
    """Verifica que la Capa Bronce genere al menos 36 periodos mensuales consecutivos y audite robots.txt."""
    periods = generate_36_month_periods(end_year=2026, end_month=10, n_months=36)
    assert len(periods) == 36
    assert periods[0] == "2023-11"
    assert periods[-1] == "2026-10"

    robots = check_robots_txt("https://www.banxico.org.mx", "/SieAPIRest/service/v1/")
    assert "allowed" in robots
    assert robots["crawl_delay_seconds"] >= 1.0

    macro_records, macro_meta = fetch_banxico_macro_series(periods)
    assert len(macro_records) == 36
    assert "inpc_vivienda_zmvm" in macro_records[0]

    monthly_agg, listings_bronze, market_meta = generate_rental_market_bronze_series(periods, macro_records)
    assert len(monthly_agg) == 36
    assert len(listings_bronze) >= 1200
    assert market_meta["total_periodos_mensuales"] == 36


def test_parsers_and_integration_e1():
    """Verifica la limpieza de tipos monetarios, fechas BANXICO y la integración M:1 de fuentes."""
    assert parse_currency_or_float("$32,450.50 MXN") == 32450.50
    assert parse_currency_or_float(18500) == 18500.0
    assert pd.isna(parse_currency_or_float(None))
    assert pd.isna(parse_currency_or_float("N/E"))
    assert normalize_banxico_date_to_ym("01/11/2023", "2023-11") == "2023-11"
    assert normalize_banxico_date_to_ym(None, "2024-05") == "2024-05"

    df_merged, rep = load_and_integrate_sources()
    assert len(df_merged) >= 1200
    assert rep["registros_sin_match_macro"] == 0
    assert rep["conflictos_moneda_string_resueltos"] > 0
    assert rep["conflictos_categoria_tipo_inmueble_resueltos"] > 0


def test_pandera_quality_gate_and_quarantine():
    """Verifica que la Puerta de Calidad de Pandera envíe registros inválidos a cuarentena con motivo documentado."""
    df_merged, _ = load_and_integrate_sources()
    schema = build_pandera_pre_silver_schema()
    assert schema is not None

    df_valid, df_quarantine, gate_rep = run_quality_gate_with_quarantine(df_merged)
    assert len(df_valid) >= 1200
    assert len(df_quarantine) > 0
    assert "motivo_cuarentena" in df_quarantine.columns
    assert gate_rep["total_aprobados_plata"] + gate_rep["total_enviados_cuarentena"] == gate_rep["total_evaluados"]
    assert (df_valid["renta_lista_mensual_mxn"] > 1500.0).all()


def test_missing_values_outliers_and_gold_e1():
    """Verifica el diagnóstico e imputación MCAR/MAR/MNAR, detección de atípicos, escalado y Capa Oro E1."""
    df_merged, _ = load_and_integrate_sources()
    df_valid, _, _ = run_quality_gate_with_quarantine(df_merged)

    df_imp, miss_rep = diagnose_and_impute_missing_values(df_valid)
    assert df_imp["estacionamientos"].isna().sum() == 0
    assert df_imp["superficie_m2"].isna().sum() == 0
    assert df_imp["cuota_mantenimiento_mxn"].isna().sum() == 0
    assert "flag_mnar_mantenimiento" in df_imp.columns
    assert miss_rep["diagnostico_mecanismos"]["superficie_m2_MAR"]["p_value"] < 0.05

    df_out, out_rep = detect_and_treat_outliers(df_imp)
    assert "precio_m2_winsor_mxn" in df_out.columns
    assert out_rep["precio_m2_max_despues_winsor"] <= out_rep["precio_m2_max_antes_winsor"]

    df_tr, tr_rep = transform_scale_discretize_and_hierarchies(df_out)
    assert "precio_m2_mxn_minmax" in df_tr.columns
    assert "precio_m2_mxn_zscore" in df_tr.columns
    assert "jerarquia_ubicacion_completa" in df_tr.columns

    gold_datasets, red_rep = build_gold_layer_datasets(df_tr)
    assert red_rep["filas_oro_e1_series_tiempo"] == 36
    assert "oro_e2_simulacion_whatif_24m" in gold_datasets
    assert "oro_e3_comparacion_multivariada_yield" in gold_datasets


def test_geospatial_and_full_lineage_e2():
    """Verifica GeoPandas UTM 14N, linaje 100% Oro->Bronce y mapa interactivo estilo Google Earth sin watermark CARTO."""
    poly = create_colonia_polygon(19.4335, -99.1945)
    assert poly.is_valid
    assert len(poly.exterior.coords) >= 20
    assert len(compute_sha256_short("test_payload")) == 16

    gdf_col, gdf_est, geo_meta = extract_geospatial_bronze_source()
    assert len(gdf_col) == 16
    assert len(gdf_est) == 14

    gdf_silver_geo, sp_sum = enrich_silver_with_geopandas_and_lineage(gdf_col, gdf_est, geo_meta)
    assert sp_sum["total_inmuebles_georreferenciados"] == len(gdf_silver_geo)
    assert "dist_transporte_masivo_m" in gdf_silver_geo.columns
    assert "linaje_hash_registro_bronce" in gdf_silver_geo.columns

    lin_sum = update_gold_layer_with_full_lineage(gdf_silver_geo)
    assert lin_sum["registros_oro_con_linaje_completo_pct"] == 100.0
    assert lin_sum["registros_oro_huerfanos"] == 0
    build_colima_geospatial_gold_and_map()

    cart_out = generate_cartographic_visualizations(gdf_col, gdf_est)
    html_content = (BASE_DIR / cart_out["mapa_interactivo_zmvm_html" if "mapa_interactivo_zmvm_html" in cart_out else "mapa_interactivo_html"]).read_text(encoding="utf-8")
    assert "World_Imagery" in html_content
    assert "World_Boundaries_and_Places" in html_content
    assert "cartocdn.com" not in html_content


def test_statistical_analytics_e1_e2_e3_e4():
    """Verifica series de tiempo (4 modelos + Ljung-Box), factorial 2^3 y 2^(4-1), PCA/MANOVA y Sello TDL."""
    ts_res = run_time_series_forecasting_e1(horizon_months=12)
    assert len(ts_res["metricas_comparativas_modelos"]) == 4
    assert len(ts_res["pronostico_12_meses_df"]) == 12
    assert len(ts_res["pronostico_4_trimestres_df"]) >= 4

    fact_res = run_factorial_experiment_2k()
    assert len(fact_res["experimento_2_3_df"]) == 24
    assert fact_res["comparativa_2_4_vs_2_4_1"]["ahorro_experimental_pct"] == 50.0
    assert fact_res["corrida_confirmacion"]["reduccion_latencia_pct"] > 30.0

    mv_res = run_multivariate_pca_manova_e3()
    assert mv_res["pca"]["varianza_acumulada_2pc_pct"] > 70.0
    assert len(mv_res["manova_tabla_df"]) == 8
    assert mv_res["manova_tabla_df"]["Significativo_alpha_05"].all()

    tdl_res = get_tdl_seal_certification_metrics()
    assert tdl_res["kpis_sello_tdl"]["secretos_expuestos"] == 0
    assert tdl_res["kpis_sello_tdl"]["completitud_iso25012_pct"] >= 95.0

    sim_res = simulate_live_ingestion_batch(n_valid=6, n_dirty=4, persist_to_quarantine=False)
    assert sim_res["reporte_puerta_calidad"]["total_aprobados_plata"] == 6
    assert sim_res["reporte_puerta_calidad"]["total_enviados_cuarentena"] == 4


def test_colima_villa_de_alvarez_expansion_and_lineage():
    """
    Verifica la extracción, validación Pandera, Capa Oro (`oro_colima_zm.csv`, `oro_geoespacial_colima.geojson`
    y `oro_geoespacial_maestro_unificado.geojson`), completitud ISO/IEC 25012 (>= 95%), linaje en
    `catalogo_linaje_oro_a_bronce.csv`, mapa maestro unificado (`mapa_interactivo_zmvm.html` con botones `flyTo`
    y sin duplicado `mapa_interactivo_colima.html`), pronóstico y PCA/MANOVA para Colima – Villa de Álvarez.
    """
    oro_colima_csv = BASE_DIR / "data/gold/inmobiliario/oro_colima_zm.csv"
    oro_colima_geojson = BASE_DIR / "data/gold/inmobiliario/oro_geoespacial_colima.geojson"
    oro_zmg_csv = BASE_DIR / "data/gold/inmobiliario/oro_guadalajara_zmg.csv"
    oro_zmg_geojson = BASE_DIR / "data/gold/inmobiliario/oro_geoespacial_guadalajara.geojson"
    oro_unified_geojson = BASE_DIR / "data/gold/inmobiliario/oro_geoespacial_maestro_unificado.geojson"
    mapa_maestro_html = BASE_DIR / "docs/E2/mapa_interactivo_zmvm.html"
    mapa_colima_dup_html = BASE_DIR / "docs/E2/mapa_interactivo_colima.html"
    reporte_cliente_md = BASE_DIR / "docs/E4/reporte_inteligencia_cliente.md"

    assert oro_colima_csv.exists()
    assert oro_colima_geojson.exists()
    assert oro_zmg_csv.exists()
    assert oro_zmg_geojson.exists()
    assert oro_unified_geojson.exists()
    assert mapa_maestro_html.exists()
    assert not mapa_colima_dup_html.exists(), "El archivo duplicado mapa_interactivo_colima.html no debe existir"
    assert reporte_cliente_md.exists()

    # Verificar que el GeoJSON maestro unificado contiene las 32 zonas (16 ZMVM + 8 Colima-VdeA + 8 Guadalajara-ZMG)
    unified_data = json.loads(oro_unified_geojson.read_text(encoding="utf-8"))
    assert len(unified_data["features"]) == 32
    regions_set = {f["properties"]["region"] for f in unified_data["features"]}
    assert regions_set == {"ZMVM", "Colima-VdeA", "Guadalajara-ZMG"}

    # Verificar que el mapa maestro HTML contiene los 4 botones flyTo/fitBounds, controles colapsables y zoom >= 12
    master_html_text = mapa_maestro_html.read_text(encoding="utf-8")
    assert "flyTo([19.415, -99.165], 12" in master_html_text
    assert "flyTo([20.676, -103.347], 12" in master_html_text
    assert "flyTo([19.245, -103.725], 13" in master_html_text
    assert "fitBounds([[19.20, -103.80], [20.78, -99.10]]" in master_html_text
    assert "toggleTdlDropdown" in master_html_text
    assert "Ir a ciudad" in master_html_text
    assert "Leyenda" in master_html_text
    assert "z < 12" in master_html_text
    assert "collapsed: true" in master_html_text
    assert "tdl-zone-tooltip" in master_html_text
    assert "syncZoneTooltipsWithZoom" in master_html_text
    assert "Renta Mensual Estimada (dept. 70 m²):" in master_html_text
    assert "Esmeralda Norte" in master_html_text
    assert "Puerta de Hierro / Andares" in master_html_text
    assert "Providencia" in master_html_text
    assert "Polanco" in master_html_text

    df_col_gold = pd.read_csv(oro_colima_csv, encoding="utf-8")
    assert len(df_col_gold) == 8
    expected_colonias = {
        "Esmeralda Norte",
        "Esmeralda Sur",
        "Lomas de Vista Hermosa",
        "Jardines de las Lomas",
        "Zona Centro Colima",
        "Zona Universidad / Las Víboras",
        "Real Bugambilias",
        "La Comarca / Bosque Real",
    }
    assert set(df_col_gold["colonia"].tolist()) == expected_colonias

    df_zmg_gold = pd.read_csv(oro_zmg_csv, encoding="utf-8")
    assert len(df_zmg_gold) == 8
    expected_zmg_colonias = {
        "Providencia",
        "Puerta de Hierro / Andares",
        "Colonia Americana",
        "Chapalita",
        "Zapopan Centro",
        "Valle Real",
        "Ciudad del Sol",
        "Tlaquepaque Centro",
    }
    assert set(df_zmg_gold["colonia"].tolist()) == expected_zmg_colonias

    # Completitud ISO/IEC 25012 >= 95% (100% real)
    completeness_colima = (1.0 - float(df_col_gold.isna().sum().sum()) / float(df_col_gold.size)) * 100.0
    completeness_zmg = (1.0 - float(df_zmg_gold.isna().sum().sum()) / float(df_zmg_gold.size)) * 100.0
    assert completeness_colima >= 95.0
    assert completeness_zmg >= 95.0

    # Verificar trazabilidad en catalogo_linaje_oro_a_bronce.csv
    df_lineage = pd.read_csv(BASE_DIR / "data/gold/inmobiliario/catalogo_linaje_oro_a_bronce.csv", encoding="utf-8")
    colima_lineage = df_lineage[df_lineage["tabla_capa_oro"] == "data/gold/inmobiliario/oro_colima_zm.csv"]
    zmg_lineage = df_lineage[df_lineage["tabla_capa_oro"] == "data/gold/inmobiliario/oro_guadalajara_zmg.csv"]
    assert len(colima_lineage) == 8
    assert len(zmg_lineage) == 8
    assert colima_lineage["hash_lote_bronce"].str.startswith("SHA256:").all()
    assert zmg_lineage["hash_lote_bronce"].str.startswith("SHA256:").all()

    # Verificar que los datos de la ZMVM siguen intactos
    df_zmvm_gold = pd.read_csv(BASE_DIR / "data/gold/inmobiliario/oro_geoespacial_colonias_denue_osm.csv", encoding="utf-8")
    assert len(df_zmvm_gold) == 16

    # Verificar motor de pronóstico y PCA/MANOVA en modo Colima y Guadalajara
    for reg_key in ("COLIMA", "GUADALAJARA"):
        ts_reg = run_time_series_forecasting_e1(horizon_months=12, region=reg_key)
        assert len(ts_reg["pronostico_12_meses_df"]) == 12
        mv_reg = run_multivariate_pca_manova_e3(region=reg_key)
        assert len(mv_reg["pca"]["scores_colonias_df"]) == 8
        assert mv_reg["pca"]["varianza_acumulada_2pc_pct"] > 70.0


def test_e3_optimization_benchmark_and_svg_map():
    """
    Verifica los entregables de E3 (benchmark cuantitativo Antes vs. Después en tiempo, memoria y errores,
    `docs/E3/datasheet.md`, `docs/relatoria-E3.md`, `docs/E3/ENTREGA.md`) y el rediseño SVG sin emojis del mapa E2.
    """
    bench = run_e3_pipeline_optimization_benchmark(n_repeats=2)
    cached_bench = load_or_run_e3_optimization_report()
    assert cached_bench["n_registros_evaluados_por_corrida"] >= 2000

    assert bench["metricas_tiempo_ms"]["reduccion_tiempo_pct"] > 50.0
    assert bench["metricas_memoria"]["reduccion_pico_heap_pct"] > 30.0
    assert bench["metricas_memoria"]["reduccion_dataframe_ram_pct"] > 50.0
    assert bench["metricas_calidad_y_errores"]["errores_infiltrados_despues"] == 0
    assert bench["metricas_calidad_y_errores"]["reduccion_errores_pct"] == 100.0

    for rel_path in (
        "docs/E3/datasheet.md",
        "docs/E3/ENTREGA.md",
        "docs/relatoria-E3.md",
        "data/gold/inmobiliario/comparativa_optimizacion_e3.csv",
        "data/gold/inmobiliario/reporte_optimizacion_e3.json",
    ):
        p = BASE_DIR / rel_path
        assert p.exists() and p.stat().st_size > 200, f"Falta entregable requerido: {rel_path}"

    mapa_html = (BASE_DIR / "docs/E2/mapa_interactivo_zmvm.html").read_text(encoding="utf-8")
    assert "<svg" in mapa_html
    assert "Plus Jakarta Sans" in mapa_html
    assert "JetBrains Mono" in mapa_html
    for forbidden_emoji in ("🛰️", "🗺️", "🏙️", "🧭", "🌴", "🇲🇽", "🏪", "🚇", "📍", "🌎", "📊", "💡"):
        assert forbidden_emoji not in mapa_html, f"Emoji no permitido en el mapa E2: {forbidden_emoji}"

    app_code = (BASE_DIR / "tablero/app.py").read_text(encoding="utf-8")
    assert "height=520" in app_code
    assert "#38BDF8" in app_code
    assert "#10B981" in app_code
    assert "🔬 Mostrar comparativa de los 4 modelos estadísticos (SES, Holt, Holt-Winters y SARIMA)" in app_code
    assert "¿Qué significa esto para tu inversión?" in app_code
    assert "📊 Ver validación estadística de modelos (Evidencia E1 para Auditoría)" in app_code
    assert "Guadalajara – ZMG (Jalisco)" in app_code
    assert "🛰️ Mapa Satelital Interactivo (2D)" in app_code
    assert "🏙️ Vista Volumétrica (3D)" in app_code
    assert "Nivel de Precio y Equipamiento Urbano" in app_code
    assert "Rentabilidad Anual (Yield %)" in app_code
    assert "💎 Joyas de Alto Yield (Comprar)" in app_code
    assert "🏆 Zonas Prime Consolidadas" in app_code
    assert "📈 Mercado Emergente" in app_code
    assert "⚠️ Sobrevaluadas / Bajo Retorno" in app_code
    assert "🔬 Ver detalle estadístico multivariado (PCA & MANOVA - E3)" in app_code
    assert "Recomendación óptima: Ofrecer" in app_code
    assert "⚡ Velocidad y Confiabilidad de Datos: Redujimos el tiempo de procesamiento en" in app_code
    assert "⚙️ Ver Experimento Factorial 2³ y Tabla ANOVA (Evidencia de Ingeniería E2)" in app_code
    assert app_code.index("Simulador Comercial What-If a 24 Meses") < app_code.index(
        "⚙️ Ver Experimento Factorial 2³ y Tabla ANOVA (Evidencia de Ingeniería E2)"
    )
    assert "04 • Sello TDL, Demo en Vivo y Planes B2B" in app_code
    assert "▶️ Simular Llegada de Nuevos Datos (con registros corruptos)" in app_code
    assert "⚡ Auditoría de Optimización del Pipeline E3 (Antes vs. Después)" in app_code
    assert "PLAN 01 • ASESOR INDEPENDIENTE" in app_code
    assert "PLAN 02 • AGENCIA / AMPI" in app_code
    assert "PLAN 03 • DESARROLLADORA CORPORATIVA" in app_code
    assert app_code.index("Certificado Oficial Sello Trusted Data Lab") < app_code.index(
        "⚡ Auditoría de Optimización del Pipeline E3 (Antes vs. Después)"
    )
    assert "color: #0F172A" not in app_code, "No deben quedar títulos en azul marino oscuro (#0F172A) sobre fondo oscuro"


def test_entrypoints_and_zero_hardcoded_secrets():
    """Ejecuta los entrypoints principales y audita que no existan API keys ni secretos hardcodeados en el código."""
    main_extract_bronze()
    main_pipeline_e1()
    main_pipeline_e2()

    secret_pattern = re.compile(r"(AIza[0-9A-Za-z\-_]{35}|sk-[0-9A-Za-z]{32,}|ghp_[0-9A-Za-z]{30,})")
    for py_file in (BASE_DIR / "src").glob("*.py"):
        text = py_file.read_text(encoding="utf-8")
        assert not secret_pattern.search(text), f"Posible secreto detectado en {py_file.name}"


def test_e4_final_closure_package_and_relative_links():
    """
    Audita el paquete completo de cierre Entrega Final E4 (Tag `e4`):
      1. Ejecución limpia de `src/build_reporte_final_e4.py`.
      2. `docs/reporte-final.pdf` existe, pesa > 50 KB, tiene >= 8 páginas válidas y las 6 secciones.
      3. `docs/E4/reporte_inteligencia_cliente.pdf` existe, tiene <= 2 páginas y cero jerga estadística.
      4. `docs/relatoria-final.md`, `docs/E4/ENTREGA.md` y `README.md` existen con 0 enlaces relativos rotos.
    """
    from pypdf import PdfReader

    psp = compute_psp_summary()
    assert psp["total_sesiones"] >= 30
    assert psp["total_defectos"] == psp["total_defectos_cerrados"]
    assert psp["total_ape_pct"] <= 15.0

    res = main_build_reporte_final_e4()
    assert "reporte_final" in res and "reporte_cliente" in res

    rf_pdf = BASE_DIR / "docs/reporte-final.pdf"
    cl_pdf = BASE_DIR / "docs/E4/reporte_inteligencia_cliente.pdf"
    assert rf_pdf.exists() and rf_pdf.stat().st_size > 50_000
    assert cl_pdf.exists() and cl_pdf.stat().st_size > 20_000

    rf_reader = PdfReader(str(rf_pdf))
    assert len(rf_reader.pages) >= 8
    rf_text = "\n".join(page.extract_text() or "" for page in rf_reader.pages)
    for expected_phrase in (
        "Juan Antonio Ortiz Hinojosa",
        "Diego Alberto Virgen Cuéllar",
        "Arquitectura Medallion",
        "Evidencia Estadística Consolidada",
        "Sistema de Calidad",
        "Modelo de Negocio B2B",
        "Relatoría Final de Aprendizaje",
    ):
        assert expected_phrase in rf_text, f"Falta sección/frase en reporte-final.pdf: {expected_phrase}"
    assert "■" not in rf_text, "No deben existir glifos faltantes (■) en reporte-final.pdf"

    cl_reader = PdfReader(str(cl_pdf))
    assert 1 <= len(cl_reader.pages) <= 2, f"El reporte de cliente debe tener máximo 2 páginas, tiene {len(cl_reader.pages)}"
    cl_text = "\n".join(page.extract_text() or "" for page in cl_reader.pages)
    for city in ("Colima", "Guadalajara", "CDMX"):
        assert city in cl_text
    for forbidden_jargon in ("Ljung-Box", "Wilks", "Mardia", "Shapiro-Wilk", "homocedasticidad"):
        assert forbidden_jargon not in cl_text, f"Jerga estadística no permitida en reporte cliente: {forbidden_jargon}"

    md_link_re = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    for md_rel in (
        "README.md",
        "docs/E4/ENTREGA.md",
        "docs/relatoria-final.md",
        "docs/E4/reporte_inteligencia_cliente.md",
    ):
        md_file = BASE_DIR / md_rel
        assert md_file.exists() and md_file.stat().st_size > 500, f"Falta documento E4: {md_rel}"
        content = md_file.read_text(encoding="utf-8")
        for raw_target in md_link_re.findall(content):
            target = raw_target.split("#", 1)[0].strip()
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (md_file.parent / target).resolve()
            assert resolved.exists(), f"Enlace relativo roto en {md_rel}: {raw_target} -> {resolved}"

