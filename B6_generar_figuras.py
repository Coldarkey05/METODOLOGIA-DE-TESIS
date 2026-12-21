"""B6 · Figuras de resultados (Examen SIS233).

Uso, desde la raíz del repositorio y después de B5_preparar_analizar.py:

    python B6_generar_figuras.py --repo . --salida evidencias

Figura 1: error de cada modelo relativo al naive (razón de MAE escalado, cuatro combustibles),
          con IC 95 % por bootstrap de bloques móviles, por horizonte.
Figura 2: distribución de las variaciones mensuales de los precios departamentales, por
          combustible, antes y durante el bloque de prueba.
Semilla fija: 42.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
import pandas as pd

SEMILLA, B_BOOT = 42, 5000
COMB = ["diesel_b5_s50", "gasohol_premium", "gasohol_regular", "glp"]
NOMBRE = {"diesel_b5_s50": "Diésel B5 S-50", "gasohol_premium": "Gasohol premium",
          "gasohol_regular": "Gasohol regular", "glp": "GLP vehicular"}
MODELOS = [("sarima", "ARIMA"), ("sarimax", "SARIMAX"), ("lgbm", "LightGBM"), ("xgb", "XGBoost"),
           ("hibrido", "Híbrido SARIMA-XGBoost"), ("snaive", "Seasonal naive")]
INICIO_PRUEBA = pd.Period("2025-12", "M")


def bloques(n, largo, rng):
    ini = rng.integers(0, n - largo + 1, size=int(np.ceil(n / largo)))
    return np.concatenate([np.arange(s, s + largo) for s in ini])[:n]


def figura1(repo: Path, sal: Path):
    pron = pd.read_csv(repo / "resultados/pronosticos/pronosticos_OE3.csv")
    serie = pd.read_csv(repo / "datos/procesados/series_nacionales_mediana.csv", index_col="mes")
    serie.index = pd.PeriodIndex(serie.index, freq="M")
    esc = {p: np.mean(np.abs(np.diff(serie.loc[: INICIO_PRUEBA - 1, p].to_numpy()))) for p in COMB}
    prueba = pron[pron.bloque == "prueba"]
    ancho = prueba.pivot_table(index=["combustible", "h", "mes_objetivo"], columns="modelo", values="error")
    rng = np.random.default_rng(SEMILLA)
    filas = []
    for h in (1, 2, 3):
        base = np.column_stack([np.abs(ancho.loc[(p, h)].sort_index()["naive"].to_numpy()) / esc[p] for p in COMB])
        for m, nombre in MODELOS:
            A = np.column_stack([np.abs(ancho.loc[(p, h)].sort_index()[m].to_numpy()) / esc[p] for p in COMB])
            r = np.array([A[i].mean() / base[i].mean()
                          for i in (bloques(A.shape[0], max(h, 2), rng) for _ in range(B_BOOT))])
            filas.append({"h": h, "modelo": nombre, "razon": A.mean() / base.mean(),
                          "inf": np.percentile(r, 2.5), "sup": np.percentile(r, 97.5)})
    t = pd.DataFrame(filas)
    t.to_csv(sal / "B6_fig1_datos.csv", index=False)

    fig, axes = plt.subplots(1, 3, figsize=(12, 4.6), sharey=True)
    colores = {"Híbrido SARIMA-XGBoost": "#D9822B", "ARIMA": "#2B6F7E", "SARIMAX": "#2B6F7E"}
    for ax, h in zip(axes, (1, 2, 3)):
        g = t[t.h == h].reset_index(drop=True)
        y = np.arange(len(g))[::-1]
        for yi, r in zip(y, g.itertuples()):
            c = colores.get(r.modelo, "#14213D")
            ax.errorbar(r.razon, yi, xerr=[[r.razon - r.inf], [r.sup - r.razon]], fmt="o", color=c,
                        capsize=4, lw=1.6, ms=6)
        ax.axvline(1, color="#555", ls="--", lw=1)
        ax.set_yticks(y, g.modelo)
        ax.set_title(f"Horizonte de {h} mes" + ("es" if h > 1 else ""), fontsize=11)
        ax.set_xlabel("Error relativo al naive (razón de MAE escalado)")
        ax.set_xscale("log")
        ax.set_xticks([0.7, 1, 1.5, 2, 3, 5, 8], ["0,7", "1", "1,5", "2", "3", "5", "8"])
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.grid(axis="x", alpha=0.3)
    axes[0].errorbar([], [], xerr=[], fmt="o", color="#14213D", capsize=4, label="Razón y IC 95 % (bootstrap)")
    axes[0].plot([], [], ls="--", color="#555", label="Igual error que el naive (1)")
    fig.legend(loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.06))
    fig.suptitle("Ningún modelo superó con claridad al naive en el bloque de prueba; el híbrido quedó por encima de 1 a 1 y 3 meses",
                 fontsize=11.5, x=0.01, ha="left")
    fig.text(0.01, 0.01, "Fuente: resultados/pronosticos/pronosticos_OE3.csv (dic. 2025 – nov. 2026, 4 combustibles × 12 meses) "
             "y datos/procesados/series_nacionales_mediana.csv;\nscript B6_generar_figuras.py. "
             "Valores < 1 = menor error que el naive. IC 95 %: bootstrap de bloques móviles de meses (5000 réplicas).", fontsize=8, color="#444")
    fig.tight_layout(rect=(0, 0.14, 1, 0.94))
    fig.savefig(sal / "B6_fig1.png", dpi=200)
    plt.close(fig)
    return t


def figura2(repo: Path, sal: Path):
    d = pd.read_csv(repo / "datos/procesados/B5_datos_procesados.csv")
    d = d[d.producto.isin(COMB) & d.var_pct_mensual.notna()].copy()
    d["periodo"] = np.where(pd.PeriodIndex(d.mes, freq="M") >= INICIO_PRUEBA,
                            "Prueba (dic. 2025 – nov. 2026)", "Antes de la prueba (feb. 2020 – nov. 2025)")
    resumen = (d.groupby(["producto", "periodo"])["var_pct_mensual"]
               .agg(n="size", mediana="median", p25=lambda s: s.quantile(.25), p75=lambda s: s.quantile(.75),
                    desv_abs_media=lambda s: s.abs().mean()).reset_index())
    resumen.to_csv(sal / "B6_fig2_datos.csv", index=False)

    fig, ax = plt.subplots(figsize=(11, 5))
    pos, datos, cols = [], [], []
    for i, p in enumerate(COMB):
        for j, (per, col) in enumerate([("Antes de la prueba (feb. 2020 – nov. 2025)", "#9AA3B5"),
                                        ("Prueba (dic. 2025 – nov. 2026)", "#D9822B")]):
            pos.append(i * 3 + j)
            datos.append(d[(d.producto == p) & (d.periodo == per)].var_pct_mensual.to_numpy())
            cols.append(col)
    bp = ax.boxplot(datos, positions=pos, widths=0.75, patch_artist=True, showfliers=True,
                    flierprops=dict(marker=".", ms=3, alpha=0.4), medianprops=dict(color="#14213D", lw=1.5))
    for b, c in zip(bp["boxes"], cols):
        b.set_facecolor(c)
        b.set_alpha(0.85)
    ax.set_xticks([i * 3 + 0.5 for i in range(len(COMB))], [NOMBRE[p] for p in COMB])
    ax.axhline(0, color="#555", lw=0.8)
    ax.set_ylabel("Variación mensual del precio departamental (%)")
    ax.set_ylim(-35, 50)
    ax.grid(axis="y", alpha=0.3)
    ax.legend([bp["boxes"][0], bp["boxes"][1]], ["Antes de la prueba (feb. 2020 – nov. 2025)",
                                                 "Prueba (dic. 2025 – nov. 2026)"], loc="upper left", frameon=False)
    fig.suptitle("Durante el bloque de prueba las variaciones mensuales de precio fueron más amplias en los cuatro combustibles",
                 fontsize=11.5, x=0.01, ha="left")
    fig.text(0.01, 0.01, "Fuente: datos/procesados/B5_datos_procesados.csv (precios por departamento leídos de 83 reportes "
             "de Osinergmin); script B6_generar_figuras.py.\nEje recortado a −35 % / +50 % para la lectura; "
             "los valores fuera de ese rango se conservan en el cálculo y en B6_fig2_datos.csv.", fontsize=8, color="#444")
    fig.tight_layout(rect=(0, 0.08, 1, 0.94))
    fig.savefig(sal / "B6_fig2.png", dpi=200)
    plt.close(fig)
    return resumen


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--salida", default="evidencias")
    a = ap.parse_args()
    sal = Path(a.salida)
    sal.mkdir(parents=True, exist_ok=True)
    print(figura1(Path(a.repo), sal).round(3).to_string())
    print(figura2(Path(a.repo), sal).round(2).to_string())
