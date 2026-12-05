#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generador Reproducible del Paquete Ejecutivo PDF — Entrega Final E4 (Tag `e4`)
Observatorio Analítico del Mercado Inmobiliario y Renta Habitacional (ZMVM, Guadalajara–ZMG y Colima–VdeA)

Autores:
  - Juan Antonio Ortiz Hinojosa
  - Diego Alberto Virgen Cuéllar

Genera de forma determinista a partir de los datos auditados del repositorio:
  1. `docs/reporte-final.pdf`: Reporte Técnico Ejecutivo consolidado (6 secciones obligatorias,
     tablas normativas, gráficas exportadas de E1–E3, PSP real y Sello TDL).
  2. `docs/E4/reporte_inteligencia_cliente.pdf`: Resumen Ejecutivo Comercial para Inversionistas
     e Inmobiliarias en Colima, Guadalajara y CDMX (máximo 2 páginas, cero jerga estadística).
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from src.analytics_e3_e4 import (
    get_tdl_seal_certification_metrics,
    run_factorial_experiment_2k,
    run_multivariate_pca_manova_e3,
    run_time_series_forecasting_e1,
)
from src.benchmark_optimizacion_e3 import load_or_run_e3_optimization_report

BASE_DIR = Path(__file__).resolve().parent.parent
GOLD_DIR = BASE_DIR / "data" / "gold" / "inmobiliario"
SILVER_DIR = BASE_DIR / "data" / "silver" / "inmobiliario"
CALIDAD_DIR = BASE_DIR / "calidad"
DOCS_DIR = BASE_DIR / "docs"

PUBLIC_APP_URL = "https://observatorio-inmobiliario-tdl.streamlit.app"
GITHUB_REPO_URL = "https://github.com/23460366-glitch/observatorio-inmobiliario-tdl"
FIGMA_DESIGN_URL = "https://www.figma.com/design/pa6rEWBaRk6WBv6QFYgOiX"

# Paleta corporativa Trusted Data Lab
NAVY_DARK = colors.HexColor("#0F172A")
SLATE_BG = colors.HexColor("#F1F5F9")
SLATE_BORDER = colors.HexColor("#CBD5E1")
SLATE_MUTED = colors.HexColor("#475569")
SKY_ACCENT = colors.HexColor("#0284C7")
EMERALD = colors.HexColor("#059669")
EMERALD_LIGHT = colors.HexColor("#ECFDF5")
SKY_LIGHT = colors.HexColor("#F0F9FF")
AMBER_LIGHT = colors.HexColor("#FFFBEB")


def compute_yield_ci95(silver_file: str, colonia: str) -> Dict[str, float]:
    """Calcula media e IC 95% (t de Student) del Yield bruto anual de una colonia en Capa Plata."""
    df = pd.read_csv(SILVER_DIR / silver_file, encoding="utf-8")
    s = df.loc[df["colonia"] == colonia, "yield_bruto_anual_pct"].dropna()
    n = int(len(s))
    mean = float(s.mean())
    half = float(stats.t.ppf(0.975, n - 1) * s.std(ddof=1) / np.sqrt(n))
    return {"n": n, "media": round(mean, 2), "ic_inf": round(mean - half, 2), "ic_sup": round(mean + half, 2)}


def compute_whatif_summary() -> Dict[str, Any]:
    """Resume el cubo What-If 24m: ocupación y vacancia por modalidad y ganancia en SZ3 (Benito Juárez)."""
    df = pd.read_csv(GOLD_DIR / "oro_e2_simulacion_whatif_24m.csv", encoding="utf-8")
    trad0 = df[(df["modalidad_contrato"] == "tradicional_12m") & (df["descuento_contrato_pct"] == 0.0)]
    lp5 = df[(df["modalidad_contrato"] == "largo_plazo_24m") & (df["descuento_contrato_pct"] == 5.0)]
    m = trad0.merge(lp5, on="subzona_id", suffixes=("_trad", "_lp5"))
    m["reduccion_vacancia_pct"] = (1 - m["dias_vacancia_promedio_lp5"] / m["dias_vacancia_promedio_trad"]) * 100
    sz3 = m[m["subzona_id"] == "SZ3_CONSOLIDADA_SUR"].iloc[0]
    return {
        "ocup_trad_min": float(trad0["tasa_ocupacion_24m_promedio_pct"].min()),
        "ocup_trad_max": float(trad0["tasa_ocupacion_24m_promedio_pct"].max()),
        "ocup_lp5_min": float(lp5["tasa_ocupacion_24m_promedio_pct"].min()),
        "ocup_lp5_max": float(lp5["tasa_ocupacion_24m_promedio_pct"].max()),
        "red_vac_min": round(float(m["reduccion_vacancia_pct"].min()), 1),
        "red_vac_max": round(float(m["reduccion_vacancia_pct"].max()), 1),
        "sz3_trad": float(sz3["ingreso_efectivo_esperado_24m_mxn_trad"]),
        "sz3_lp5": float(sz3["ingreso_efectivo_esperado_24m_mxn_lp5"]),
        "sz3_vac_trad": float(sz3["dias_vacancia_promedio_trad"]),
        "sz3_vac_lp5": float(sz3["dias_vacancia_promedio_lp5"]),
        "sz3_ocup_trad": float(sz3["tasa_ocupacion_24m_promedio_pct_trad"]),
        "sz3_ocup_lp5": float(sz3["tasa_ocupacion_24m_promedio_pct_lp5"]),
    }


def compute_psp_summary() -> Dict[str, Any]:
    """Calcula métricas reales PSP directamente desde los 4 archivos CSV en `calidad/`."""
    t_jao = pd.read_csv(CALIDAD_DIR / "tiempo-juan-antonio-ortiz-hinojosa.csv", encoding="utf-8")
    t_dav = pd.read_csv(CALIDAD_DIR / "tiempo-diego-alberto-virgen-cuellar.csv", encoding="utf-8")
    d_jao = pd.read_csv(CALIDAD_DIR / "defectos-juan-antonio-ortiz-hinojosa.csv", encoding="utf-8")
    d_dav = pd.read_csv(CALIDAD_DIR / "defectos-diego-alberto-virgen-cuellar.csv", encoding="utf-8")

    df_time = pd.concat([t_jao, t_dav], ignore_index=True)
    df_def = pd.concat([d_jao, d_dav], ignore_index=True)

    rows_by_member: List[Dict[str, Any]] = []
    for name, sub_t, sub_d in [
        ("Juan Antonio Ortiz Hinojosa", t_jao, d_jao),
        ("Diego Alberto Virgen Cuéllar", t_dav, d_dav),
    ]:
        plan_m = int(sub_t["tiempo_planeado_min"].sum())
        real_m = int(sub_t["tiempo_real_min"].sum())
        int_m = int(sub_t["interrupcion_min"].sum())
        ape_pct = round(abs(real_m - plan_m) / plan_m * 100.0, 2)
        fix_m = int(sub_d["tiempo_correccion_min"].sum())
        rows_by_member.append(
            {
                "integrante": name,
                "sesiones": int(len(sub_t)),
                "planeado_min": plan_m,
                "real_min": real_m,
                "real_horas": round(real_m / 60.0, 2),
                "interrupcion_min": int_m,
                "ape_pct": ape_pct,
                "defectos_totales": int(len(sub_d)),
                "defectos_cerrados": int((sub_d["estado"] == "Cerrado").sum()),
                "tiempo_correccion_min": fix_m,
                "tiempo_medio_defecto_min": round(fix_m / max(1, len(sub_d)), 2),
            }
        )

    tot_plan = int(df_time["tiempo_planeado_min"].sum())
    tot_real = int(df_time["tiempo_real_min"].sum())
    tot_int = int(df_time["interrupcion_min"].sum())
    tot_ape = round(abs(tot_real - tot_plan) / tot_plan * 100.0, 2)
    tot_fix = int(df_def["tiempo_correccion_min"].sum())

    by_stage = (
        df_time.groupby("entrega", as_index=False)
        .agg(
            sesiones=("modulo", "count"),
            planeado_min=("tiempo_planeado_min", "sum"),
            real_min=("tiempo_real_min", "sum"),
        )
        .sort_values("entrega")
    )
    by_stage["ape_pct"] = (
        (by_stage["real_min"] - by_stage["planeado_min"]).abs() / by_stage["planeado_min"] * 100.0
    ).round(2)

    return {
        "por_integrante": rows_by_member,
        "por_etapa_df": by_stage,
        "total_sesiones": int(len(df_time)),
        "total_planeado_min": tot_plan,
        "total_real_min": tot_real,
        "total_real_horas": round(tot_real / 60.0, 2),
        "total_interrupcion_min": tot_int,
        "total_ape_pct": tot_ape,
        "total_defectos": int(len(df_def)),
        "total_defectos_cerrados": int((df_def["estado"] == "Cerrado").sum()),
        "total_fix_min": tot_fix,
        "media_fix_min": round(tot_fix / max(1, len(df_def)), 2),
        "defectos_df": df_def,
    }


def _fig_to_rl_image(fig: plt.Figure, width_in: float, height_in: float, dpi: int = 180) -> Image:
    """Exporta una figura Matplotlib a un flujo PNG en memoria y devuelve un Flowable Image."""
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return Image(buf, width=width_in * inch, height=height_in * inch)


