"""Motor de inferencia difusa (scikit-fuzzy, Mamdani) para evaluar el diseño visual
de un sitio frente a las reglas de su temática.

Entradas (crisp):
  distancia  0-100  ΔE promedio entre los colores del sitio y la paleta recomendada
  afinidad   0-1    qué tan adecuadas son las tipografías para la temática
  contraste  1-21   razón de contraste WCAG típica entre texto y fondo
Salida:
  puntaje    0-100  -> Inadecuado / Aceptable / Apropiado según los cortes de ReglasTematicas
"""
import itertools

import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

from . import estilos
from .colores import delta_e, es_neutro

ETIQUETAS = {
    "distancia": ["cercana", "media", "lejana"],
    "afinidad": ["baja", "media", "alta"],
    "contraste": ["bajo", "medio", "alto"],
}
# Aporte de cada término a la calidad: 0 = malo, 1 = regular, 2 = bueno
APORTE = {"cercana": 2, "media": 1, "lejana": 0, "baja": 0, "alta": 2, "bajo": 0, "medio": 1, "alto": 2}
SISTEMA = {"segoe ui", "helvetica neue", "helvetica", "arial", "verdana", "tahoma", "calibri"}


# ---------- Medidas crisp a partir de los estilos ----------
def medir(estilos_sitio: dict, reglas: dict) -> dict:
    paleta = [c["hex"] for c in reglas["paleta"]["recomendados"]]
    penalizados = reglas["paleta"]["penalizados"]
    um = reglas["umbrales"]["distanciaColor"]

    # Distancia de color: solo colores con matiz (los grises combinan con cualquier paleta)
    con_matiz = [c for c in estilos_sitio["colores"] if not es_neutro(c["hex"])][:8]
    detalle_colores, hallados_penalizados = [], []
    if con_matiz:
        total = sum(c["usos"] for c in con_matiz)
        acumulado = 0.0
        for c in con_matiz:
            d = min(delta_e(c["hex"], p) for p in paleta)
            pen = next((p for p in penalizados if delta_e(c["hex"], p["hex"]) < um["cerca"]), None)
            if pen:
                hallados_penalizados.append({"hex": c["hex"], "parecidoA": pen["hex"], "motivo": pen["motivo"]})
                d = max(d, um["lejos"])
            acumulado += d * c["usos"]
            detalle_colores.append({"hex": c["hex"], "usos": c["usos"], "distancia": round(d, 1)})
        distancia = acumulado / total
    else:
        distancia = (um["cerca"] + um["lejos"]) / 2  # sitio solo en grises: neutral

    # Afinidad tipográfica: 1 recomendada, 0.6 genérica o de sistema, 0.4 otra, 0 penalizada
    rec = {f.lower() for f in reglas["tipografia"]["recomendadas"]}
    pen_f = {f.lower() for f in reglas["tipografia"]["penalizadas"]}
    detalle_fuentes, total_f, suma_f = [], 0, 0.0
    for f in estilos_sitio["fuentes"]:
        nombre = f["familia"].lower()
        valor = 1.0 if nombre in rec else 0.0 if nombre in pen_f else \
            0.6 if (nombre in estilos.GENERICAS or nombre in SISTEMA) else 0.4
        detalle_fuentes.append({"familia": f["familia"], "usos": f["usos"], "valor": valor})
        total_f += f["usos"]
        suma_f += valor * f["usos"]
    afinidad = suma_f / total_f if total_f else 0.5  # sin fuentes: la del navegador

    return {
        "distancia": round(min(distancia, 100.0), 2),
        "afinidad": round(afinidad, 3),
        "contraste": round(min(estilos_sitio["contrasteBase"], estilos_sitio["contrasteMediana"]), 2),
        "detalleColores": detalle_colores,
        "detalleFuentes": detalle_fuentes,
        "coloresPenalizados": hallados_penalizados,
        "fuentesPenalizadas": [f["familia"] for f in detalle_fuentes if f["valor"] == 0.0],
    }


