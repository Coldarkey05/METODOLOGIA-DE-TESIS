"""
Funciones compartidas por los notebooks 02 (EDA y preprocesamiento) y 03 (modelado y evaluación).

Tesis: Predicción de precios mensuales de venta al público de combustibles en el mercado peruano
mediante un modelo híbrido de series temporales y aprendizaje automático.

Cada función cita la sección del Capítulo III que implementa.
"""
from __future__ import annotations

import itertools
import json
import math
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

SEMILLA = 42
H_MAX = 3
HORIZONTES = (1, 2, 3)

NOMBRES = {
    "diesel_b5_s50": "Diésel B5 S-50 UV",
    "gasohol_regular": "Gasohol Regular",
    "gasohol_premium": "Gasohol Premium",
    "glp": "GLP vehicular",
    "gnv": "GNV",
}
UNIDADES = {"gnv": "S/ por m³"}

# Nombres usados en la tabla de intervenciones (incluye los del conjunto de datos abiertos).
ALIAS_PRODUCTOS = {
    "G_REGULAR": "gasohol_regular", "GASOHOL_REGULAR": "gasohol_regular",
    "G_PREMIUM": "gasohol_premium", "GASOHOL_PREMIUM": "gasohol_premium",
    "DIESEL": "diesel_b5_s50", "DIESEL_B5_S50": "diesel_b5_s50",
    "GLP": "glp", "GLP_G": "glp", "GNV": "gnv",
}


# =============================================================================================
# Rutas
# =============================================================================================
def rutas(base: Path | None = None) -> dict:
    """Carpetas del proyecto. La raíz es la carpeta superior a 'notebooks'."""
    if base is None:
        base = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
    r = {
        "base": base,
        "interim": base / "data" / "interim",
        "manual": base / "data" / "manual",
        "processed": base / "data" / "processed",
        "figuras": base / "resultados" / "figuras",
        "tablas": base / "resultados" / "tablas",
        "pronosticos": base / "resultados" / "pronosticos",
    }
    for k in ["processed", "figuras", "tablas", "pronosticos"]:
        r[k].mkdir(parents=True, exist_ok=True)
    return r


def leer_mensual(ruta, columna_indice="mes") -> pd.DataFrame:
    df = pd.read_csv(ruta)
    df[columna_indice] = pd.PeriodIndex(df[columna_indice], freq="M")
    return df.set_index(columna_indice).sort_index()


# =============================================================================================
# Partición temporal (Capítulo III, sección 3.6.4)
# =============================================================================================
def particion(meses: pd.PeriodIndex, n_test: int = 12, n_val: int = 12) -> dict:
    meses = pd.PeriodIndex(meses, freq="M").sort_values()
    test = meses[-n_test:]
    val = meses[-(n_test + n_val):-n_test]
    train = meses[: -(n_test + n_val)]
    return {
        "entrenamiento": (str(train[0]), str(train[-1]), len(train)),
        "validacion": (str(val[0]), str(val[-1]), len(val)),
        "prueba": (str(test[0]), str(test[-1]), len(test)),
    }


def posiciones_bloque(meses: pd.PeriodIndex, bloque: tuple) -> tuple[int, int]:
    """Posiciones (inicio, fin) inclusivas de un bloque ('AAAA-MM', 'AAAA-MM', n)."""
    idx = pd.PeriodIndex(meses, freq="M")
    return idx.get_loc(pd.Period(bloque[0], "M")), idx.get_loc(pd.Period(bloque[1], "M"))


def origenes_de_bloque(inicio: int, fin: int) -> list[int]:
    """Orígenes t cuyos pronósticos t+1..t+3 caen (al menos uno) dentro del bloque [inicio, fin]."""
    return list(range(inicio - 1, fin))


# =============================================================================================
# Variables (Capítulo III, sección 3.5, Tabla 5)
# =============================================================================================
def construir_exogenas(exo: pd.DataFrame) -> pd.DataFrame:
    """Brent en soles por galón = Brent (US$/bbl) × tipo de cambio / 42."""
    e = exo.copy()
    e["brent_pen_gal"] = e["brent_usd_bbl"] * e["tc_interbancario"] / 42.0
    return e


