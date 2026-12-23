"""Artículo 2 (5.3 y 5.4): el mercado frente a aceptar la sobrecarga, sin mercado ni refuerzo.

Postproceso de los sorteos de a2_trayectoria_v2.py, con el mismo cálculo que a2_plazo_fallo_v2.py. «No hacer nada»
hasta T es el caso sin mercado de la ecuación del coste de fallo en todos los años: no hay pago, φ_t = 1 y cada año
con necesidad se paga c · E_t + K_f; el refuerzo entra en T+1. Se compara, sorteo a sorteo, con el mejor plan de
mercado sin exigencia de fiabilidad y con fiabilidad conjunta >= 0,9.

Uso (un minuto):
    python scripts/articulo2/a2_no_hacer_nada.py --casos tray2_2c_va_ac_n2000 tray2_2c_va_ac_th1_agrresve_uno_pasos_n2000
Salida: results/articulo2/no_hacer_nada.csv (beneficios) y no_hacer_nada_umbral.csv (K_f y c de equilibrio).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a2_plazo_fallo_v2 as PF  # noqa: E402
import a2_trayectoria_v2 as V2  # noqa: E402

COSTES, FIJOS = [0.0, 3.0, 10.0, 22.9], [0.0, 10.0, 50.0]


def mejor(M, R, c: float, Kf: float, nada: bool, p_min: float = 0.0) -> dict:
    res, cub, pago, En, post = M
    if nada:
        res, cub, pago = res & False, cub & False, pago * 0.0
    planes = [PF.evaluar(res, cub, pago, En, post, R, T, pol, 2, c, Kf, 0.5)
              for T in range(V2.A0 - 1, int(max(cub.columns)) + 1) for pol in ("sigue", "adelanta")
              if not (nada and pol == "adelanta")]
    return max((x for x in planes if x["p_conjunta_T"] >= p_min), key=lambda x: x["beneficio_med_keur"])


def umbral(f, maximo: float) -> float:
    """Raíz de f en (0, maximo): 0 si el mercado gana ya en cero, NaN si no gana en todo el rango."""
    if f(0.0) >= 0:
        return 0.0
    return float(brentq(f, 0.0, maximo, xtol=0.01)) if f(maximo) > 0 else float("nan")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--casos", nargs="+", default=["tray2_2c_va_ac_n2000", "tray2_2c_va_ac_th1_agrresve_uno_pasos_n2000"])
    a = ap.parse_args()
    V2.ZONA = "z1"
    R = pd.read_csv(PF.OUT / "reserva_van.csv").set_index("anio").reserva_keur
    filas, umbrales = [], []
    for caso in a.casos:
        L = pd.read_csv(PF.OUT / f"{caso}_sorteos.csv")
        E = PF.energias(L, "ac", 80.0)
        for cb, g in L[L.regla == "pay_as_bid"].groupby("con_bateria"):
            M = PF.matrices(g, E, "cubre")
            for c in COSTES:
                for Kf in FIJOS:
                    fila = {"caso": caso, "con_bateria": cb, "coste_keur_mwh": c, "fijo_keur": Kf}
                    for nombre, nada, p in (("mercado", False, 0.0), ("mercado_p09", False, 0.9), ("nada", True, 0.0)):
                        x = mejor(M, R, c, Kf, nada, p)
                        fila.update({f"{nombre}_keur": x["beneficio_med_keur"], f"{nombre}_T": x["T_plan"]})
                    filas.append(fila)
            for p in (0.0, 0.9):
                def dif(c, Kf):
                    return mejor(M, R, c, Kf, False, p)["beneficio_med_keur"] - mejor(M, R, c, Kf, True)["beneficio_med_keur"]
                umbrales.append({"caso": caso, "con_bateria": cb, "p_min_conjunta": p,
                                 "fijo_equilibrio_c3_keur": umbral(lambda k: dif(3.0, k), 100.0),
                                 "coste_equilibrio_fijo0_keur_mwh": umbral(lambda c: dif(c, 0.0), 200.0)})
    D, U = pd.DataFrame(filas).round(3), pd.DataFrame(umbrales).round(2)
    D.to_csv(PF.OUT / "no_hacer_nada.csv", index=False)
    U.to_csv(PF.OUT / "no_hacer_nada_umbral.csv", index=False)
    pd.set_option("display.width", 220)
    print(D.to_string(index=False), U.to_string(index=False), sep="\n\n")


if __name__ == "__main__":
    main()