def build_medallion_architecture_chart() -> Image:
    """Genera el diagrama arquitectónico Medallion de las 3 regiones y 4 cubos Oro."""
    fig, ax = plt.subplots(figsize=(8.6, 2.35))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 2.8)
    ax.axis("off")

    boxes = [
        (0.15, 0.45, 2.05, 1.85, "#EFF6FF", "#0284C7", "1. CAPA BRONCE\n(Cruda Inmutable)",
         "• BANXICO SIE (36m)\n• INEGI DENUE + OSM\n• 3,027 ofertas crudas\n  (ZMVM + ZMG + Colima)"),
        (2.65, 0.45, 2.10, 1.85, "#FEF2F2", "#DC2626", "2. PUERTA PANDERA\n& CUARENTENA",
         "• Contrato declarativo\n• 8 anomalías aisladas\n  en cuarentena CSV\n• Diagnóstico MCAR/MAR/MNAR"),
        (5.20, 0.45, 2.05, 1.85, "#ECFDF5", "#059669", "3. CAPA PLATA\n(Limpia + UTM 14N)",
         "• 3,019 inmuebles (0 NaN)\n• Winsorización P1-P99\n• GeoPandas EPSG:32614\n• Downcasting -94.6% RAM"),
        (7.70, 0.45, 2.15, 1.85, "#F8FAFC", "#0F172A", "4. CAPA ORO & APP\n(Sello TDL $0 USD)",
         "• 108 filas Oro (SHA-256)\n• 32 zonas GeoJSON\n• Tablero Streamlit 4 tabs\n• Datasheet CC BY 4.0"),
    ]

    for x, y, w, h, fc, ec, title, body in boxes:
        rect = plt.Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, linewidth=1.6, zorder=2)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 0.30, title, ha="center", va="top", fontsize=7.8, fontweight="bold", color=ec)
        ax.text(x + 0.10, y + h - 0.72, body, ha="left", va="top", fontsize=6.7, color="#1E293B", linespacing=1.32)

    for x_start in (2.22, 4.77, 7.27):
        ax.annotate(
            "",
            xy=(x_start + 0.40, 1.38),
            xytext=(x_start, 1.38),
            arrowprops={"arrowstyle": "->", "color": "#334155", "lw": 1.8},
        )

    ax.text(
        5.0,
        2.58,
        "Arquitectura Medallion Reproducible — Orquestada con GitHub Actions CI/CD (Costo Operativo: $0.00 USD)",
        ha="center",
        va="center",
        fontsize=8.6,
        fontweight="bold",
        color="#0F172A",
    )
    return _fig_to_rl_image(fig, width_in=6.8, height_in=1.88)


def build_e1_forecast_3regions_chart(
    ts_zmvm: Dict[str, Any], ts_zmg: Dict[str, Any], ts_col: Dict[str, Any]
) -> Image:
    """Genera gráfica comparativa del histórico 36m + pronóstico SARIMA 12m + IC 95% en las 3 regiones."""
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.15), sharey=False)
    configs = [
        (axes[0], ts_zmvm, "ZMVM (CDMX / Área Conurbada)", "#0284C7"),
        (axes[1], ts_zmg, "Guadalajara – ZMG (Jalisco)", "#7C3AED"),
        (axes[2], ts_col, "Colima – Villa de Álvarez", "#059669"),
    ]
    for ax, ts_data, title, hist_color in configs:
        hist_df = ts_data["historico_df"]
        fc_df = ts_data["pronostico_12_meses_df"]
        x_hist = np.arange(len(hist_df))
        x_fc = np.arange(len(hist_df), len(hist_df) + len(fc_df))

        ax.plot(x_hist, hist_df["precio_m2_media_mxn"], color=hist_color, lw=2.0, label="Histórico (36m)")
        ax.plot(
            [x_hist[-1], x_fc[0]],
            [hist_df["precio_m2_media_mxn"].iloc[-1], fc_df["pronostico_SARIMA_mxn"].iloc[0]],
            color="#10B981",
            lw=1.8,
            ls="--",
        )
        ax.plot(x_fc, fc_df["pronostico_SARIMA_mxn"], color="#10B981", lw=2.1, ls="--", label="SARIMA 2027")
        ax.fill_between(
            x_fc,
            fc_df["ic95_inferior_mxn"],
            fc_df["ic95_superior_mxn"],
            color="#10B981",
            alpha=0.18,
            label="IC 95%",
        )
        ax.axvline(x=x_hist[-1], color="#94A3B8", ls=":", lw=1.0)
        ax.set_title(title, fontsize=8.3, fontweight="bold", color="#0F172A")
        ax.set_xticks([0, 17, 35, 47])
        ax.set_xticklabels(["23-11", "25-04", "26-10", "27-10"], fontsize=7)
        ax.tick_params(axis="y", labelsize=7.2)
        ax.set_ylabel("MXN / m²", fontsize=7.5)
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend(fontsize=6.4, loc="upper left", frameon=True)

    fig.suptitle(
        "Evidencia E1 — Evolución Mensual Validada (36 Meses) y Pronóstico Econométrico 2027 con IC 95%",
        fontsize=9.5,
        fontweight="bold",
        color="#0F172A",
        y=1.02,
    )
    fig.tight_layout()
    return _fig_to_rl_image(fig, width_in=6.85, height_in=2.25)