def dummies_intervencion(tabla: pd.DataFrame, meses: pd.PeriodIndex, producto: str) -> pd.DataFrame:
    """Indicadoras 0/1 a partir de la tabla data/manual/intervenciones.csv.
    tipo 'pulso': 1 entre inicio y fin; 'escalon': 1 desde inicio (fin vacío = sigue vigente).
    Se omiten las filas incompletas (COMPLETAR / AAAA)."""
    out = pd.DataFrame(index=pd.PeriodIndex(meses, freq="M"))
    for _, r in tabla.iterrows():
        texto = " ".join(str(v) for v in r.values)
        if "COMPLETAR" in texto or "AAAA" in str(r["inicio"]):
            continue
        prods = [p.strip().upper() for p in str(r["productos"]).split(";")]
        prods = {"TODOS"} if "TODOS" in prods else {ALIAS_PRODUCTOS.get(p, p.lower()) for p in prods}
        if "TODOS" not in prods and producto not in prods:
            continue
        ini = pd.Period(str(r["inicio"]), "M")
        fin = pd.Period(str(r["fin"]), "M") if str(r["fin"]).strip() not in ("", "nan") else out.index.max()
        out["int_" + str(r["intervencion"])] = ((out.index >= ini) & (out.index <= fin)).astype(int)
    return out


def construir_caracteristicas(y: pd.Series, exo: pd.DataFrame, dummies: pd.DataFrame,
                              ppi: pd.Series | None = None) -> pd.DataFrame:
    """Vector z_t con información disponible hasta el mes t (sin fuga de información).
    Prefijos: g0 = historia del precio, g1 = temporales derivadas, g2 = Brent y tipo de cambio,
    g3 = otras exógenas (precio de referencia, GPR, intervenciones)."""
    X = pd.DataFrame(index=y.index)
    # G0
    X["g0__y_t"] = y
    X["g0__y_l1"] = y.shift(1)
    X["g0__y_l2"] = y.shift(2)
    # G1
    X["g1__d1"] = y - y.shift(1)
    X["g1__d3"] = y - y.shift(3)
    X["g1__d12"] = y - y.shift(12)
    X["g1__mm3"] = y.rolling(3).mean()
    X["g1__mm6"] = y.rolling(6).mean()
    X["g1__vol6"] = y.diff().rolling(6).std()
    mes = np.array([p.month for p in y.index])
    X["g1__mes_sin"] = np.sin(2 * np.pi * mes / 12)
    X["g1__mes_cos"] = np.cos(2 * np.pi * mes / 12)
    # G2
    for c, nombre in [("brent_usd_bbl", "brent"), ("tc_interbancario", "tc"), ("brent_pen_gal", "brentpen")]:
        s = exo[c].reindex(y.index)
        X[f"g2__{nombre}"] = s
        X[f"g2__{nombre}_l1"] = s.shift(1)
        X[f"g2__d{nombre}"] = s - s.shift(1)
    # G3
    if ppi is not None and ppi.notna().sum() > 0:
        s = ppi.reindex(y.index)
        X["g3__ppi"] = s
        X["g3__ppi_l1"] = s.shift(1)
    if "GPR" in exo:
        s = exo["GPR"].reindex(y.index)
        X["g3__gpr"] = s
        X["g3__gpr_l1"] = s.shift(1)
    for c in dummies.columns:
        X[f"g3__{c}"] = dummies[c].reindex(y.index).fillna(0).astype(int)
    return X


def columnas_config(X: pd.DataFrame, config: str) -> list[str]:
    """Columnas de cada configuración experimental (Tablas 8 y 9 del Capítulo III)."""
    g = lambda pref: [c for c in X.columns if c.startswith(pref)]
    brent = [c for c in X.columns if c.startswith("g2__") and "brent" in c]   # Brent y Brent en soles
    tc = [c for c in X.columns if c.startswith("g2__") and "tc" in c]
    configs = {
        # OE1 (modelo no lineal)
        "C0": g("g0__"),
        "C1": g("g0__") + brent,
        "C2": g("g0__") + tc,
        "C3": g("g0__") + g("g2__"),
        # OE2 (ablación acumulativa)
        "A0": g("g0__"),
        "A1": g("g0__") + g("g1__"),
        "A2": g("g0__") + g("g1__") + g("g2__"),
        "A3": g("g0__") + g("g1__") + g("g2__") + g("g3__"),
    }
    return configs[config]


