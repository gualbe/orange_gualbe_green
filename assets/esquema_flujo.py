# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Esquema del workflow típico (doc/images/workflow.svg), con los iconos dentro.

Solo lleva nombres de widgets y de señales, que son los mismos en los dos idiomas.
"""
import base64
import math
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONOS = os.path.join(RAIZ, "orangecontrib", "orange_gualbe_green", "widgets", "icons")
LETRA = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

NODOS = {      # nombre: (x, y, icono o None si es de Orange)
    "File": (90, 80, None),
    "Meta-Features": (330, 60, "metafeatures"),
    "Algorithm Recommender": (330, 190, "recommender"),
    "Test & Score": (600, 100, None),
    "Green Evaluation": (600, 240, "greenevaluation"),
    "Calibrated Learner": (850, 160, None),
    "Predictions": (850, 330, None),
    "Dataset Catalog": (90, 370, "datasetcatalog"),
    "Knowledge Base": (330, 370, "knowledgebase"),
    "Recommendation Models": (600, 370, "recommendationmodels"),
}
ENLACES = (    # de, a, señal; test_workflow.py comprueba que Orange los admite
    ("File", "Meta-Features", "Data"),
    ("File", "Algorithm Recommender", "Data"),
    ("Algorithm Recommender", "Test & Score", "Learners"),
    ("Algorithm Recommender", "Green Evaluation", "Recommendation"),
    ("Green Evaluation", "Calibrated Learner", "Best Learner"),
    ("Calibrated Learner", "Predictions", "Model"),
    ("Dataset Catalog", "Knowledge Base", "Datasets"),
    ("Knowledge Base", "Recommendation Models", "Knowledge Base"),
    ("Recommendation Models", "Algorithm Recommender", "Model"),
)


def escribe(x, y, texto, tamano, color, negrita=False):
    return (f'<text x="{x:.0f}" y="{y:.0f}" font-family="{LETRA}" font-size="{tamano}" '
            f'text-anchor="middle" font-weight="{"bold" if negrita else "normal"}" '
            f'fill="{color}" stroke="white" stroke-width="4" paint-order="stroke">'
            f'{texto.replace("&", "&amp;")}</text>')


lineas, nodos, letras = [], [], []
for a, b, senal in ENLACES:
    (x1, y1, _), (x2, y2, _) = NODOS[a], NODOS[b]
    largo = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / largo, (y2 - y1) / largo
    xa, ya, xb, yb = x1 + 28 * ux, y1 + 28 * uy, x2 - 28 * ux, y2 - 28 * uy
    base = xb - 9 * ux, yb - 9 * uy
    lineas.append(f'<line x1="{xa:.1f}" y1="{ya:.1f}" x2="{base[0]:.1f}" y2="{base[1]:.1f}" '
                  'stroke="#666" stroke-width="2"/>')
    lineas.append(f'<polygon points="{xb:.1f},{yb:.1f} {base[0] - 5 * uy:.1f},'
                  f'{base[1] + 5 * ux:.1f} {base[0] + 5 * uy:.1f},{base[1] - 5 * ux:.1f}" '
                  'fill="#666"/>')
    letras.append(escribe((xa + xb) / 2, (ya + yb) / 2 - 7, senal, 11, "#666"))
for nombre, (x, y, icono) in NODOS.items():
    nodos.append(f'<circle cx="{x}" cy="{y}" r="24" fill="{"#7CB342" if icono else "#B2B2B2"}"/>')
    if icono:
        with open(os.path.join(ICONOS, icono + ".svg"), "rb") as f:
            datos = base64.b64encode(f.read()).decode()
        nodos.append(f'<image x="{x - 17}" y="{y - 17}" width="34" height="34" '
                     f'href="data:image/svg+xml;base64,{datos}"/>')
    letras.append(escribe(x, y + 42, nombre, 13, "#222", True))
with open(os.path.join(RAIZ, "doc", "images", "workflow.svg"), "w", encoding="utf-8") as f:
    f.write('<svg xmlns="http://www.w3.org/2000/svg" width="940" height="430" '
            'viewBox="0 0 940 430"><rect width="100%" height="100%" fill="white"/>'
            + "".join(lineas + nodos + letras) + "</svg>\n")