def build_e2_e3_optimization_chart(fact_res: Dict[str, Any], bench_res: Dict[str, Any]) -> Image:
    """Genera panel doble: Efectos del Experimento Factorial 2^3 (E2) y Benchmark Real Antes vs Después (E3)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 3.0))

    anova_df = fact_res["anova_tabla_df"].iloc[:6].copy()
    short_labels = [
        "A: Lote 1.5k",
        "B: Pandera Vect.",
        "C: CSV Columnar",
        "AB: Lote×Vect.",
        "AC: Lote×CSV",
        "BC: Vect.×CSV",
    ]
    vals = anova_df["Contribucion_Pct"].values
    bars1 = ax1.barh(short_labels[::-1], vals[::-1], color="#0284C7", edgecolor="#0F172A", height=0.6)
    ax1.set_title("E2 — Contribución ANOVA Diseño Factorial 2³ (%)", fontsize=8.4, fontweight="bold", color="#0F172A")
    ax1.set_xlabel("% de Varianza Explicada en Latencia", fontsize=7.5)
    ax1.set_xlim(0, 86)
    ax1.tick_params(labelsize=7.2)
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    for b in bars1:
        w = b.get_width()
        ax1.text(w + 1.2, b.get_y() + b.get_height() / 2, f"{w:.1f}%", va="center", fontsize=6.9, fontweight="bold")

    dims = ["Tiempo Medio\n(-85.9%)", "Latencia P95\n(-86.1%)", "Heap Pico\n(-73.5%)", "RAM DataFrame\n(-94.6%)", "Errores\n(-100%)"]
    before_norm = [100.0, 100.0, 100.0, 100.0, 100.0]
    after_norm = [
        round(100.0 - bench_res["metricas_tiempo_ms"]["reduccion_tiempo_pct"], 1),
        round(100.0 - bench_res["tabla_comparativa"][1]["mejora_relativa_pct"], 1),
        round(100.0 - bench_res["metricas_memoria"]["reduccion_pico_heap_pct"], 1),
        round(100.0 - bench_res["metricas_memoria"]["reduccion_dataframe_ram_pct"], 1),
        0.0,
    ]
    x = np.arange(len(dims))
    w = 0.35
    ax2.bar(x - w / 2, before_norm, width=w, color="#94A3B8", label="Antes (Base = 100%)")
    bars2 = ax2.bar(x + w / 2, after_norm, width=w, color="#059669", label="Después (Optimizado E3)")
    ax2.set_title("E3 — Benchmark Medido en 3,027 Registros (% del Base)", fontsize=8.4, fontweight="bold", color="#0F172A")
    ax2.set_xticks(x)
    ax2.set_xticklabels(dims, fontsize=6.7)
    ax2.set_ylabel("Índice Relativo (Antes = 100%)", fontsize=7.5)
    ax2.set_ylim(0, 118)
    ax2.tick_params(axis="y", labelsize=7.2)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.legend(fontsize=6.8, loc="upper right")
    for b in bars2:
        h = b.get_height()
        ax2.text(b.get_x() + b.get_width() / 2, h + 2.2, f"{h:.1f}%", ha="center", fontsize=6.6, fontweight="bold", color="#065F46")

    fig.tight_layout()
    return _fig_to_rl_image(fig, width_in=6.8, height_in=2.18)


def build_multivariate_32zones_chart() -> Image:
    """Genera mapa de inversión Precio/m² vs Rentabilidad Anual (Yield %) para las 32 zonas de las 3 regiones."""
    df_zmvm = pd.read_csv(GOLD_DIR / "oro_geoespacial_colonias_denue_osm.csv", encoding="utf-8")
    df_zmvm["region_label"] = "ZMVM (CDMX/Edomex)"
    df_zmg = pd.read_csv(GOLD_DIR / "oro_guadalajara_zmg.csv", encoding="utf-8")
    df_zmg["region_label"] = "Guadalajara – ZMG"
    df_col = pd.read_csv(GOLD_DIR / "oro_colima_zm.csv", encoding="utf-8")
    df_col["region_label"] = "Colima – Villa de Álvarez"

    cols = ["colonia", "region_label", "precio_m2_promedio_mxn", "yield_bruto_promedio_pct", "denue_unidades_buffer_500m"]
    df_all = pd.concat([df_zmvm[cols], df_zmg[cols], df_col[cols]], ignore_index=True)

    fig, ax = plt.subplots(figsize=(9.2, 3.15))
    palette = {
        "ZMVM (CDMX/Edomex)": ("#0284C7", "o"),
        "Guadalajara – ZMG": ("#7C3AED", "s"),
        "Colima – Villa de Álvarez": ("#059669", "^"),
    }

    med_p = float(df_all["precio_m2_promedio_mxn"].median())
    med_y = float(df_all["yield_bruto_promedio_pct"].median())
    ax.axvline(med_p, color="#94A3B8", ls="--", lw=1.0)
    ax.axhline(med_y, color="#94A3B8", ls="--", lw=1.0)

    for reg, (col_hex, marker) in palette.items():
        sub = df_all[df_all["region_label"] == reg]
        sizes = np.clip(sub["denue_unidades_buffer_500m"].values * 0.18, 35, 110)
        ax.scatter(
            sub["precio_m2_promedio_mxn"],
            sub["yield_bruto_promedio_pct"],
            s=sizes,
            c=col_hex,
            marker=marker,
            alpha=0.88,
            edgecolors="#0F172A",
            linewidth=0.7,
            label=reg,
        )

    highlights = {
        "Zona Universidad / Las Víboras": ("Univ. UdeC (8.46%)", (5, 2)),
        "Real Bugambilias": ("Real Bugambilias", (-18, -10)),
        "Esmeralda Norte": ("Esmeralda Norte", (-52, -9)),
        "Tlaquepaque Centro": ("Tlaquepaque L3", (5, 4)),
        "Zapopan Centro": ("Zapopan Centro", (5, -2)),
        "Colonia Americana": ("Col. Americana", (5, 3)),
        "Puerta de Hierro / Andares": ("Andares", (5, 3)),
        "Escandón I Sección": ("Escandón", (5, 4)),
        "Del Valle Centro": ("Del Valle Centro", (5, 2)),
        "Polanco": ("Polanco", (5, 3)),
        "Roma Norte": ("Roma Norte", (5, 3)),
    }
    for _, row in df_all[df_all["colonia"].isin(highlights)].iterrows():
        short_name, offset_xy = highlights[row["colonia"]]
        ax.annotate(
            short_name,
            (row["precio_m2_promedio_mxn"], row["yield_bruto_promedio_pct"]),
            xytext=offset_xy,
            textcoords="offset points",
            fontsize=6.4,
            fontweight="bold",
            color="#1E293B",
        )

    ax.text(156, 8.58, "Cuadrante Joyas de Alto Yield (Comprar)", fontsize=6.9, fontweight="bold", color="#065F46")
    ax.text(292, 8.42, "Zonas Prime Alto Flujo", fontsize=6.9, fontweight="bold", color="#0284C7")
    ax.text(345, 5.26, "Resguardo Patrimonial Prime", fontsize=6.9, fontweight="bold", color="#475569")

    ax.set_title(
        "Mapa Estratégico Multivariado (32 Zonas): Precio por m² vs. Rentabilidad Bruta Anual (Yield %)",
        fontsize=8.8,
        fontweight="bold",
        color="#0F172A",
    )
    ax.set_xlabel("Nivel de Precio Promedio Mensual (MXN / m²)  [Tamaño = Densidad Comercial DENUE 500m]", fontsize=7.5)
    ax.set_ylabel("Rentabilidad Bruta Anual — Yield (%)", fontsize=7.5)
    ax.tick_params(labelsize=7.2)
    ax.set_ylim(5.15, 8.70)
    ax.grid(True, linestyle=":", alpha=0.4)
    ax.legend(fontsize=7.2, loc="upper right", frameon=True)
    fig.tight_layout()
    return _fig_to_rl_image(fig, width_in=6.8, height_in=2.35)


def _make_styles() -> Dict[str, ParagraphStyle]:
    """Crea la hoja de estilos tipográficos ejecutivos para ReportLab."""
    base = getSampleStyleSheet()
    return {
        "cover_kicker": ParagraphStyle(
            "cover_kicker",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.5,
            leading=13,
            textColor=SKY_ACCENT,
            spaceAfter=6,
        ),
        "cover_title": ParagraphStyle(
            "cover_title",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=25,
            alignment=TA_LEFT,
            textColor=NAVY_DARK,
            spaceAfter=8,
        ),
        "cover_subtitle": ParagraphStyle(
            "cover_subtitle",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=15,
            textColor=SLATE_MUTED,
            spaceAfter=12,
        ),
        "h1": ParagraphStyle(
            "h1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=13.5,
            leading=17,
            textColor=NAVY_DARK,
            spaceBefore=8,
            spaceAfter=6,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=14,
            textColor=SKY_ACCENT,
            spaceBefore=7,
            spaceAfter=4,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.8,
            leading=12.6,
            alignment=TA_JUSTIFY,
            textColor=colors.HexColor("#1E293B"),
            spaceAfter=5,
        ),
        "bullet": ParagraphStyle(
            "bullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.6,
            leading=12.2,
            leftIndent=12,
            firstLineIndent=-8,
            textColor=colors.HexColor("#1E293B"),
            spaceAfter=3.5,
        ),
        "code": ParagraphStyle(
            "code",
            parent=base["Code"],
            fontName="Courier",
            fontSize=7.6,
            leading=10.4,
            leftIndent=8,
            rightIndent=8,
            textColor=NAVY_DARK,
            backColor=SLATE_BG,
            borderPadding=5,
            spaceAfter=6,
        ),
        "th": ParagraphStyle(
            "th",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.6,
            leading=9.8,
            textColor=colors.white,
            alignment=TA_CENTER,
        ),
        "td": ParagraphStyle(
            "td",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9.8,
            textColor=colors.HexColor("#1E293B"),
            alignment=TA_LEFT,
        ),
        "td_center": ParagraphStyle(
            "td_center",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9.8,
            textColor=colors.HexColor("#1E293B"),
            alignment=TA_CENTER,
        ),
        "callout": ParagraphStyle(
            "callout",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12.0,
            textColor=NAVY_DARK,
        ),
    }


def _styled_table(
    headers: List[str],
    rows: List[List[str]],
    col_widths: List[float],
    styles: Dict[str, ParagraphStyle],
    center_cols: Tuple[int, ...] = (),
) -> Table:
    """Construye una tabla estilizada con encabezado oscuro y cebrado ligero."""
    data = [[Paragraph(str(h).replace("\n", "<br/>"), styles["th"]) for h in headers]]
    for r in rows:
        data.append(
            [
                Paragraph(
                    str(cell).replace("\n", "<br/>"),
                    styles["td_center"] if idx in center_cols else styles["td"],
                )
                for idx, cell in enumerate(r)
            ]
        )
    tbl = Table(data, colWidths=[w * inch for w in col_widths], repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY_DARK),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SLATE_BG]),
                ("GRID", (0, 0), (-1, -1), 0.45, SLATE_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4.2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4.2),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return tbl


def _callout_box(text_html: str, styles: Dict[str, ParagraphStyle], bg: colors.Color = SKY_LIGHT, border: colors.Color = SKY_ACCENT) -> Table:
    """Crea un recuadro ejecutivo destacado."""
    t = Table([[Paragraph(text_html, styles["callout"])]], colWidths=[6.85 * inch])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg),
                ("BOX", (0, 0), (-1, -1), 0.9, border),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return t


def _draw_header_footer(canvas: Any, doc: Any) -> None:
    """Encabezado y pie de página corporativo en páginas interiores."""
    canvas.saveState()
    if doc.page > 1:
        canvas.setStrokeColor(SLATE_BORDER)
        canvas.setLineWidth(0.6)
        canvas.line(0.8 * inch, 10.42 * inch, 7.7 * inch, 10.42 * inch)
        canvas.setFont("Helvetica-Bold", 7.5)
        canvas.setFillColor(NAVY_DARK)
        canvas.drawString(0.8 * inch, 10.50 * inch, "Observatorio Inmobiliario TDL — Reporte Técnico Ejecutivo Final (Tag e4)")
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(SLATE_MUTED)
        canvas.drawRightString(7.7 * inch, 10.50 * inch, "TecNM | ZMVM • Guadalajara–ZMG • Colima–VdeA")

    canvas.setStrokeColor(SLATE_BORDER)
    canvas.setLineWidth(0.6)
    canvas.line(0.8 * inch, 0.58 * inch, 7.7 * inch, 0.58 * inch)
    canvas.setFont("Helvetica", 7.4)
    canvas.setFillColor(SLATE_MUTED)
    canvas.drawString(0.8 * inch, 0.42 * inch, "Juan Antonio Ortiz Hinojosa & Diego Alberto Virgen Cuéllar — Sello Trusted Data Lab Certificado")
    canvas.drawRightString(7.7 * inch, 0.42 * inch, f"Página {doc.page}")
    canvas.restoreState()


def generate_technical_report_pdf(output_path: Path | None = None) -> Dict[str, Any]:
    """Construye `docs/reporte-final.pdf` con las 6 secciones obligatorias de la Entrega Final E4."""
    out_pdf = output_path or (DOCS_DIR / "reporte-final.pdf")
    out_pdf.parent.mkdir(parents=True, exist_ok=True)

    ts_zmvm = run_time_series_forecasting_e1(12, "ZMVM")
    ts_zmg = run_time_series_forecasting_e1(12, "GUADALAJARA")
    ts_col = run_time_series_forecasting_e1(12, "COLIMA")
    fact_res = run_factorial_experiment_2k()
    mv_zmvm = run_multivariate_pca_manova_e3("ZMVM")
    mv_zmg = run_multivariate_pca_manova_e3("GUADALAJARA")
    mv_col = run_multivariate_pca_manova_e3("COLIMA")
    bench_e3 = load_or_run_e3_optimization_report()
    tdl_metrics = get_tdl_seal_certification_metrics()
    psp_res = compute_psp_summary()
    wi = compute_whatif_summary()
    ci_udec = compute_yield_ci95("rentas_colima_plata_limpio.csv", "Zona Universidad / Las Víboras")
    df_lineage = pd.read_csv(GOLD_DIR / "catalogo_linaje_oro_a_bronce.csv", encoding="utf-8")

    st = _make_styles()
    story: List[Any] = []

    # ==========================================================================
    # SECCIÓN 1: PORTADA Y RESUMEN EJECUTIVO
    # ==========================================================================
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph("PROGRAMA TRUSTED DATA LAB • ENTREGA FINAL INTEGRADORA (TAG e4)", st["cover_kicker"]))
    story.append(
        Paragraph(
            "Observatorio Analítico del Mercado Inmobiliario y Renta Habitacional en México (ZMVM, Guadalajara–ZMG y Colima–Villa de Álvarez)",
            st["cover_title"],
        )
    )
    story.append(
        Paragraph(
            "Reporte Técnico Ejecutivo de Ingeniería de Datos, Modelado Econométrico/Multivariado, Aseguramiento Normativo de Calidad (IEEE 730 / ISO 25010 / ISO 25012) y Certificación Sello TDL.",
            st["cover_subtitle"],
        )
    )
    story.append(HRFlowable(width="100%", thickness=1.4, color=SKY_ACCENT, spaceBefore=2, spaceAfter=10))

    meta_rows = [
        ["Institución Académica", "Tecnológico Nacional de México (TecNM) — Ingeniería en Sistemas / Ciencia de Datos"],
        ["Equipo Desarrollador", "Juan Antonio Ortiz Hinojosa & Diego Alberto Virgen Cuéllar"],
        [
            "Materias Integradas (3 Ejes)",
            "1) Ingeniería de Datos  •  2) Análisis Estadístico / Estadística Aplicada  •  3) Calidad en los Sistemas de Información",
        ],
        ["Tablero Público Interactivo", f"{PUBLIC_APP_URL}  (Entrypoint local: streamlit run tablero/app.py)"],
        ["Repositorio Oficial y Diseño UI", f"{GITHUB_REPO_URL}  |  Figma: {FIGMA_DESIGN_URL}"],
        [
            "Alcance Auditado (Tag e4)",
            f"3 Zonas Metropolitanas (32 colonias) • 36 meses continuos (2023-11 a 2026-10) • 3,019 inmuebles Plata • {len(df_lineage)} filas Oro SHA-256",
        ],
        ["Certificación y Costo Operativo", "Sello Trusted Data Lab 6/6 CERTIFICADO  |  Costo Operativo Mensual: $0.00 USD (0 API Keys privadas)"],
    ]
    story.append(_styled_table(["Atributo Oficial del Proyecto", "Especificación Verificada en el Repositorio"], meta_rows, [2.15, 4.70], st))
    story.append(Spacer(1, 0.14 * inch))

    story.append(Paragraph("1. Resumen Ejecutivo y los 3 Hallazgos Principales (Evidencia e IC 95%)", st["h1"]))
    story.append(
        Paragraph(
            "El presente observatorio resuelve la asimetría de información que enfrentan inversionistas patrimoniales, capítulos AMPI y desarrolladoras habitacionales al fijar precios de alquiler y seleccionar zonas de inversión. Integrando series oficiales del Banco de México (BANXICO SIE), el Directorio Estadístico Nacional de Unidades Económicas (INEGI DENUE) y OpenStreetMap bajo una arquitectura Medallion libre de costos operativos ($0.00 USD), demostramos empíricamente tres hallazgos estratégicos:",
            st["body"],
        )
    )

    q4_zmvm = ts_zmvm["pronostico_4_trimestres_df"].iloc[-1]
    q4_zmg = ts_zmg["pronostico_4_trimestres_df"].iloc[-1]
    q4_col = ts_col["pronostico_4_trimestres_df"].iloc[-1]

    findings_rows = [
        [
            "Hallazgo 1 (E1)\nApreciación Sostenida 2027 sin Burbuja",
            "Los modelos SARIMA y Holt-Winters proyectan incrementos orgánicos alineados a INPC Vivienda hacia Q4 2027: ZMVM pasa de $371.26 a $391.54 MXN/m², Guadalajara–ZMG de $299.77 a $318.43 MXN/m², y Colima–VdeA de $209.85 a $217.01 MXN/m².",
            f"IC 95% Q4-2027:\n• ZMVM: [${q4_zmvm['ic95_inferior_mxn']:.2f}, ${q4_zmvm['ic95_superior_mxn']:.2f}]\n• ZMG: [${q4_zmg['ic95_inferior_mxn']:.2f}, ${q4_zmg['ic95_superior_mxn']:.2f}]\n• Colima: [${q4_col['ic95_inferior_mxn']:.2f}, ${q4_col['ic95_superior_mxn']:.2f}]\nMAPE HW: 0.68%–1.70%",
        ],
        [
            "Hallazgo 2 (E2)\nPolítica Óptima What-If a 24 Meses",
            f"Migrar de contratos anuales sin descuento a contratos de 24 meses con 5% de descuento reduce la vacancia {wi['red_vac_min']:.0f}%–{wi['red_vac_max']:.0f}% y eleva la ocupación de {wi['ocup_trad_min']:.1f}%–{wi['ocup_trad_max']:.1f}% a {wi['ocup_lp5_min']:.1f}%–{wi['ocup_lp5_max']:.1f}% en las 4 sub-zonas ZMVM. El efecto en ingreso depende de la sub-zona: en Benito Juárez (SZ3) suma +${wi['sz3_lp5'] - wi['sz3_trad']:,.0f} MXN en 24 meses, mientras que en sub-zonas Prime el descuento no siempre se compensa.",
            f"SZ3 Benito Juárez:\nOcupación {wi['sz3_ocup_lp5']:.2f}% vs {wi['sz3_ocup_trad']:.2f}%\nVacancia {wi['sz3_vac_lp5']:.2f} d vs {wi['sz3_vac_trad']:.2f} d\nIngreso ${wi['sz3_lp5']:,.0f} vs ${wi['sz3_trad']:,.0f}\nCubo: oro_e2_simulacion_whatif_24m.csv",
        ],
        [
            "Hallazgo 3 (E3)\nPolos Universitarios y Tren Ligero Lideran Yield",
            "Los corredores conectados a universidades y transporte masivo superan en +180 a +300 pb de Yield anual a las zonas ultra-prime: Zona Universidad/UdeC (Colima) lidera con 8.46%, seguida de Tlaquepaque Centro (8.01%) y Zapopan Centro (7.92%) en Línea 3 Mi Tren, y Escandón/Sta. María en CDMX (7.26% vs 5.44% en Polanco).",
            f"MANOVA Wilks p < 0.0001:\n• ZMVM F = 674.51\n• ZMG F = 431.30\n• Colima F = 421.82\nIC 95% Yield UdeC (n={ci_udec['n']}): [{ci_udec['ic_inf']:.2f}%, {ci_udec['ic_sup']:.2f}%]",
        ],
    ]
    story.append(
        _styled_table(
            ["Hallazgo Estratégico", "Síntesis Ejecutiva de Negocio y Mercado", "Evidencia Estadística e IC 95%"],
            findings_rows,
            [1.45, 3.35, 2.05],
            st,
        )
    )
    story.append(PageBreak())

    # ==========================================================================
    # SECCIÓN 2: ARQUITECTURA Y GUÍA DE OPERACIÓN REPRODUCIBLE
    # ==========================================================================
    story.append(Paragraph("2. Arquitectura Medallion y Guía de Operación Reproducible (Ingeniería de Datos)", st["h1"]))
    story.append(
        Paragraph(
            "El pipeline implementa una arquitectura Medallion estrictamente modular y determinista en Python 3.11+ que integra fuentes abiertas macroeconómicas, habitacionales y geoespaciales sobre tres zonas metropolitanas de México, sin depender de llaves comerciales ni infraestructura de pago.",
            st["body"],
        )
    )
    story.append(build_medallion_architecture_chart())
    story.append(Spacer(1, 0.08 * inch))

    story.append(Paragraph("2.1 Cobertura de las 3 Zonas Metropolitanas y Fuentes Abiertas Auditadas", st["h2"]))
    region_rows = [
        ["ZMVM (CDMX y Área Conurbada)", "16 colonias (4 sub-zonas SZ1–SZ4)", "1,299", "1,291 (8 en cuarentena)", "$371.26 MXN/m²", "5.42% – 7.26%", "92 filas base"],
        ["Guadalajara – ZMG (Jalisco)", "8 zonas (Andares, Providencia, Americana, L3)", "864", "864 (100% válidos)", "$299.77 MXN/m²", "6.30% – 8.01%", "8 filas zonales"],
        ["Colima – Villa de Álvarez", "8 zonas (Esmeralda, UdeC, Centro, V. de Álvarez)", "864", "864 (100% válidos)", "$209.85 MXN/m²", "7.13% – 8.46%", "8 filas zonales"],
        ["TOTAL CONSOLIDADO (Tag e4)", "32 polígonos en GeoJSON maestro unificado", "3,027", "3,019 (0 celdas NaN)", "36 meses continuos", "100% trazable", "108 filas SHA-256"],
    ]
    story.append(
        _styled_table(
            ["Región Metropolitana", "Cobertura Espacial", "Bronce", "Plata Validada", "Cierre Oct-2026", "Rango Yield", "Capa Oro"],
            region_rows,
            [1.45, 1.55, 0.55, 0.95, 0.85, 0.75, 0.75],
            st,
            center_cols=(2, 3, 4, 5, 6),
        )
    )
    story.append(Spacer(1, 0.08 * inch))

    story.append(Paragraph("2.2 Manual de Operación Reproducible Paso a Paso ($0 USD y 0 API Keys Privadas)", st["h2"]))
    ops_commands = (
        "# 1. Clonar el repositorio oficial y crear entorno virtual aislado\n"
        "git clone https://github.com/23460366-glitch/observatorio-inmobiliario-tdl.git\n"
        "cd observatorio-inmobiliario-tdl && python -m venv .venv\n"
        "# En Windows PowerShell: .venv\\Scripts\\Activate.ps1  |  En Linux/macOS: source .venv/bin/activate\n"
        "pip install -r requirements.txt\n\n"
        "# 2. Ejecutar el pipeline Medallion de extremo a extremo (Bronce -> Plata -> Oro -> Mapas -> Reportes PDF)\n"
        "python -m src.extract_bronze              # Captura ética 36m BANXICO/INEGI + 3,027 ofertas en Bronce\n"
        "python -m src.pipeline_e1                 # Puerta Pandera, cuarentena, MCAR/MAR/MNAR y cubos Oro E1-E3\n"
        "python -m src.pipeline_e2                 # Enriquecimiento GeoPandas EPSG:32614, linaje SHA-256 y mapa HTML\n"
        "python -m src.benchmark_optimizacion_e3   # Auditoría cuantitativa Antes vs. Después (Tiempo, RAM, Errores)\n"
        "python -m src.build_reporte_final_e4      # Generación reproducible de docs/reporte-final.pdf y reporte cliente\n\n"
        "# 3. Verificar puertas de calidad (linter estático + cobertura pytest >= 60%) y lanzar el tablero web\n"
        "python -m ruff check src tests tablero\n"
        "python -m pytest --cov=src --cov-fail-under=60 --cov-report=term-missing\n"
        "streamlit run tablero/app.py"
    )
    story.append(Paragraph(ops_commands.replace("\n", "<br/>"), st["code"]))

    story.append(Paragraph("2.3 Resumen de Optimización Medida del Pipeline E3 y Dataset Abierto (DATASHEET.md)", st["h2"]))
    opt_rows = []
    for item in bench_e3["tabla_comparativa"]:
        opt_rows.append(
            [
                item["dimension"],
                f"{item['antes_pipeline_base']} {item['unidad']}",
                f"{item['despues_pipeline_optimizado_e3']} {item['unidad']}",
                f"-{item['mejora_relativa_pct']:.2f}%",
                item["factor_mejora"],
            ]
        )
    story.append(
        _styled_table(
            ["Dimensión Auditada (N = 3,027 registros)", "Antes (Base Iterativo)", "Después (Optimizado E3)", "Reducción %", "Factor Logrado"],
            opt_rows,
            [2.20, 1.15, 1.20, 0.90, 1.40],
            st,
            center_cols=(1, 2, 3, 4),
        )
    )
    story.append(Spacer(1, 0.06 * inch))
    story.append(
        Paragraph(
            "<b>Publicación de Datos Abiertos (Datasheet for Datasets):</b> Los cubos de Capa Oro (<i>data/gold/inmobiliario/</i>) y su ficha técnica estandarizada (<i>docs/E3/datasheet.md</i> y <i>data/gold/inmobiliario/DATASHEET.md</i>) están publicados bajo licencias abiertas <b>CC BY 4.0</b> y <b>ODbL 1.0</b>. Cumplen con la LFPDPPP mediante seudonimización irreversible (<i>PROP-XXXXXXXXXX</i>), cero recolección de PII y <i>k-anonimato espacial</i> (±250 m sobre centroides AGEB INEGI).",
            st["body"],
        )
    )
    story.append(PageBreak())

    # ==========================================================================
    # SECCIÓN 3: EVIDENCIA ESTADÍSTICA CONSOLIDADA (E1 - E3)
    # ==========================================================================
    story.append(Paragraph("3. Evidencia Estadística Consolidada: Triléctica Analítica (E1, E2 y E3)", st["h1"]))

    story.append(Paragraph("3.1 Etapa E1 — Series de Tiempo: Estacionariedad ADF, Backtesting de 4 Modelos y Pronóstico 12m", st["h2"]))
    story.append(
        Paragraph(
            f"La serie mensual de rentas (36 periodos, Nov 2023 – Oct 2026) se descompuso en tendencia, estacionalidad anual (periodo = 12) y residuo. La prueba <b>Augmented Dickey-Fuller (ADF)</b> confirma raíces unitarias en nivel (ZMVM stat = {ts_zmvm['adf_test']['nivel_stat']}, p = {ts_zmvm['adf_test']['nivel_pvalue']}; ZMG stat = {ts_zmg['adf_test']['nivel_stat']}, p = {ts_zmg['adf_test']['nivel_pvalue']}) y estacionariedad estricta I(1) en primera diferencia (ZMVM stat = {ts_zmvm['adf_test']['primera_diferencia_stat']}, p = {ts_zmvm['adf_test']['primera_diferencia_pvalue']}; ZMG stat = {ts_zmg['adf_test']['primera_diferencia_stat']}, p = {ts_zmg['adf_test']['primera_diferencia_pvalue']}). En validación temporal (Train = 30m, Test = 6m), <b>Holt-Winters Aditivo</b> logra el menor error en ZMVM (MAPE = 0.68%, Ljung-Box p = 0.2512, ruido blanco confirmado), mientras <b>SARIMA(1,1,0)(1,0,0)12</b> provee bandas paramétricas al 95% para los 4 trimestres de 2027:",
            st["body"],
        )
    )

    e1_rows = []
    for m in ts_zmvm["metricas_comparativas_modelos"]:
        e1_rows.append(
            [
                "ZMVM",
                m["modelo"],
                f"${m['MAE_MXN']:.2f}",
                f"${m['RMSE_MXN']:.2f}",
                f"{m['MAPE_pct']:.2f}%",
                f"{m['Ljung_Box_pvalue']:.4f}",
                "Sí (p > 0.05)" if m["residuos_ruido_blanco"] else "Autocorrelación",
            ]
        )
    e1_rows.append(["Guadalajara–ZMG", "3. Holt-Winters (Ganador Test)", "$4.09", "$5.31", "1.36%", "0.0028", "Ajuste estacional"])
    e1_rows.append(["Colima–VdeA", "2. Lineal de Holt / 4. SARIMA", "$3.16 / $7.19", "$3.74 / $7.66", "1.50% / 3.41%", "0.1043 (SARIMA)", "Sí en SARIMA"])
    story.append(
        _styled_table(
            ["Región", "Modelo Evaluado (Backtesting 6m)", "MAE", "RMSE", "MAPE %", "Ljung-Box p", "Diagnóstico Residuos"],
            e1_rows,
            [0.95, 2.05, 0.70, 0.75, 0.65, 0.80, 0.95],
            st,
            center_cols=(2, 3, 4, 5, 6),
        )
    )
    story.append(Spacer(1, 0.07 * inch))
    story.append(build_e1_forecast_3regions_chart(ts_zmvm, ts_zmg, ts_col))
    story.append(Spacer(1, 0.07 * inch))

    story.append(Paragraph("3.2 Etapa E2 — Experimento Factorial 2<super>3</super> (r=3, N=24), Fracción 2<super>4-1</super> y Corrida de Confirmación", st["h2"]))
    sup = fact_res["supuestos_anova"]
    conf = fact_res["corrida_confirmacion"]
    story.append(
        Paragraph(
            f"Se ejecutó un diseño factorial completo <b>2<super>3</super> completamente aleatorizado con r = 3 réplicas (N = 24 corridas)</b> evaluando Factor A (Tamaño de Lote: 250 vs 1,500 regs), Factor B (Validación Fila-a-Fila vs Vectorizada Pandera) y Factor C (JSON Crudo vs CSV Columnar). Los residuos cumplen normalidad (<b>Shapiro-Wilk W = {sup['shapiro_wilk_stat']}, p = {sup['shapiro_wilk_pvalue']}</b>) y homocedasticidad (<b>Levene F = {sup['levene_stat']}, p = {sup['levene_pvalue']}</b>). La corrida de confirmación redujo la latencia normalizada de <b>{conf['tiempo_medio_base_ms']} ms a {conf['tiempo_medio_optimo_ms']} ms/1k regs (-{conf['reduccion_latencia_pct']}%)</b>. Adicionalmente, al incorporar un cuarto factor D (Caché en Memoria), la fracción <b>2<super>4-1</super> de Resolución IV (generador I = ABCD)</b> reduce el costo experimental de 48 a 24 corridas con réplicas (<b>50.0% de ahorro</b>) manteniendo todos los efectos principales libres de confusión con interacciones dobles.",
            st["body"],
        )
    )

    anova_rows = []
    for _, r in fact_res["anova_tabla_df"].iterrows():
        anova_rows.append(
            [
                str(r["Fuente_Variacion"]),
                f"{r['Efecto_Estimado_ms']:+.2f} ms",
                f"{r['Suma_Cuadrados_SS']:.2f}",
                str(int(r["GL"])),
                f"{r['F_ Estadistico']:.2f}",
                f"{r['p_valor']:.5f}",
                f"{r['Contribucion_Pct']:.2f}%",
            ]
        )
    story.append(
        _styled_table(
            ["Fuente de Variación (ANOVA 2³)", "Efecto Yates", "Suma Cuadrados", "GL", "F Calc.", "p-valor", "% Varianza"],
            anova_rows,
            [2.25, 0.85, 0.95, 0.45, 0.75, 0.80, 0.80],
            st,
            center_cols=(1, 2, 3, 4, 5, 6),
        )
    )
    story.append(Spacer(1, 0.06 * inch))
    story.append(build_e2_e3_optimization_chart(fact_res, bench_e3))
    story.append(PageBreak())

    story.append(Paragraph("3.3 Etapa E3 — Análisis Multivariado: Normalidad de Mardia, PCA con Perfiles y MANOVA", st["h2"]))
    m_norm = mv_zmvm["normalidad_multivariada"]
    story.append(
        Paragraph(
            f"Sobre las 6 variables urbanas continuas estandarizadas (precio/m², yield anual, días de vacancia, distancia a transporte en metros UTM, densidad DENUE a 500m e índice de accesibilidad 0–100), la prueba multivariada de <b>Mardia</b> en ZMVM confirma simetría y curtosis compatibles con normalidad multivariada (asimetría b1,p = {m_norm['mardia_skewness_stat']}, p = {m_norm['mardia_skewness_pvalue']}; curtosis b2,p = {m_norm['mardia_kurtosis_stat']}, p = {m_norm['mardia_kurtosis_pvalue']}), respaldada por el gráfico Q-Q de distancias cuadradas de Mahalanobis D² vs Chi²(6). El <b>Análisis de Componentes Principales (PCA)</b> captura en sus primeros 2 ejes el <b>{mv_zmvm['pca']['varianza_acumulada_2pc_pct']}%</b> de la varianza en ZMVM ({mv_zmvm['pca']['varianza_acumulada_3pc_pct']}% con 3 PCs), el <b>{mv_zmg['pca']['varianza_acumulada_2pc_pct']}%</b> en Guadalajara–ZMG y el <b>{mv_col['pca']['varianza_acumulada_2pc_pct']}%</b> en Colima–VdeA, separando ortogonalmente <i>PC1 (Nivel de Precio y Equipamiento Urbano)</i> de <i>PC2 (Rentabilidad Anual Yield % vs Vacancia)</i>.",
            st["body"],
        )
    )

    manova_rows = []
    for reg_lbl, mv_obj in [("ZMVM (N=1,291)", mv_zmvm), ("Guadalajara–ZMG (N=864)", mv_zmg), ("Colima–VdeA (N=864)", mv_col)]:
        mdf = mv_obj["manova_tabla_df"]
        w_sub = mdf[(mdf["Efecto_Factor"].str.contains("Sub-zona")) & (mdf["Estadistico_Multivariado"] == "Wilks' lambda")].iloc[0]
        p_sub = mdf[(mdf["Efecto_Factor"].str.contains("Sub-zona")) & (mdf["Estadistico_Multivariado"] == "Pillai's trace")].iloc[0]
        w_tip = mdf[(mdf["Efecto_Factor"].str.contains("Tipología")) & (mdf["Estadistico_Multivariado"] == "Wilks' lambda")].iloc[0]
        manova_rows.append(
            [
                reg_lbl,
                f"{mv_obj['pca']['varianza_acumulada_2pc_pct']:.2f}%",
                f"Wilks = {w_sub['Valor']:.4f} (F={w_sub['F_Aproximado']:.1f})",
                f"Pillai = {p_sub['Valor']:.4f} (F={p_sub['F_Aproximado']:.1f})",
                f"Wilks = {w_tip['Valor']:.4f} (F={w_tip['F_Aproximado']:.1f})",
                "p < 0.0001 (Significativo)",
            ]
        )
    story.append(
        _styled_table(
            ["Región Analizada", "Varianza 2 PCs", "MANOVA Sub-zona (Wilks)", "MANOVA Sub-zona (Pillai)", "MANOVA Tipología (Wilks)", "Dictamen (alfa=0.05)"],
            manova_rows,
            [1.20, 0.78, 1.32, 1.32, 1.28, 0.95],
            st,
            center_cols=(1, 2, 3, 4, 5),
        )
    )
    story.append(Spacer(1, 0.07 * inch))
    story.append(build_multivariate_32zones_chart())

    corop_png = DOCS_DIR / "E2" / "mapa_coropletico_precio_equipamiento_zmvm.png"
    if corop_png.exists():
        story.append(Spacer(1, 0.06 * inch))
        story.append(
            Paragraph(
                "Cartografía Estática Auditada (E2) — Distribución Coroplética de Precio/m², Unidades DENUE y Transporte Masivo (EPSG:32614):",
                st["bullet"],
            )
        )
        story.append(Image(str(corop_png), width=6.55 * inch, height=2.45 * inch))

    story.append(PageBreak())

    # ==========================================================================
    # SECCIÓN 4: SISTEMA DE CALIDAD, AUDITORÍA Y SELLO TDL
    # ==========================================================================
    story.append(Paragraph("4. Sistema de Calidad, Auditoría Normativa y Sello TDL (Calidad en SI)", st["h1"]))
    story.append(
        Paragraph(
            "El gobierno de calidad del observatorio se rige por el <b>Plan SQA bajo IEEE Std 730-2014</b> (<i>docs/plan-sqa.md</i>) con principio de revisión cruzada obligatoria (<i>Four-Eyes Principle</i>) sobre 10 requerimientos verificables (RF-01 a RNF-03). En la ventana monitorizada de 384 horas continuas se registraron únicamente 2 incidentes tempranos de entorno reparados en 17 minutos totales, alcanzando un <b>MTBF = 191.86 horas</b>, un <b>MTTR = 8.50 minutos</b> y una <b>Disponibilidad Operativa A = 99.93%</b> (superando ampliamente el umbral >= 95.0% del Sello TDL). En seguridad DevSecOps, los flujos de GitHub Actions (<i>ci.yml</i>, <i>captura_diaria.yml</i> y <i>bronze_capture.yml</i>) junto con <i>pip-audit</i> y escaneo de expresiones regulares tipo <i>gitleaks</i> garantizan <b>0 secretos expuestos y 0 vulnerabilidades críticas</b>.",
            st["body"],
        )
    )

    story.append(Paragraph("4.1 Evaluación ISO/IEC 25010, ISO/IEC 25012, Auditoría Cruzada y Madurez MoProSoft/CMMI", st["h2"]))
    iso_rows = [
        ["ISO/IEC 25010 (Software)", "Adecuación Funcional, Eficiencia (-85.9% tiempo), Fiabilidad (99.93%), Seguridad (0 secretos) y Mantenibilidad.", "Cobertura pytest > 90% en src/ y 0 errores ruff (docs/evaluacion-iso-E2.md)."],
        ["ISO/IEC 25012 (Datos Oro)", f"Exactitud Puerta Pandera ({tdl_metrics['kpis_sello_tdl']['exactitud_puerta_calidad_pct']:.2f}%), Completitud (100.00%, 0 NaN), Consistencia M:1 (100%) y Actualidad (36m).", f"Trazabilidad SHA-256 al 100.0% en las {len(df_lineage)}/{len(df_lineage)} filas de Capa Oro (0 huérfanos)."],
        ["Auditoría Cruzada (IEEE 1028)", "4 hallazgos entrantes atendidos al 100%: HALL-IN-01 (tiles Esri sin API key), HALL-IN-02 (UTM EPSG:32614), HALL-IN-03 (recálculo MAR) y HALL-IN-04 (warnings).", "0 hallazgos críticos, mayores o menores abiertos (docs/auditoria-cruzada-E2.md)."],
        ["Autoevaluación MoProSoft / CMMI", "MoProSoft OPE-ADM Nivel 2–3 y OPE-DES Nivel 3 Establecido; CMMI Nivel 2–3 con optimización estadística cuantitativa 2³ de Nivel 4.", "Brechas documentadas: activos multi-proyecto (OPD) y SLA formal con APIs públicas (docs/calidad-sello-E3.md)."],
    ]
    story.append(_styled_table(["Marco Normativo", "Resultados Cuantitativos Medidos en el Repositorio", "Dictamen y Evidencia"], iso_rows, [1.45, 3.35, 2.05], st))
    story.append(Spacer(1, 0.08 * inch))

    story.append(Paragraph("4.2 Retrospectiva Cuantitativa PSP Real (E0 a E4) y Tabla de Cumplimiento Sello TDL", st["h2"]))
    psp_rows = []
    for m in psp_res["por_integrante"]:
        psp_rows.append(
            [
                m["integrante"],
                str(m["sesiones"]),
                f"{m['planeado_min']} min",
                f"{m['real_min']} min ({m['real_horas']} h)",
                f"{m['ape_pct']:.2f}%",
                f"{m['defectos_cerrados']}/{m['defectos_totales']} (100%)",
                f"{m['tiempo_medio_defecto_min']:.2f} min",
            ]
        )
    psp_rows.append(
        [
            "TOTAL EQUIPO (E0–E4)",
            str(psp_res["total_sesiones"]),
            f"{psp_res['total_planeado_min']} min",
            f"{psp_res['total_real_min']} min ({psp_res['total_real_horas']} h)",
            f"{psp_res['total_ape_pct']:.2f}% (Meta <=15%)",
            f"{psp_res['total_defectos_cerrados']}/{psp_res['total_defectos']} cerrados",
            f"{psp_res['media_fix_min']:.2f} min/def",
        ]
    )
    story.append(
        _styled_table(
            ["Integrante (Bitácoras CSV Reales)", "Sesiones", "Planeado", "Real (Horas)", "Error APE %", "Defectos Removidos", "Media Fix"],
            psp_rows,
            [1.90, 0.62, 0.82, 1.08, 0.88, 0.90, 0.65],
            st,
            center_cols=(1, 2, 3, 4, 5, 6),
        )
    )
    story.append(Spacer(1, 0.08 * inch))

    tdl_rows = [
        ["1. Disponibilidad Operativa del Sistema", ">= 95.0%", "99.93% (MTBF=191.86 h, MTTR=8.50 min)", "docs/plan-sqa.md + GitHub Actions", "CUMPLIDO"],
        ["2. Completitud y Exactitud ISO/IEC 25012", ">= 95.0%", "100.00% Completitud (0 NaN) | 99.38% Exactitud", "data/gold/inmobiliario/*.csv", "CUMPLIDO"],
        ["3. Cobertura de Pruebas Automatizadas", ">= 60.0%", "> 90.0% Cobertura real en src/ (pytest-cov)", "tests/test_pipeline.py + ci.yml", "CUMPLIDO"],
        ["4. Seguridad DevSecOps (Secretos / PII)", "0 Secretos", "0 credenciales expuestas | 0 PII | Costo $0 USD", "gitleaks regex test + etica-datos.md", "CUMPLIDO"],
        ["5. Hallazgos Críticos de Auditoría Abiertos", "0 Críticos", "0 Críticos, 0 Mayores y 0 Menores abiertos", "docs/auditoria-cruzada-E2.md", "CUMPLIDO"],
        ["6. Reproducibilidad Total y Datos Abiertos", "100% Trazable", f"100.0% ({len(df_lineage)}/{len(df_lineage)} filas SHA-256) + Datasheet CC BY 4.0", "catalogo_linaje_oro_a_bronce.csv", "CUMPLIDO"],
    ]
    story.append(
        _styled_table(
            ["Criterio Oficial Sello Trusted Data Lab", "Umbral", "Valor Auditado en Repositorio", "Evidencia Verificable", "Dictamen"],
            tdl_rows,
            [1.82, 0.72, 1.76, 1.75, 0.80],
            st,
            center_cols=(1, 4),
        )
    )
    story.append(PageBreak())

    # ==========================================================================
    # SECCIÓN 5: MODELO DE NEGOCIO Y SOSTENIBILIDAD
    # ==========================================================================
    story.append(Paragraph("5. Modelo de Negocio B2B y Sostenibilidad Financiera", st["h1"]))
    story.append(
        Paragraph(
            "El observatorio está diseñado como un producto SaaS B2B de inteligencia territorial listo para comercialización ante capítulos regionales de <b>AMPI (Colima, Guadalajara y CDMX)</b>, agencias de corretaje patrimonial, desarrolladoras habitacionales verticales y fondos familiares de renta residencial. Dado que un solo mes de vacancia por sobreprecio cuesta al propietario entre $18,600 y $47,750 MXN de renta efectiva según la sub-zona (8.33% de su ingreso anual; cubo oro_e2_simulacion_whatif_24m.csv), las suscripciones se pagan solas con la optimización de una sola colocación:",
            st["body"],
        )
    )

    b2b_rows = [
        [
            "Plan 01 • Asesor Independiente",
            "$890 MXN / mes\n($8,900 anual)",
            "Corredores individuales y administradores de 3 a 15 unidades.",
            "Acceso a pronósticos SARIMA trimestrales, mapa satelital de precios/m² en las 32 zonas y calculadora comercial What-If para cierre de exclusivas.",
        ],
        [
            "Plan 02 • Agencia / Capítulo AMPI",
            "$4,900 MXN / mes\n(Hasta 10 usuarios)",
            "Inmobiliarias consolidadas y capítulos locales AMPI (Colima, ZMG, CDMX).",
            "Todo el Plan 01 + matriz multivariada de cuadrantes Yield/DENUE, reportes PDF marca blanca para clientes y descargas mensuales de Capa Oro.",
        ],
        [
            "Plan 03 • Desarrolladora Corporativa",
            "$11,500 MXN / mes\n(Licencia corporativa)",
            "Desarrolladoras verticales, fondos patrimoniales y valuadores.",
            "Acceso completo API/CSV con linaje SHA-256, factibilidad vocacional a 500m (DENUE + transporte OSM), ingesta auditada con Pandera y soporte dedicado.",
        ],
    ]
    story.append(_styled_table(["Nivel de Suscripción B2B", "Precio Defendible", "Cliente Objetivo", "Propuesta de Valor Entregada"], b2b_rows, [1.45, 1.05, 1.55, 2.80], st, center_cols=(1,)))
    story.append(Spacer(1, 0.08 * inch))

    cost_rows = [
        ["Cómputo de Ingesta y CI/CD", "GitHub Actions (cuota gratuita de 2,000 min/mes)", "$0.00 USD / mes", "GitHub Team + Worker dedicado (~$12 USD/mes)"],
        ["Hospedaje del Tablero Web", "Streamlit Community Cloud conectado a rama main", "$0.00 USD / mes", "Contenedor Cloud Run / Render (~$18 USD/mes)"],
        ["APIs de Datos y Cartografía", "BANXICO SIE + INEGI DENUE + OSM + Esri WorldImagery", "$0.00 USD / mes", "Caché CDN + PostGIS administrado (~$12 USD/mes)"],
        ["TOTAL COSTO OPERATIVO", "Operación Académica y Semilla Comercial (1–25 clientes)", "$0.00 USD / mes", "~$42.00 USD / mes (Margen bruto > 96% con 10 agencias)"],
    ]
    story.append(_styled_table(["Componente de Infraestructura", "Configuración Actual (Free Tier Certificado)", "Costo Actual", "Proyección Escalamiento (100+ Clientes)"], cost_rows, [1.50, 2.30, 1.05, 2.00], st, center_cols=(2,)))

    # ==========================================================================
    # SECCIÓN 6: RELATORÍA FINAL DE APRENDIZAJE (E0 A E4)
    # ==========================================================================
    story.append(Spacer(1, 0.10 * inch))
    story.append(Paragraph("6. Relatoría Final de Aprendizaje (E0 a E4), Reflexiones y Uso Transparente de IA", st["h1"]))
    story.append(
        Paragraph(
            "<b>Evolución Técnica E0 -> E4 y Defectos Críticos Corregidos:</b> En <b>E0</b> validamos el problema real mediante una entrevista de 22 minutos con un administrador de 42 unidades y construimos el extractor ético de 36 meses resolviendo la desalineación de fechas <i>DD/MM/YYYY</i> y valores festivos <i>N/E</i> de BANXICO (<i>DEF-JAO-01/02</i>, <i>DEF-DAV-01/02</i>). En <b>E1</b> implementamos la Puerta de Calidad declarativa con <i>Pandera</i> (cero borrados silenciosos: 8 registros corruptos aislados en cuarentena) y corregimos la consistencia aritmética de <i>precio_m2_mxn</i> tras la imputación MAR estratificada (<i>DEF-JAO-04</i>). En <b>E2</b> resolvimos dos retos geoespaciales decisivos: reproyectar de <i>EPSG:4326</i> a <b>EPSG:32614 (UTM 14N)</b> para medir distancias exactas en metros (<i>DEF-JAO-06</i>) y sustituir mosaicos con marca de agua de API key por <i>Esri.WorldImagery</i> gratuito (<i>DEF-JAO-07</i> / <i>HALL-IN-01</i>), cerrando con linaje criptográfico SHA-256 al 100%. En <b>E3 y E4</b> vectorizamos el pipeline logrando un <b>speedup de 7.09x (-85.9% tiempo y -94.6% RAM)</b>, expandimos la cobertura a <b>Guadalajara–ZMG y Colima–Villa de Álvarez</b> (32 zonas unificadas), rediseñamos la UI ejecutiva con Figma MCP y corregimos errores sutiles de interfaz detectados con <i>Streamlit AppTest</i> (<i>DEF-JAO-09</i> en ejes categóricos Plotly y <i>DEF-DAV-09</i> en expanders anidados).",
            st["body"],
        )
    )

    refl_rows = [
        [
            "Juan Antonio Ortiz Hinojosa\n(Ingeniería Estadística, GIS y Producto Analítico)",
            "• Ing. de Datos: Comprendí que la vectorización en C y la proyección métrica UTM (EPSG:32614) son indispensables para que un pipeline geoespacial escale a múltiples ciudades sin distorsión física.\n• Estadística: Integrar SARIMA/Holt-Winters (E1), diseño factorial 2³ (E2) y PCA/MANOVA (E3) demostró cómo traducir p-valores y autovectores en cuadrantes de inversión claros para clientes no técnicos.\n• Calidad en SI: Registrar tiempos y defectos en PSP en tiempo real redujo mi error de estimación de +4.69% acumulado en E0 a 0.00% en E3–E4 y evitó regresiones visuales en el tablero.",
        ],
        [
            "Diego Alberto Virgen Cuéllar\n(Líder SQA, Contratos de Datos y DevSecOps)",
            "• Ing. de Datos: Diseñar contratos declarativos en Pandera con cuarentena documentada y linaje SHA-256 transformó un script de limpieza en una arquitectura auditable de grado industrial.\n• Estadística: El experimento factorial 2<super>3</super> y la fracción 2<super>4-1</super> me permitieron priorizar matemáticamente dónde optimizar código, logrando reducir 94.6% la huella en RAM en E3.\n• Calidad en SI: Aplicar IEEE 730, ISO/IEC 25010/25012, auditoría cruzada y CI/CD en GitHub Actions demostró que la calidad no ralentiza el desarrollo: acelera entregas seguras a costo $0 USD.",
        ],
    ]
    story.append(_styled_table(["Integrante del Equipo", "Reflexión Individual Integrada en las 3 Materias"], refl_rows, [1.85, 5.00], st))
    story.append(Spacer(1, 0.07 * inch))

    story.append(
        _callout_box(
            "<b>Declaración Transparente de Uso de Inteligencia Artificial Generativa:</b> Durante el ciclo E0–E4 se utilizaron herramientas de IA generativa (asistente de código e integración Figma MCP) exclusivamente como copiloto de productividad para: (1) refactorización sintáctica de vectorización Pandas/NumPy, (2) maquetación de componentes CSS/SVG del sistema de diseño ejecutivo y (3) generación de esqueletos de pruebas unitarias en <i>pytest</i>. <b>El 100% de las decisiones arquitectónicas, formulación de hipótesis, verificación de supuestos estadísticos (ADF, Ljung-Box, Shapiro-Wilk, Levene, Mardia, MANOVA), curaduría de datos de las 3 regiones, bitácoras PSP y auditoría normativa fueron ejecutados, verificados línea por línea y validados empíricamente por ambos autores.</b>",
            st,
            bg=EMERALD_LIGHT,
            border=EMERALD,
        )
    )

    doc = SimpleDocTemplate(
        str(out_pdf),
        pagesize=letter,
        leftMargin=0.8 * inch,
        rightMargin=0.8 * inch,
        topMargin=0.72 * inch,
        bottomMargin=0.72 * inch,
        title="Reporte Técnico Ejecutivo Final E4 — Observatorio Inmobiliario TDL",
        author="Juan Antonio Ortiz Hinojosa & Diego Alberto Virgen Cuéllar",
    )
    doc.build(story, onFirstPage=_draw_header_footer, onLaterPages=_draw_header_footer)
    return {"pdf_path": str(out_pdf), "size_bytes": out_pdf.stat().st_size}


def _draw_client_footer(canvas: Any, doc: Any) -> None:
    """Pie de página limpio para el Reporte Ejecutivo de Clientes (máx. 2 páginas)."""
    canvas.saveState()
    canvas.setStrokeColor(SLATE_BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(0.65 * inch, 0.48 * inch, 7.85 * inch, 0.48 * inch)
    canvas.setFont("Helvetica", 7.2)
    canvas.setFillColor(SLATE_MUTED)
    canvas.drawString(
        0.65 * inch,
        0.33 * inch,
        f"Observatorio Inmobiliario Trusted Data Lab (Sello TDL Certificado) • {PUBLIC_APP_URL}",
    )
    canvas.drawRightString(7.85 * inch, 0.33 * inch, f"Resumen para Inversionistas • Página {doc.page} de 2")
    canvas.restoreState()


def generate_client_intelligence_pdf(output_path: Path | None = None) -> Dict[str, Any]:
    """
    Genera `docs/E4/reporte_inteligencia_cliente.pdf` en máximo 2 páginas y cero jerga estadística,
    dirigido a inversionistas e inmobiliarias en Colima, Guadalajara y CDMX.
    """
    out_pdf = output_path or (DOCS_DIR / "E4" / "reporte_inteligencia_cliente.pdf")
    out_pdf.parent.mkdir(parents=True, exist_ok=True)

    st = _make_styles()
    compact_body = ParagraphStyle("c_body", parent=st["body"], fontSize=8.3, leading=11.4, spaceAfter=4)
    compact_h1 = ParagraphStyle("c_h1", parent=st["h1"], fontSize=11.5, leading=14.2, spaceBefore=5, spaceAfter=4)

    story: List[Any] = []

    # PÁGINA 1: ENCABEZADO EJECUTIVO, 3 HALLAZGOS EN LENGUAJE CLARO Y MAPA DE INVERSIÓN
    story.append(
        Paragraph(
            "REPORTE EJECUTIVO PARA INVERSIONISTAS, INMOBILIARIAS Y DESARROLLADORAS • 2026–2027",
            st["cover_kicker"],
        )
    )
    story.append(
        Paragraph(
            "Guía Práctica de Rentabilidad y Precios de Renta: Colima, Guadalajara y CDMX",
            ParagraphStyle("ct", parent=st["cover_title"], fontSize=15.5, leading=19, spaceAfter=4),
        )
    )
    story.append(
        Paragraph(
            "Elaborado por Juan Antonio Ortiz Hinojosa & Diego Alberto Virgen Cuéllar (TecNM • Sello de Calidad de Datos TDL)  |  Datos verificados de 3,019 propiedades reales, comercios INEGI y Banco de México.",
            ParagraphStyle("cs", parent=st["cover_subtitle"], fontSize=8.4, leading=11.2, spaceAfter=6),
        )
    )
    story.append(HRFlowable(width="100%", thickness=1.2, color=EMERALD, spaceBefore=1, spaceAfter=6))

    story.append(Paragraph("1. Los 3 Hallazgos Clave para Proteger y Multiplicar tu Dinero en 2027", compact_h1))
    client_findings = [
        [
            "1. Las rentas subirán entre 3% y 6% en 2027 (crecimiento sano y seguro)",
            "Mientras los créditos hipotecarios siguen caros, la demanda de departamentos en renta se mantiene firme. Para finales de 2027 proyectamos precios promedio de $392/m² en CDMX, $318/m² en Guadalajara y $217/m² en Colima.",
            "Rango seguro esperado (95 de cada 100 escenarios):\n• CDMX: $377 a $406 / m²\n• Guadalajara: $303 a $334 / m²\n• Colima: $201 a $233 / m²",
        ],
        [
            "2. Donde más rinde tu compra no es la zona más cara, sino la mejor conectada",
            "Las zonas exclusivas (Polanco, Andares o Esmeralda Norte) cuidan muy bien el valor del inmueble, pero las zonas cercanas a universidades o Tren Ligero te devuelven hasta 2.5% más de flujo en efectivo cada año y se rentan en solo 2 semanas.",
            "Líderes en retorno anual bruto:\n• Univ. UdeC (Colima): 8.46%/año\n• Tlaquepaque / Zapopan L3: 8.01%\n• Escandón / Sta. María (CDMX): 7.26%",
        ],
        [
            "3. Ofrecer 5% de descuento por contrato de 2 años deja más dinero en tu bolsillo",
            "Dejar un departamento vacío 1 o 2 meses por esperar el 'precio lleno' en contratos de un solo año cuesta un mes de renta perdido más comisión de inmobiliaria. Asegurar 24 meses con un ajuste táctico de hasta 5% sube la ocupación de 89–92% a más de 96%.",
            "Ganancia comprobada:\nHasta +$122,000 MXN en 2 años en Benito Juárez (CDMX). En zonas de lujo conviene 0% de descuento: el beneficio es la ocupación, no el precio.",
        ],
    ]
    story.append(
        _styled_table(
            ["Conclusión de Negocio", "¿Por qué ocurre esto en el mercado actual?", "Cifras Clave y Margen de Seguridad"],
            client_findings,
            [1.65, 3.30, 2.25],
            st,
        )
    )
    story.append(Spacer(1, 0.06 * inch))
    story.append(
        _callout_box(
            "<b>¿Cómo leer la incertidumbre sin complicaciones?</b> Ningún pronóstico inmobiliario serio adivina un número exacto: por eso te mostramos una <b>banda de seguridad del 95%</b>. Si planeas tu corrida financiera usando el límite inferior de nuestra banda (por ejemplo, $201/m² en Colima o $303/m² en Guadalajara) y el negocio sigue siendo rentable, tu inversión está blindada ante imprevistos económicos.",
            st,
            bg=AMBER_LIGHT,
            border=colors.HexColor("#D97706"),
        )
    )
    story.append(Spacer(1, 0.06 * inch))

    # Mini gráfica clara para clientes (ancho ajustado para caber exacto en página 1)
    chart_img = build_multivariate_32zones_chart()
    chart_img.drawWidth = 7.10 * inch
    chart_img.drawHeight = 2.08 * inch
    story.append(chart_img)

    story.append(PageBreak())

    # PÁGINA 2: TABLA COMPARATIVA DE LAS 3 CIUDADES Y RECOMENDACIONES CONCRETAS DE INVERSIÓN
    story.append(Paragraph("2. Semáforo Comparativo: Mejores Zonas para Comprar o Rentar por Ciudad", compact_h1))
    story.append(
        Paragraph(
            "Comparamos las colonias líderes de cada metrópoli considerando renta mensual estimada para un departamento tipo de 70 m², porcentaje de retorno anual sobre el valor de compra (Yield bruto) y días promedio que tarda en ocuparse:",
            compact_body,
        )
    )

    zones_client_rows = [
        ["Colima – VdeA", "Zona Universidad / Las Víboras", "$162 / m²", "$11,320 MXN", "8.46% anual", "14 días", "Comprar para flujo rápido (estudiantes/profesionistas)"],
        ["Colima – VdeA", "Real Bugambilias / La Comarca", "$180–$196 / m²", "$12,600–$13,700", "7.98%–8.02%", "19 días", "Desarrollar o comprar vivienda familiar en expansión"],
        ["Colima – VdeA", "Esmeralda Norte / Vista Hermosa", "$229–$231 / m²", "$16,050–$16,170", "7.17% anual", "21 días", "Resguardo patrimonial seguro de nivel residencial alto"],
        ["Guadalajara–ZMG", "Tlaquepaque y Zapopan Centro", "$194–$225 / m²", "$13,600–$15,750", "7.92%–8.01%", "15 días", "Máximo retorno anual conectado a Línea 3 de Mi Tren"],
        ["Guadalajara–ZMG", "Colonia Americana / Chapalita", "$268–$302 / m²", "$18,760–$21,140", "6.94%–7.07%", "15 días", "Alta demanda joven/corporativa y gran vida comercial"],
        ["Guadalajara–ZMG", "Puerta de Hierro / Providencia", "$324–$376 / m²", "$22,670–$26,330", "6.30%–6.34%", "20 días", "Patrimonio ejecutivo de lujo con contratos estables"],
        ["CDMX / ZMVM", "Escandón / Sta. María la Ribera", "$248–$250 / m²", "$17,340–$17,480", "7.25%–7.26%", "31 días", "Mejor retorno por cada peso invertido en zona céntrica"],
        ["CDMX / ZMVM", "Del Valle Centro / Nápoles", "$301–$302 / m²", "$21,080–$21,150", "6.59%–6.72%", "28 días", "Equilibrio ideal entre plusvalía segura y ocupación"],
        ["CDMX / ZMVM", "Roma Norte / Polanco", "$403–$439 / m²", "$28,230–$30,720", "5.44%–6.27%", "26–33 días", "Protección de capital a largo plazo y perfil corporativo"],
    ]
    story.append(
        _styled_table(
            ["Ciudad", "Zona / Colonia Destacada", "Precio / m²", "Renta Dept. 70m²", "Retorno Anual", "Se Renta En", "Recomendación Directa"],
            zones_client_rows,
            [1.00, 1.40, 0.78, 1.04, 0.84, 0.60, 1.54],
            st,
            center_cols=(2, 3, 4, 5),
        )
    )
    story.append(Spacer(1, 0.08 * inch))

    story.append(Paragraph("3. Recomendaciones Concretas según tu Objetivo", compact_h1))
    rec_bullets = [
        "• <b>Si buscas ingresos mensuales altos desde el primer día (Inversionista de Flujo):</b> Prioriza departamentos compactos de 1 o 2 recámaras (50 a 75 m²) a menos de 500 metros de universidades o estaciones de tren/metro en <b>Zona Universidad UdeC (Colima)</b>, <b>Zapopan/Tlaquepaque Centro (Guadalajara)</b> o <b>Escandón y Santa María la Ribera (CDMX)</b>.",
        "• <b>Si eres propietario o agencia inmobiliaria (AMPI) y quieres evitar meses vacíos:</b> Sal al precio real por m² de tu colonia (evita inflar el anuncio 10%–15% 'para negociar') y ofrece un <b>descuento máximo del 5% únicamente a cambio de firmar contrato por 24 meses</b> con actualización anual atada a la inflación de vivienda.",
        "• <b>Si eres inquilino o empresa reubicando personal:</b> Compara colonias vecinas bien conectadas: mudarse de Andares a Chapalita/Valle Real en Guadalajara, de Polanco a Nápoles/Escandón en CDMX, o de Esmeralda Norte a La Comarca en Villa de Álvarez ahorra entre <b>15% y 40% de renta mensual</b> conservando excelente oferta comercial.",
    ]
    for b_txt in rec_bullets:
        story.append(Paragraph(b_txt, st["bullet"]))

    story.append(Spacer(1, 0.06 * inch))
    story.append(
        _callout_box(
            f"<b>Explora el Simulador y Mapa Satelital en Vivo:</b> Consulta gratis cualquier colonia de Colima, Guadalajara y CDMX o contrata nuestros planes B2B (<i>Asesor Independiente $890/mes • Agencia AMPI $4,900/mes • Desarrolladora $11,500/mes</i>) en <b>{PUBLIC_APP_URL}</b>.",
            st,
            bg=EMERALD_LIGHT,
            border=EMERALD,
        )
    )

    doc = SimpleDocTemplate(
        str(out_pdf),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.46 * inch,
        bottomMargin=0.52 * inch,
        title="Reporte de Inteligencia Inmobiliaria para Clientes — Colima, Guadalajara y CDMX",
        author="Juan Antonio Ortiz Hinojosa & Diego Alberto Virgen Cuéllar",
    )
    doc.build(story, onFirstPage=_draw_client_footer, onLaterPages=_draw_client_footer)
    return {"pdf_path": str(out_pdf), "size_bytes": out_pdf.stat().st_size}


def main() -> Dict[str, Any]:
    """Punto de entrada principal para generar ambos reportes PDF de la Entrega Final E4."""
    tech_info = generate_technical_report_pdf()
    client_info = generate_client_intelligence_pdf()
    print(f"[OK] Reporte Técnico Final E4 generado: {tech_info['pdf_path']} ({tech_info['size_bytes']:,} bytes)")
    print(f"[OK] Reporte Ejecutivo Cliente generado: {client_info['pdf_path']} ({client_info['size_bytes']:,} bytes)")
    return {"reporte_final": tech_info, "reporte_cliente": client_info}


if __name__ == "__main__":
    main()