# Regresores de SARIMAX por configuración (modelo lineal). Se evita incluir a la vez el Brent en US$
# y el Brent en soles, que son casi colineales.
SARIMAX_EXOG = {
    "C1": ["brent_usd_bbl"],
    "C2": ["tc_interbancario"],
    "C3": ["brent_usd_bbl", "tc_interbancario"],
}


# =============================================================================================
# Métricas (Capítulo II, sección 2.1.6)
# =============================================================================================
def escala_mase(y_hist: np.ndarray, m: int = 1) -> float:
    y_hist = np.asarray(y_hist, float)
    return float(np.nanmean(np.abs(y_hist[m:] - y_hist[:-m])))


def metricas(real, pred, escala) -> dict:
    real, pred = np.asarray(real, float), np.asarray(pred, float)
    e = real - pred
    return {
        "n": int(np.isfinite(e).sum()),
        "MAE": float(np.nanmean(np.abs(e))),
        "RMSE": float(np.sqrt(np.nanmean(e ** 2))),
        "MAPE": float(np.nanmean(np.abs(e / real)) * 100),
        "MASE": float(np.nanmean(np.abs(e)) / escala),
    }


# =============================================================================================
# Prueba de Diebold-Mariano con corrección de Harvey, Leybourne y Newbold (1997) (sección 3.8)
# =============================================================================================
def dm_hln(e_a, e_b, h: int, alternativa: str = "menor") -> dict:
    """H0: igual precisión. H1 ('menor'): el modelo A tiene menor pérdida absoluta que B."""
    e_a, e_b = np.asarray(e_a, float), np.asarray(e_b, float)
    ok = np.isfinite(e_a) & np.isfinite(e_b)
    d = np.abs(e_a[ok]) - np.abs(e_b[ok])
    n = len(d)
    if n < 3 or np.allclose(d, 0):
        return {"n": n, "DM": np.nan, "DM_HLN": np.nan, "p_valor": np.nan}
    dbar = d.mean()
    dc = d - dbar
    gam = [np.sum(dc[k:] * dc[: n - k]) / n for k in range(h)]
    var = (gam[0] + 2 * sum(gam[1:])) / n
    if var <= 0:                      # varianza de largo plazo no positiva: se usa solo gamma_0
        var = gam[0] / n
    dm = dbar / np.sqrt(var)
    factor = np.sqrt((n + 1 - 2 * h + h * (h - 1) / n) / n)
    est = dm * factor
    if alternativa == "menor":
        p = stats.t.cdf(est, df=n - 1)
    else:
        p = 2 * (1 - stats.t.cdf(abs(est), df=n - 1))
    return {"n": n, "DM": float(dm), "DM_HLN": float(est), "p_valor": float(p)}


def holm(pvalores) -> np.ndarray:
    """Valores p ajustados por el procedimiento de Holm (1979)."""
    p = np.asarray(pvalores, float)
    ajust = np.full_like(p, np.nan)
    ok = np.isfinite(p)
    pv = p[ok]
    orden = np.argsort(pv)
    m = len(pv)
    adj = np.empty(m)
    acumulado = 0.0
    for rango, i in enumerate(orden):
        acumulado = max(acumulado, (m - rango) * pv[i])
        adj[i] = min(1.0, acumulado)
    ajust[ok] = adj
    return ajust


