"""B5 · Preparación y análisis (Examen SIS233).

Uso, desde la raíz del repositorio (https://github.com/Coldarkey05/metodologia-de-tesis):

    python B5_preparar_analizar.py --repo . --salida evidencias

Qué hace
1. Lee los 83 reportes PDF de data/raw/osinergmin_reportes/ (datos crudos, que no se modifican)
   con la misma lógica de lectura del notebook 01, y arma un dataset tidy: una fila por
   mes × departamento × combustible.
2. Marca anomalías SIN borrarlas (tres banderas fijadas antes de ver los resultados) y escribe
   datos/procesados/ y la bitácora de procesamiento.
3. Reconstruye la serie nacional (mediana departamental) y la compara con la del repositorio.
4. Analiza la comparación principal del OE3 con los pronósticos que produjo el artefacto
   (resultados/pronosticos/pronosticos_OE3.csv): híbrido frente a naive y frente a ARIMA, con
   estimación, IC 95 %, tamaño del efecto y comprobación de supuestos.
5. Análisis de sensibilidad con una depuración alternativa y otras dos decisiones.

Semilla fija: 42. Requiere pandas, numpy, scipy, statsmodels y pdfplumber.
"""
from __future__ import annotations

import argparse
import re
import unicodedata
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pdfplumber
from scipy import stats
from statsmodels.stats.diagnostic import acorr_ljungbox

SEMILLA = 42
B_BOOT = 5000
LITROS_POR_GALON = 3.785411784
COMBUSTIBLES = ["diesel_b5_s50", "gasohol_premium", "gasohol_regular", "glp"]
PRODUCTOS = COMBUSTIBLES + ["gnv"]
UMBRAL_DEPARTAMENTOS = 10
UMBRAL_SALTO_PCT = 30.0      # mismo criterio que el notebook 01
UMBRAL_Z_ROBUSTO = 3.5       # Iglewicz y Hoaglin: |z robusto| > 3,5
INICIO_PRUEBA = pd.Period("2025-12", "M")

BITACORA: list[dict] = []


def registrar(paso, entrada, salida, filas_in, filas_out, decision, justificacion):
    BITACORA.append({"paso": paso, "fecha_hora": datetime.now().isoformat(timespec="seconds"),
                     "entrada": entrada, "salida": salida, "filas_entrada": filas_in,
                     "filas_salida": filas_out, "decision": decision, "justificacion": justificacion})


# ---------------------------------------------------------------------------------------------
# 1. Lectura de los crudos (misma lógica que 01_extraccion_datos.ipynb)
# ---------------------------------------------------------------------------------------------
def sin_tildes(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t)) if unicodedata.category(c) != "Mn")


def norm_encabezado(t):
    t = sin_tildes(t or "").lower().replace("\n", " ")
    t = re.sub(r"\b\d/\s*", "", t)
    return re.sub(r"\s+", " ", t).strip()


MAPA_COLUMNAS = [
    (r"^departamento", "departamento"), (r"^glp", "glp"),
    (r"^g\s?95$", "gasolina_95"), (r"^g\s?90$", "gasolina_90"), (r"^g\s?84$", "gasolina_84"),
    (r"gasohol 84", "gasohol_84"), (r"gasohol 90", "gasohol_90"), (r"gasohol 95", "gasohol_95"),
    (r"gasohol 97", "gasohol_97"), (r"gasohol 98", "gasohol_98"),
    (r"diesel b5 s.?50", "diesel_b5_s50"), (r"diesel b5", "diesel_b5"),
    (r"gnv.?l", "gnv_l"), (r"gnv", "gnv"),
    (r"gasohol regular", "gasohol_regular"), (r"gasohol premium", "gasohol_premium"),
    (r"gasolina regular", "gasolina_regular"), (r"gasolina premium", "gasolina_premium"),
]
DEPARTAMENTOS = ["AMAZONAS", "ANCASH", "APURIMAC", "AREQUIPA", "AYACUCHO", "CAJAMARCA", "CALLAO", "CUSCO",
                 "HUANCAVELICA", "HUANUCO", "ICA", "JUNIN", "LA LIBERTAD", "LAMBAYEQUE", "LIMA", "LORETO",
                 "MADRE DE DIOS", "MOQUEGUA", "PASCO", "PIURA", "PUNO", "SAN MARTIN", "TACNA", "TUMBES", "UCAYALI"]
