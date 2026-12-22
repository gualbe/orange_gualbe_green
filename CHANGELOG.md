# Cambios

Cada versión se publica a la vez en GitHub (release `vX.Y.Z`) y en
[PyPI](https://pypi.org/project/orange-gualbe-green/).

## 0.1.0 (sin publicar)

Primera versión. Motor sin interfaz (`orange_gualbe_green.api`):

- Meta-características propias, invariantes a la escala y con coste acotado.
- 13 algoritmos de clasificación y 12 de regresión, como Learner de Orange.
- Experimentos en subprocesos aislados y reanudables, con límites de tiempo y memoria. Los
  tiempos se miden aparte, vigilando la carga de otros programas.
- Bases de conocimiento (SQLite) y modelos de recomendación con versiones, sin pickle.
- Recomendación validada por familias, con incertidumbre y aviso de datos poco corrientes.
- Base de conocimiento de fábrica con 387 conjuntos públicos (4.661 validaciones completas) y un modelo
  entrenado con ella. En clasificación pierde menos que usar siempre el mismo algoritmo (0,030
  frente a 0,036 de MCC) y su trío, menos que los tres mejores fijos (0,011 frente a 0,014). En
  regresión no hay una diferencia clara con las referencias.
- Conectores para OpenML, PMLB, UCI, carpetas y tablas de Orange.
- Estimación documentada de energía y CO₂.