# ---------- Sistema difuso ----------
def construir(umbrales: dict) -> tuple[ctrl.ControlSystem, dict]:
    cerca, lejos = umbrales["distanciaColor"]["cerca"], umbrales["distanciaColor"]["lejos"]
    medio = (cerca + lejos) / 2
    cmin = umbrales["contrasteMinimo"]
    imax, amin = umbrales["puntaje"]["inadecuadoMax"], umbrales["puntaje"]["apropiadoMin"]

    distancia = ctrl.Antecedent(np.arange(0, 100.5, 0.5), "distancia")
    afinidad = ctrl.Antecedent(np.arange(0, 1.001, 0.01), "afinidad")
    contraste = ctrl.Antecedent(np.arange(1, 21.05, 0.05), "contraste")
    puntaje = ctrl.Consequent(np.arange(0, 100.5, 0.5), "puntaje")

    distancia["cercana"] = fuzz.trapmf(distancia.universe, [0, 0, cerca, medio])
    distancia["media"] = fuzz.trimf(distancia.universe, [cerca, medio, lejos])
    distancia["lejana"] = fuzz.trapmf(distancia.universe, [medio, lejos, 100, 100])

    afinidad["baja"] = fuzz.trapmf(afinidad.universe, [0, 0, 0.25, 0.45])
    afinidad["media"] = fuzz.trimf(afinidad.universe, [0.3, 0.5, 0.7])
    afinidad["alta"] = fuzz.trapmf(afinidad.universe, [0.55, 0.75, 1, 1])

    contraste["bajo"] = fuzz.trapmf(contraste.universe, [1, 1, 3, cmin])
    contraste["medio"] = fuzz.trimf(contraste.universe, [3, cmin, 7])
    contraste["alto"] = fuzz.trapmf(contraste.universe, [cmin, 7, 21, 21])

    puntaje["inadecuado"] = fuzz.trapmf(puntaje.universe, [0, 0, imax - 15, imax + 5])
    puntaje["aceptable"] = fuzz.trimf(puntaje.universe, [imax - 5, (imax + amin) / 2, amin + 5])
    puntaje["apropiado"] = fuzz.trapmf(puntaje.universe, [amin - 5, amin + 15, 100, 100])

    # Base de reglas completa: 27 combinaciones. Cada término aporta 0, 1 o 2 puntos;
    # suma >= 5 -> apropiado, 3-4 -> aceptable, <= 2 -> inadecuado.
    reglas, tabla = [], []
    for d, a, c in itertools.product(*ETIQUETAS.values()):
        suma = APORTE[d] + APORTE[a] + APORTE[c]
        salida = "apropiado" if suma >= 5 else "aceptable" if suma >= 3 else "inadecuado"
        reglas.append(ctrl.Rule(distancia[d] & afinidad[a] & contraste[c], puntaje[salida]))
        tabla.append({"distancia": d, "afinidad": a, "contraste": c, "salida": salida})
    variables = {"distancia": distancia, "afinidad": afinidad, "contraste": contraste, "puntaje": puntaje}
    return ctrl.ControlSystem(reglas), {"variables": variables, "tabla": tabla}


def _membresias(var, valor: float) -> dict:
    return {t: round(float(fuzz.interp_membership(var.universe, var[t].mf, valor)), 3) for t in var.terms}


def evaluar(medidas: dict, umbrales: dict) -> dict:
    sistema, extra = construir(umbrales)
    sim = ctrl.ControlSystemSimulation(sistema)
    for nombre in ("distancia", "afinidad", "contraste"):
        sim.input[nombre] = medidas[nombre]
    sim.compute()
    valor = float(sim.output["puntaje"])

    v = extra["variables"]
    grados = {n: _membresias(v[n], medidas[n]) for n in ("distancia", "afinidad", "contraste")}
    activadas = []
    for r in extra["tabla"]:
        fuerza = min(grados["distancia"][r["distancia"]], grados["afinidad"][r["afinidad"]],
                     grados["contraste"][r["contraste"]])
        if fuerza > 0:
            activadas.append({**r, "fuerza": round(fuerza, 3)})
    activadas.sort(key=lambda r: r["fuerza"], reverse=True)

    p = umbrales["puntaje"]
    clasificacion = "Inadecuado" if valor <= p["inadecuadoMax"] else \
        "Apropiado" if valor >= p["apropiadoMin"] else "Aceptable"
    return {
        "puntaje": round(valor, 1),
        "clasificacion": clasificacion,
        "membresias": grados,
        "salida": _membresias(v["puntaje"], valor),
        "reglasActivadas": activadas,
    }


def analizar(estilos_sitio: dict, reglas: dict) -> dict:
    medidas = medir(estilos_sitio, reglas)
    resultado = evaluar(medidas, reglas["umbrales"])

    recs = []
    cmin = reglas["umbrales"]["contrasteMinimo"]
    if estilos_sitio["contrasteMinimo"] < cmin:
        peor = min(estilos_sitio["pares"], key=lambda p: p["contraste"])
        recs.append({"prioridad": "alta", "origen": "diseno",
                     "mensaje": f"Contraste insuficiente ({peor['contraste']}:1 en '{peor['selector']}'); "
                                f"WCAG AA exige al menos {cmin}:1 para texto normal."})
    for c in medidas["coloresPenalizados"]:
        recs.append({"prioridad": "alta", "origen": "diseno",
                     "mensaje": f"El color {c['hex']} no es adecuado para la temática: {c['motivo']}"})
    for f in medidas["fuentesPenalizadas"]:
        recs.append({"prioridad": "alta", "origen": "diseno",
                     "mensaje": f"La fuente '{f}' no es adecuada; use alguna de: "
                                f"{', '.join(reglas['tipografia']['recomendadas'][:4])}."})
    minimo = reglas["tipografia"]["tamanoMinimoPx"]
    if estilos_sitio["tamanoBasePx"] and estilos_sitio["tamanoBasePx"] < minimo:
        recs.append({"prioridad": "media", "origen": "diseno",
                     "mensaje": f"El tamaño base del texto es {estilos_sitio['tamanoBasePx']:.0f}px; "
                                f"se recomienda al menos {minimo}px."})
    if medidas["distancia"] > reglas["umbrales"]["distanciaColor"]["lejos"]:
        sugerida = ", ".join(c["hex"] for c in reglas["paleta"]["recomendados"][:3])
        recs.append({"prioridad": "media", "origen": "diseno",
                     "mensaje": f"La paleta del sitio se aleja de la recomendada para la temática ({sugerida})."})

    return {**resultado, "entradas": {k: medidas[k] for k in ("distancia", "afinidad", "contraste")},
            "detalle": {k: medidas[k] for k in ("detalleColores", "detalleFuentes",
                                                 "coloresPenalizados", "fuentesPenalizadas")},
            "estilos": estilos_sitio, "recomendaciones": recs}