ESTRATEGIAS = [{"vertical_strategy": "lines", "horizontal_strategy": "lines"},
               {"vertical_strategy": "lines", "horizontal_strategy": "text"},
               {"vertical_strategy": "text", "horizontal_strategy": "text"}]


def estandarizar(col):
    c = norm_encabezado(col)
    for patron, nombre in MAPA_COLUMNAS:
        if re.search(patron, c):
            return nombre
    return "otra:" + c


def a_numero(v):
    if v is None:
        return np.nan
    v = str(v).strip().replace(",", ".")
    return float(v) if re.fullmatch(r"\d+(\.\d+)?", v) else np.nan


def nombre_departamento(x):
    return re.sub(r"\s*\d\s*/.*$", "", sin_tildes(x or "")).upper().strip()


def es_tabla_eess(tabla):
    cabecera = " ".join(str(c) for fila in tabla[:3] for c in fila if c)
    return "EESS/GRIFOS" in sin_tildes(cabecera).upper()


def leer_reporte(ruta):
    with pdfplumber.open(ruta) as pdf:
        textos = [pg.extract_text() or "" for pg in pdf.pages]
        texto_doc = "\n".join(textos)
        paginas = [i for i, tx in enumerate(textos) if "EESS/GRIFOS" in sin_tildes(tx).upper()]
        if not paginas:
            raise ValueError("ninguna página contiene el título EESS/GRIFOS")
        inicio = paginas[0]
        for ajustes in ESTRATEGIAS:
            encab_raw, filas = None, []
            for npag, pg in enumerate(pdf.pages[inicio:inicio + 2]):
                for tabla in pg.extract_tables(ajustes):
                    if encab_raw is None:
                        if npag > 0 or not (es_tabla_eess(tabla) or len(paginas) == 1):
                            continue
                        idx = next((i for i, f in enumerate(tabla)
                                    if f and f[0] and "DEPARTAMENTO" in sin_tildes(f[0]).upper()), None)
                        if idx is None:
                            continue
                        encab_raw, cuerpo = tabla[idx], tabla[idx + 1:]
                    elif len(tabla[0]) == len(encab_raw):
                        cuerpo = tabla
                    else:
                        continue
                    filas += [f for f in cuerpo if f and f[0] and nombre_departamento(f[0]) in DEPARTAMENTOS]
                if encab_raw is not None and len(filas) >= 24:
                    break
            if encab_raw is None:
                continue
            encab = [estandarizar(c) for c in encab_raw]
            if len(filas) >= 20 and len(set(encab)) == len(encab):
                df = pd.DataFrame(filas, columns=encab)
                df["departamento"] = df["departamento"].map(nombre_departamento)
                df = df.drop_duplicates(subset="departamento")
                for c in df.columns[1:]:
                    df[c] = df[c].map(a_numero)
                return df, texto_doc, encab_raw
    raise ValueError("no se encontró una tabla válida de EESS/grifos")


def glp_por_litro_segun_nota(encab_raw, texto):
    col = next((c for c in encab_raw if c and sin_tildes(c).upper().strip().startswith("GLP")), "")
    m = re.search(r"(\d)\s*/", col or "")
    tx = sin_tildes(texto).lower()
    if m and re.search(rf"(^|\s){m.group(1)}\s*/[^\n]{{0,80}}litro", tx):
        return True
    return bool(re.search(r"glp[^\n]{0,60}litro", tx))