# =============================================================================================
# Cambios estructurales: Bai y Perron (2003), modelo de cambio en la media (sección 3.8)
# =============================================================================================
def bai_perron(y, h_frac: float = 0.15, m_max: int = 5) -> dict:
    """Estimación global de m quiebres por programación dinámica (minimiza la SCR total) y
    selección de m por BIC (Yao, 1988), como breakpoints(y ~ 1, h = 0.15) de strucchange."""
    y = np.asarray(y, float)
    T = len(y)
    h = max(2, int(math.floor(h_frac * T)))
    m_max = min(m_max, T // h - 1)
    cs, cs2 = np.concatenate([[0], np.cumsum(y)]), np.concatenate([[0], np.cumsum(y ** 2)])

    def scr(i, j):  # segmento y[i..j] inclusive
        n = j - i + 1
        s = cs[j + 1] - cs[i]
        return cs2[j + 1] - cs2[i] - s * s / n

    INF = np.inf
    # costo[m][j] = SCR mínima de y[0..j] con m quiebres; ult[m][j] = fin del segmento previo
    costo = np.full((m_max + 1, T), INF)
    ult = np.full((m_max + 1, T), -1, dtype=int)
    for j in range(h - 1, T):
        costo[0, j] = scr(0, j)
    for m in range(1, m_max + 1):
        for j in range((m + 1) * h - 1, T):
            mejor, arg = INF, -1
            for i in range(m * h - 1, j - h + 1):
                c = costo[m - 1, i] + scr(i + 1, j)
                if c < mejor:
                    mejor, arg = c, i
            costo[m, j], ult[m, j] = mejor, arg
    filas = []
    quiebres_por_m = {}
    for m in range(0, m_max + 1):
        ssr = costo[m, T - 1]
        q = []
        j = T - 1
        for k in range(m, 0, -1):
            i = ult[k, j]
            q.append(i)
            j = i
        quiebres_por_m[m] = sorted(q)
        p = (m + 1) + m
        bic = np.log(ssr / T) + p * np.log(T) / T
        filas.append({"m": m, "SCR": ssr, "BIC": bic})
    tabla = pd.DataFrame(filas)
    m_opt = int(tabla.loc[tabla["BIC"].idxmin(), "m"])
    return {"m": m_opt, "quiebres": quiebres_por_m[m_opt], "tabla": tabla, "h": h}


# =============================================================================================
# Modelos (Capítulo III, sección 3.7.1)
# =============================================================================================
def pron_naive(y: np.ndarray, t: int, h: int) -> float:
    return float(y[t])


def pron_snaive(y: np.ndarray, t: int, h: int) -> float:
    return float(y[t + h - 12]) if t + h - 12 >= 0 else np.nan


def _sarimax(y_hist, orden, orden_est, exog_hist=None):
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    tendencia = "c" if orden[1] == 0 and orden_est[1] == 0 else "n"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for exigir in (True, False):
            try:
                mod = SARIMAX(y_hist, exog=exog_hist, order=orden, seasonal_order=orden_est, trend=tendencia,
                              enforce_stationarity=exigir, enforce_invertibility=exigir)
                return mod.fit(disp=False, maxiter=300)
            except Exception:
                continue
    return None


def pron_sarima(y_hist, orden, orden_est, pasos=H_MAX, exog_hist=None) -> np.ndarray:
    """Pronóstico a 1..pasos meses. Con variables exógenas, sus valores futuros se sustituyen por el
    último valor observado (paseo aleatorio), de modo que no se usa información posterior al origen."""
    res = _sarimax(y_hist, orden, orden_est, exog_hist)
    if res is None:
        return np.full(pasos, np.nan)
    exog_fut = None
    if exog_hist is not None:
        ult = np.asarray(exog_hist)[-1:]
        exog_fut = np.repeat(ult, pasos, axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return np.asarray(res.forecast(steps=pasos, exog=exog_fut), float)


def seleccionar_orden_sarima(y_train, d: int, D: int, s: int = 12, p_max=2, q_max=2, P_max=1, Q_max=1):
    """Búsqueda por mínimo AIC con residuos sin autocorrelación (Ljung-Box, 12 rezagos, p > 0,05).
    Si ningún modelo supera Ljung-Box, se elige el de menor AIC y se informa."""
    from statsmodels.stats.diagnostic import acorr_ljungbox
    filas = []
    estacional = D > 0 or s > 0
    rango_P = range(P_max + 1) if estacional else [0]
    rango_Q = range(Q_max + 1) if estacional else [0]
    for p, q, P, Q in itertools.product(range(p_max + 1), range(q_max + 1), rango_P, rango_Q):
        orden, orden_est = (p, d, q), ((P, D, Q, s) if estacional else (0, 0, 0, 0))
        res = _sarimax(np.asarray(y_train, float), orden, orden_est)
        if res is None or not np.isfinite(res.aic):
            continue
        resid = res.resid[max(d + D * s, 1):]
        try:
            lb = acorr_ljungbox(resid, lags=[min(12, len(resid) // 3)], return_df=True)["lb_pvalue"].iloc[0]
        except Exception:
            lb = np.nan
        filas.append({"orden": orden, "orden_est": orden_est, "AIC": res.aic, "LjungBox_p": lb})
    tabla = pd.DataFrame(filas).sort_values("AIC").reset_index(drop=True)
    validos = tabla[tabla["LjungBox_p"] > 0.05]
    elegido = (validos if len(validos) else tabla).iloc[0]
    return tuple(elegido["orden"]), tuple(elegido["orden_est"]), tabla, bool(len(validos))


# --------------------------------------------------------------------------- aprendizaje automático
REJILLA_XGB = {
    "n_estimators": [100, 300, 500], "learning_rate": [0.03, 0.1], "max_depth": [2, 3],
    "min_child_weight": [1, 5], "subsample": [0.8, 1.0], "colsample_bytree": [0.8, 1.0], "reg_lambda": [1, 10],
}
REJILLA_LGBM = {
    "n_estimators": [100, 300, 500], "learning_rate": [0.03, 0.1], "max_depth": [2, 3], "num_leaves": [4, 8],
    "min_child_samples": [5, 10], "subsample": [0.8, 1.0], "colsample_bytree": [0.8, 1.0], "reg_lambda": [1, 10],
}


def muestrear_rejilla(rejilla: dict, n: int, semilla: int = SEMILLA) -> list[dict]:
    """Muestra aleatoria (sin reposición) de n combinaciones de la rejilla de la Tabla 7."""
    claves = list(rejilla)
    todas = list(itertools.product(*[rejilla[k] for k in claves]))
    rng = np.random.default_rng(semilla)
    idx = rng.choice(len(todas), size=min(n, len(todas)), replace=False)
    return [dict(zip(claves, todas[i])) for i in sorted(idx)]


def crear_modelo(tipo: str, params: dict):
    if tipo == "xgb":
        from xgboost import XGBRegressor
        return XGBRegressor(objective="reg:squarederror", tree_method="hist", n_jobs=1,
                            random_state=SEMILLA, verbosity=0, **params)
    if tipo == "lgbm":
        from lightgbm import LGBMRegressor
        return LGBMRegressor(n_jobs=1, random_state=SEMILLA, verbose=-1, subsample_freq=1,
                             min_data_in_bin=1, **params)
    raise ValueError(tipo)


def pron_ml_directo(X: np.ndarray, y: np.ndarray, t: int, h: int, tipo: str, params: dict,
                    min_filas: int = 12, devolver_modelo: bool = False):
    """Estrategia directa: objetivo Δ = y[s+h] − y[s] con filas s + h ≤ t; pronóstico y[t] + Δ̂."""
    filas = np.arange(0, t - h + 1)
    if len(filas) < min_filas:
        return (np.nan, None) if devolver_modelo else np.nan
    objetivo = y[filas + h] - y[filas]
    modelo = crear_modelo(tipo, params)
    modelo.fit(X[filas], objetivo)
    pred = float(y[t] + modelo.predict(X[t:t + 1])[0])
    return (pred, modelo) if devolver_modelo else pred


def pron_hibrido(Z: np.ndarray, y: np.ndarray, fc_sarima: np.ndarray, t: int, h: int, params: dict,
                 inicio_errores: int, min_filas: int = 8) -> float:
    """Modelo híbrido (sección 3.7.1): XGBoost estima el error fuera de muestra de SARIMA a h meses.
    fc_sarima[s, h-1] = pronóstico de SARIMA hecho en el origen s para s + h.
    Se entrena con pares (z_s, e_{s+h}) cuyo mes objetivo s + h ≤ t."""
    filas = np.arange(inicio_errores, t - h + 1)
    filas = filas[np.isfinite(fc_sarima[filas, h - 1])]
    base = fc_sarima[t, h - 1]
    if not np.isfinite(base):
        return np.nan
    if len(filas) < min_filas:
        return float(base)
    errores = y[filas + h] - fc_sarima[filas, h - 1]
    Zf = np.column_stack([Z[filas], fc_sarima[filas, h - 1] - y[filas]])
    zt = np.column_stack([Z[t:t + 1], [[base - y[t]]]])
    modelo = crear_modelo("xgb", params)
    modelo.fit(Zf, errores)
    return float(base + modelo.predict(zt)[0])


# =============================================================================================
# Evaluación en un bloque
# =============================================================================================
def tabla_pronosticos(meses, y, preds: dict, modelo: str, bloque_pos: tuple) -> pd.DataFrame:
    """preds[(t, h)] = valor pronosticado. Conserva solo los meses objetivo dentro del bloque."""
    ini, fin = bloque_pos
    filas = []
    for (t, h), v in preds.items():
        obj = t + h
        if ini <= obj <= fin:
            filas.append({"modelo": modelo, "origen": str(meses[t]), "h": h, "mes_objetivo": str(meses[obj]),
                          "real": float(y[obj]), "pronostico": v, "error": float(y[obj]) - v})
    return pd.DataFrame(filas)


def resumir_metricas(pron: pd.DataFrame, escala: float, claves=("modelo", "h")) -> pd.DataFrame:
    filas = []
    for k, g in pron.groupby(list(claves)):
        k = k if isinstance(k, tuple) else (k,)
        filas.append({**dict(zip(claves, k)), **metricas(g["real"], g["pronostico"], escala)})
    return pd.DataFrame(filas)


def guardar_json(obj, ruta):
    Path(ruta).write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def leer_json(ruta):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


# =============================================================================================
# Validación walk-forward y ajuste de hiperparámetros (secciones 3.6.4 y 3.7.1)
# =============================================================================================
def walk_ml(X: np.ndarray, y: np.ndarray, origenes, tipo: str, params: dict) -> dict:
    """Pronósticos directos para cada origen t y horizonte h (reentrenando en cada origen)."""
    preds = {}
    for t in origenes:
        for h in HORIZONTES:
            if t + h < len(y):
                preds[(t, h)] = pron_ml_directo(X, y, t, h, tipo, params)
    return preds


def puntaje_bloque(preds: dict, y: np.ndarray, bloque_pos: tuple, escala: float) -> float:
    """MASE promedio de los tres horizontes, con los meses objetivo dentro del bloque."""
    ini, fin = bloque_pos
    por_h = []
    for h in HORIZONTES:
        e = [y[t + h] - v for (t, hh), v in preds.items() if hh == h and ini <= t + h <= fin]
        if e:
            por_h.append(np.nanmean(np.abs(e)) / escala)
    return float(np.mean(por_h)) if por_h else np.inf


def ajustar_ml(X, y, origenes_val, val_pos, escala, tipo, combinaciones, n_jobs=-1):
    """Elige los hiperparámetros con menor MASE promedio en validación (sección 3.7.1)."""
    from joblib import Parallel, delayed

    def evaluar(params):
        return puntaje_bloque(walk_ml(X, y, origenes_val, tipo, params), y, val_pos, escala)

    puntajes = Parallel(n_jobs=n_jobs)(delayed(evaluar)(p) for p in combinaciones)
    tabla = pd.DataFrame(combinaciones).assign(MASE_validacion=puntajes).sort_values("MASE_validacion")
    mejor = combinaciones[int(np.argmin(puntajes))]
    return mejor, float(np.min(puntajes)), tabla


def walk_sarima(y: np.ndarray, orden, orden_est, origenes, exog: np.ndarray | None = None, n_jobs=-1) -> np.ndarray:
    """Matriz fc[t, h-1] con el pronóstico hecho en el origen t (reestimando los parámetros en cada origen)."""
    from joblib import Parallel, delayed

    def uno(t):
        ex = exog[: t + 1] if exog is not None else None
        return t, pron_sarima(y[: t + 1], orden, orden_est, H_MAX, ex)

    fc = np.full((len(y), H_MAX), np.nan)
    for t, f in Parallel(n_jobs=n_jobs)(delayed(uno)(t) for t in origenes):
        fc[t] = f
    return fc


def preds_desde_fc(fc: np.ndarray, origenes, n: int) -> dict:
    return {(t, h): float(fc[t, h - 1]) for t in origenes for h in HORIZONTES if t + h < n}


def walk_hibrido(Z, y, fc_sarima, origenes, params, inicio_errores) -> dict:
    preds = {}
    for t in origenes:
        for h in HORIZONTES:
            if t + h < len(y):
                preds[(t, h)] = pron_hibrido(Z, y, fc_sarima, t, h, params, inicio_errores)
    return preds


def ajustar_hibrido(Z, y, fc_sarima, origenes_val, val_pos, escala, combinaciones, inicio_errores, n_jobs=-1):
    from joblib import Parallel, delayed

    def evaluar(params):
        return puntaje_bloque(walk_hibrido(Z, y, fc_sarima, origenes_val, params, inicio_errores), y, val_pos, escala)

    puntajes = Parallel(n_jobs=n_jobs)(delayed(evaluar)(p) for p in combinaciones)
    tabla = pd.DataFrame(combinaciones).assign(MASE_validacion=puntajes).sort_values("MASE_validacion")
    return combinaciones[int(np.argmin(puntajes))], float(np.min(puntajes)), tabla


def shap_xgb(X: np.ndarray, y: np.ndarray, t: int, h: int, params: dict, nombres: list[str]) -> pd.Series:
    """Valores SHAP (TreeSHAP nativo de XGBoost) medios absolutos del modelo entrenado en el origen t."""
    import xgboost as xgb
    _, modelo = pron_ml_directo(X, y, t, h, "xgb", params, devolver_modelo=True)
    if modelo is None:
        return pd.Series(dtype=float)
    filas = np.arange(0, t - h + 1)
    contrib = modelo.get_booster().predict(xgb.DMatrix(X[filas]), pred_contribs=True)[:, :-1]
    return pd.Series(np.abs(contrib).mean(axis=0), index=nombres)


def comparar_dm(pron: pd.DataFrame, modelo_a: str, modelos_b: list[str], ajustar: bool = True) -> pd.DataFrame:
    """Diebold-Mariano (HLN) unilateral: ¿A tiene menor error absoluto que B? Holm por combustible y horizonte."""
    filas = []
    for h, g in pron.groupby("h"):
        piv = g.pivot_table(index="mes_objetivo", columns="modelo", values="error")
        for b in modelos_b:
            if modelo_a in piv and b in piv:
                r = dm_hln(piv[modelo_a].values, piv[b].values, int(h))
                filas.append({"h": h, "modelo_A": modelo_a, "modelo_B": b, **r})
    tabla = pd.DataFrame(filas)
    if ajustar and len(tabla):
        tabla["p_Holm"] = tabla.groupby("h")["p_valor"].transform(lambda p: holm(p.values))
    return tabla


# =============================================================================================
# SARIMAX con regresores rezagados h meses (estrategia directa por horizonte)
# =============================================================================================
def pron_sarimax_directo(y_hist: np.ndarray, x_hist: np.ndarray, h: int, orden, orden_est) -> float:
    """Para el horizonte h se estima y_s = β·x_{s−h} + u_s (u_s con estructura SARIMA).
    Al pronosticar y_{t+1}, …, y_{t+h} los regresores necesarios x_{t+1−h}, …, x_t ya son conocidos,
    por lo que no se supone ningún valor futuro de las variables exógenas."""
    y_hist, x_hist = np.asarray(y_hist, float), np.asarray(x_hist, float)
    if x_hist.ndim == 1:
        x_hist = x_hist[:, None]
    y_fit, x_fit = y_hist[h:], x_hist[: len(y_hist) - h]
    res = _sarimax(y_fit, orden, orden_est, x_fit)
    if res is None:
        return np.nan
    x_fut = x_hist[len(y_hist) - h:]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return float(np.asarray(res.forecast(steps=h, exog=x_fut))[-1])


def walk_sarimax_directo(y: np.ndarray, x: np.ndarray, orden, orden_est, origenes, n_jobs=-1) -> np.ndarray:
    from joblib import Parallel, delayed

    def uno(t):
        return t, [pron_sarimax_directo(y[: t + 1], x[: t + 1], h, orden, orden_est) for h in HORIZONTES]

    fc = np.full((len(y), H_MAX), np.nan)
    for t, f in Parallel(n_jobs=n_jobs)(delayed(uno)(t) for t in origenes):
        fc[t] = f
    return fc