def leer_crudos(dir_rep: Path) -> pd.DataFrame:
    pdfs = sorted(dir_rep.glob("reporte_precios_*.pdf"))
    filas, problemas, revision = [], [], []
    for f in pdfs:
        mes = pd.Period(f.stem.replace("reporte_precios_", ""), freq="M")
        try:
            df, texto, encab_raw = leer_reporte(f)
        except Exception as e:  # se registra, no se oculta
            problemas.append(f"{mes}: {e}")
            continue
        d = df.set_index("departamento")
        g = lambda c: d[c] if c in d else pd.Series(np.nan, index=d.index)
        out = pd.DataFrame(index=d.index)
        out["diesel_b5_s50"] = g("diesel_b5_s50")
        out["gasohol_regular"] = g("gasohol_regular").fillna(g("gasohol_90"))
        out["gasohol_premium"] = g("gasohol_premium").fillna(g("gasohol_95"))
        out["gnv"] = g("gnv")
        glp = g("glp")
        nota = glp_por_litro_segun_nota(encab_raw, texto)
        nivel = bool(glp.median(skipna=True) < 4) if glp.notna().any() else False
        if nota != nivel:
            revision.append(str(mes))
        out["glp"] = glp * LITROS_POR_GALON if nivel else glp
        out["glp_convertido_de_litro"] = nivel
        out["mes"] = str(mes)
        filas.append(out.reset_index())
    ancho = pd.concat(filas, ignore_index=True)
    largo = ancho.melt(id_vars=["mes", "departamento", "glp_convertido_de_litro"], value_vars=PRODUCTOS,
                       var_name="producto", value_name="precio")
    n_total = len(largo)
    largo = largo.dropna(subset=["precio"]).reset_index(drop=True)
    registrar("1_lectura_crudos", "data/raw/osinergmin_reportes/*.pdf (83)", "memoria", len(pdfs), len(largo),
              f"leídos {len(pdfs) - len(problemas)} de {len(pdfs)} PDF; se descartan {n_total - len(largo)} "
              "celdas vacías (el departamento no tuvo precio)",
              "Una celda vacía en el reporte no es un precio; no se imputa. Problemas: "
              + ("; ".join(problemas) if problemas else "ninguno")
              + ". Meses con nota/nivel de GLP discordante: " + (", ".join(revision) if revision else "ninguno"))
    return largo


# ---------------------------------------------------------------------------------------------
# 2. Formato tidy y banderas de anomalía (no se borra nada)
# ---------------------------------------------------------------------------------------------
def marcar_anomalias(largo: pd.DataFrame) -> pd.DataFrame:
    t = largo.copy()
    t["unidad"] = np.where(t["producto"] == "gnv", "S/ por m3", "S/ por galon")
    t["mes_p"] = pd.PeriodIndex(t["mes"], freq="M")
    previo = t[["mes_p", "departamento", "producto", "precio"]].copy()
    previo["mes_p"] = previo["mes_p"] + 1
    t = t.merge(previo.rename(columns={"precio": "precio_mes_anterior"}),
                on=["mes_p", "departamento", "producto"], how="left")
    t["var_pct_mensual"] = (t["precio"] / t["precio_mes_anterior"] - 1) * 100
    t["flag_salto_30"] = t["var_pct_mensual"].abs() > UMBRAL_SALTO_PCT
    grp = t.groupby(["mes", "producto"])["precio"]
    med = grp.transform("median")
    mad = grp.transform(lambda s: np.median(np.abs(s - np.median(s))))
    z = 0.6745 * (t["precio"] - med) / mad.replace(0, np.nan)
    t["z_robusto"] = z
    t["flag_atipico_mes"] = z.abs() > UMBRAL_Z_ROBUSTO
    t["n_departamentos"] = grp.transform("count")
    t["flag_cobertura_baja"] = t["n_departamentos"] < UMBRAL_DEPARTAMENTOS
    t["flag_alguna"] = t[["flag_salto_30", "flag_atipico_mes"]].any(axis=1)
    cols = ["mes", "departamento", "producto", "precio", "unidad", "glp_convertido_de_litro",
            "precio_mes_anterior", "var_pct_mensual", "z_robusto", "n_departamentos",
            "flag_salto_30", "flag_atipico_mes", "flag_cobertura_baja", "flag_alguna"]
    t = t[cols].sort_values(["producto", "mes", "departamento"]).reset_index(drop=True)
    registrar("2_tidy_y_banderas", "memoria", "datos/procesados/B5_datos_procesados.csv", len(largo), len(t),
              f"banderas: salto >{UMBRAL_SALTO_PCT:.0f} % = {int(t.flag_salto_30.sum())}; atípico robusto "
              f"|z|>{UMBRAL_Z_ROBUSTO} = {int(t.flag_atipico_mes.sum())}; cobertura <{UMBRAL_DEPARTAMENTOS} dptos = "
              f"{int(t.flag_cobertura_baja.sum())} filas (GNV). Ninguna fila se elimina",
              "Criterios fijados antes de ver resultados: el salto >30 % es el del notebook 01; el z robusto "
              "(mediana y MAD por mes y combustible) detecta departamentos alejados del resto en el mismo mes; "
              "la cobertura replica el umbral de suficiencia del capítulo III.")
    return t


def series_nacionales(t: pd.DataFrame, excluir_banderas: bool) -> pd.DataFrame:
    d = t[t["producto"].isin(COMBUSTIBLES)]
    if excluir_banderas:
        d = d[~d["flag_alguna"]]
    s = d.groupby(["mes", "producto"])["precio"].median().unstack("producto")[COMBUSTIBLES]
    s.index = pd.PeriodIndex(s.index, freq="M")
    return s.sort_index()


# ---------------------------------------------------------------------------------------------
# 3. Análisis: híbrido frente a naive y ARIMA en el bloque de prueba
# ---------------------------------------------------------------------------------------------
def dm_hln(d: np.ndarray, h: int):
    n = len(d)
    dbar = d.mean()
    dc = d - dbar
    gam = [np.sum(dc[k:] * dc[: n - k]) / n for k in range(h)]
    var = (gam[0] + 2 * sum(gam[1:])) / n
    if var <= 0:
        var = gam[0] / n
    factor = np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    se = np.sqrt(var) / factor
    est = dbar / se
    p_menor = stats.t.cdf(est, df=n - 1)          # H1: el híbrido tiene menor pérdida
    tcrit = stats.t.ppf(0.975, df=n - 1)
    return dbar, dbar - tcrit * se, dbar + tcrit * se, est, p_menor


def bloques_indices(n: int, largo: int, rng: np.random.Generator) -> np.ndarray:
    inicios = rng.integers(0, n - largo + 1, size=int(np.ceil(n / largo)))
    return np.concatenate([np.arange(s, s + largo) for s in inicios])[:n]


def ic_razon_mae(abs_a: np.ndarray, abs_b: np.ndarray, largo: int, rng) -> tuple[float, float]:
    """IC 95 % por bootstrap de bloques móviles de la razón MAE_a / MAE_b.
    abs_a, abs_b: matrices (meses × series); se remuestrean meses completos."""
    n = abs_a.shape[0]
    razones = np.empty(B_BOOT)
    for b in range(B_BOOT):
        idx = bloques_indices(n, largo, rng)
        razones[b] = abs_a[idx].mean() / abs_b[idx].mean()
    return tuple(np.percentile(razones, [2.5, 97.5]))


def analizar(pron: pd.DataFrame, escalas: dict, rng, perdida: str = "abs") -> pd.DataFrame:
    prueba = pron[pron["bloque"] == "prueba"]
    ancho = prueba.pivot_table(index=["combustible", "h", "mes_objetivo"], columns="modelo", values="error")
    f = (lambda e: np.abs(e)) if perdida == "abs" else (lambda e: e ** 2)
    filas = []
    for ref, nombre_ref in [("naive", "Naive"), ("sarima", "ARIMA")]:
        for h in (1, 2, 3):
            mats_a, mats_b = [], []
            for p in COMBUSTIBLES:
                g = ancho.loc[(p, h)].sort_index()
                la, lb = f(g["hibrido"].to_numpy()), f(g[ref].to_numpy())
                d = la - lb
                dbar, lo, hi, est, pval = dm_hln(d, h)
                lb_p = acorr_ljungbox(d, lags=[min(4, len(d) - 2)], return_df=True)["lb_pvalue"].iloc[0]
                sw_p = stats.shapiro(d).pvalue
                r_lo, r_hi = ic_razon_mae(la[:, None], lb[:, None], max(h, 2), rng)
                filas.append({"comparacion": f"Híbrido vs {nombre_ref}", "combustible": p, "h": h, "n": len(d),
                              "perdida": perdida,
                              "dif_media_perdida": dbar, "IC95_dif_inf": lo, "IC95_dif_sup": hi,
                              "unidad_dif": "S/ por galón" if perdida == "abs" else "(S/ por galón)^2",
                              "razon_perdida": la.mean() / lb.mean(), "IC95_razon_inf": r_lo, "IC95_razon_sup": r_hi,
                              "cambio_pct": (la.mean() / lb.mean() - 1) * 100,
                              "d_z_cohen": dbar / d.std(ddof=1) if d.std(ddof=1) > 0 else np.nan,
                              "DM_HLN": est, "p_unilateral_hibrido_mejor": pval,
                              "supuesto_LjungBox_p": lb_p, "supuesto_Shapiro_p": sw_p})
                mats_a.append(la / (escalas[p] if perdida == "abs" else escalas[p] ** 2))
                mats_b.append(lb / (escalas[p] if perdida == "abs" else escalas[p] ** 2))
            A, B = np.column_stack(mats_a), np.column_stack(mats_b)
            r_lo, r_hi = ic_razon_mae(A, B, max(h, 2), rng)
            d = (A - B).ravel()
            filas.append({"comparacion": f"Híbrido vs {nombre_ref}", "combustible": "cuatro (escalado por MASE)",
                          "h": h, "n": d.size, "perdida": perdida,
                          "dif_media_perdida": d.mean(), "IC95_dif_inf": np.nan, "IC95_dif_sup": np.nan,
                          "unidad_dif": "unidades MASE", "razon_perdida": A.mean() / B.mean(),
                          "IC95_razon_inf": r_lo, "IC95_razon_sup": r_hi,
                          "cambio_pct": (A.mean() / B.mean() - 1) * 100,
                          "d_z_cohen": d.mean() / d.std(ddof=1), "DM_HLN": np.nan,
                          "p_unilateral_hibrido_mejor": np.nan, "supuesto_LjungBox_p": np.nan,
                          "supuesto_Shapiro_p": np.nan})
    return pd.DataFrame(filas)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--salida", default="evidencias")
    a = ap.parse_args()
    repo, sal = Path(a.repo), Path(a.salida)
    sal.mkdir(parents=True, exist_ok=True)
    proc = repo / "datos" / "procesados"
    proc.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEMILLA)

    largo = leer_crudos(repo / "data" / "raw" / "osinergmin_reportes")
    tidy = marcar_anomalias(largo)
    tidy.to_csv(proc / "B5_datos_procesados.csv", index=False)
    tidy.to_csv(sal / "B5_datos_procesados.csv", index=False)

    principal = series_nacionales(tidy, excluir_banderas=False)
    alternativa = series_nacionales(tidy, excluir_banderas=True)
    principal.rename(index=str).to_csv(proc / "series_nacionales_mediana.csv", index_label="mes")
    alternativa.rename(index=str).to_csv(proc / "series_nacionales_mediana_sin_banderas.csv", index_label="mes")
    repo_serie = pd.read_csv(repo / "data" / "processed" / "series_mediana.csv", index_col="mes")
    repo_serie.index = pd.PeriodIndex(repo_serie.index, freq="M")
    dif = (principal - repo_serie[COMBUSTIBLES]).abs().to_numpy()
    registrar("3_serie_nacional", "datos/procesados/B5_datos_procesados.csv",
              "datos/procesados/series_nacionales_mediana.csv", len(tidy), len(principal),
              f"mediana departamental por mes; diferencia máxima con data/processed/series_mediana.csv = "
              f"{np.nanmax(dif):.6f} S/ por galón",
              "Comprueba que la preparación desde el crudo reproduce la serie usada por los modelos.")
    d_alt = (alternativa - principal).abs()
    registrar("3b_serie_alternativa", "datos/procesados/B5_datos_procesados.csv",
              "datos/procesados/series_nacionales_mediana_sin_banderas.csv", int((~tidy.flag_alguna).sum()),
              len(alternativa),
              f"misma mediana excluyendo filas con bandera; meses que cambian = {int((d_alt > 1e-9).any(axis=1).sum())}"
              f" de {len(d_alt)}; cambio máximo = {np.nanmax(d_alt.to_numpy()):.3f} S/ por galón",
              "Depuración alternativa para el análisis de sensibilidad (decisión fijada antes del análisis).")

    pron = pd.read_csv(repo / "resultados" / "pronosticos" / "pronosticos_OE3.csv")
    escalas = {p: float(np.mean(np.abs(np.diff(principal.loc[: INICIO_PRUEBA - 1, p].to_numpy()))))
               for p in COMBUSTIBLES}
    res = analizar(pron, escalas, rng, "abs")
    res.to_csv(sal / "B5_resultados.csv", index=False)
    registrar("4_analisis", "resultados/pronosticos/pronosticos_OE3.csv (bloque de prueba)", "B5_resultados.csv",
              int((pron.bloque == "prueba").sum()), len(res),
              "Diebold-Mariano con corrección HLN (unilateral), IC 95 % de la diferencia media de pérdida, IC 95 % "
              f"de la razón de MAE por bootstrap de bloques móviles ({B_BOOT} réplicas, semilla {SEMILLA}), d_z",
              "La pregunta del OE3 compara la precisión de pronósticos emparejados; el bootstrap no supone normalidad.")

    # ---- Sensibilidad ---------------------------------------------------------------------
    sens = []
    def resumen(tab, escenario, decision):
        g = tab[tab["combustible"].str.startswith("cuatro")]
        for _, r in g.iterrows():
            sens.append({"escenario": escenario, "decision": decision, "comparacion": r["comparacion"], "h": r["h"],
                         "razon_perdida_hibrido_ref": r["razon_perdida"], "IC95_inf": r["IC95_razon_inf"],
                         "IC95_sup": r["IC95_razon_sup"],
                         "hibrido_mejor": bool(r["IC95_razon_sup"] < 1)})
    resumen(res, "S0 principal", "mediana de todos los departamentos; pérdida absoluta")
    # S1: depuración alternativa del valor observado (pronósticos fijos)
    alt = pron.copy()
    mapa = {(p, str(m)): v for p in COMBUSTIBLES for m, v in alternativa[p].items()}
    real_alt = [mapa[(c, m)] for c, m in zip(alt["combustible"], alt["mes_objetivo"])]
    alt["error"] = np.asarray(real_alt) - alt["pronostico"]
    resumen(analizar(alt, escalas, np.random.default_rng(SEMILLA), "abs"), "S1 depuración alternativa",
            "valor observado = mediana excluyendo departamentos con bandera de anomalía")
    # S2: pérdida cuadrática
    resumen(analizar(pron, escalas, np.random.default_rng(SEMILLA), "sq"), "S2 pérdida cuadrática",
            "error cuadrático en lugar de absoluto")
    # S3: re-estimación completa con la serie de medias (la hizo el notebook 03)
    media = pd.read_csv(repo / "resultados" / "tablas" / "tabla_sensibilidad_serie_media.csv")
    for ref, nombre in [("naive", "Naive"), ("sarima", "ARIMA")]:
        for h in (1, 2, 3):
            m = media[media.h == h].groupby("modelo")["MASE"].mean()
            sens.append({"escenario": "S3 serie con la media", "decision": "media departamental y modelos "
                         "re-estimados (notebook 03); sin IC porque solo se guardó el MASE",
                         "comparacion": f"Híbrido vs {nombre}", "h": h,
                         "razon_perdida_hibrido_ref": m["hibrido"] / m[ref], "IC95_inf": np.nan, "IC95_sup": np.nan,
                         "hibrido_mejor": bool(m["hibrido"] < m[ref])})
    sens = pd.DataFrame(sens)
    base = sens[sens.escenario == "S0 principal"].set_index(["comparacion", "h"])["hibrido_mejor"]
    sens["conclusion_cambia"] = [bool(r.hibrido_mejor != base[(r.comparacion, r.h)]) for r in sens.itertuples()]
    sens.to_csv(sal / "B5_sensibilidad.csv", index=False)
    registrar("5_sensibilidad", "B5_resultados.csv y variantes", "B5_sensibilidad.csv", len(res), len(sens),
              "tres decisiones alternativas: depuración del observado, pérdida cuadrática y serie de medias",
              "Comprueba si la conclusión (el híbrido no supera a naive ni a ARIMA) depende de esas decisiones.")
    pd.DataFrame(BITACORA).to_csv(sal / "B5_bitacora.csv", index=False)
    pd.DataFrame(BITACORA).to_csv(proc / "B5_bitacora.csv", index=False)
    print("Listo:", sal.resolve())


if __name__ == "__main__":
    main()
