# orange_gualbe_green

**[English](#english)** · **[Español](#español)**

[![PyPI](https://img.shields.io/pypi/v/orange-gualbe-green)](https://pypi.org/project/orange-gualbe-green/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25567384.svg)](https://doi.org/10.5281/zenodo.25567384)

![Workflow](https://raw.githubusercontent.com/gualbe/orange_gualbe_green/main/doc/images/workflow.svg)

## English

Add-on for [Orange Data Mining](https://orangedatamining.com/) that recommends **which learning
algorithms to try on a dataset before training any of them**, and tells what they cost in time,
energy and CO₂. Six widgets, in the **Green Computing** category, with their interface and help in
English and Spanish.

### Installation

In Orange: **Options → Add-ons… → Add more…**, type `orange_gualbe_green`, and restart Orange. Or
with `pip`, in the same Python environment as Orange:

```bash
pip install orange_gualbe_green
```

It needs nothing but Orange. XGBoost and CatBoost are recommended only if they are installed (the
Orange application includes them).

### Example workflows

In Orange, **Help → Example Workflows**: four workflows ready to open, whose titles start with “Green
Computing”: getting a recommendation, describing a dataset, measuring energy and CO₂, and training
your own recommendation model.

### User manual

A practical guide with nine step-by-step exercises, screenshots and solutions. **The manual is in
Spanish**; the help of each widget (F1) is in English too:

- [Manual on the web (Spanish)](https://gualbe.github.io/orange_gualbe_green/), with a search box
- [Manual in PDF (Spanish)](https://github.com/gualbe/orange_gualbe_green/blob/main/manual/Manual_usuario_orange_gualbe_green.pdf)
- [Manual in Word (Spanish)](https://github.com/gualbe/orange_gualbe_green/blob/main/manual/Manual_usuario_orange_gualbe_green.docx)

### Widgets

| Widget | What it does |
|---|---|
| **Algorithm Recommender** | Names three algorithms that complement each other, with their expected loss, time and risk. In less than a second, without training. |
| **Green Evaluation** | Trains them and measures accuracy, time and memory; estimates energy and CO₂, and what is saved by not trying them all. |
| **Meta-Features** | Describes a dataset with numbers and places it among the known ones. |
| **Dataset Catalog** | Searches and downloads datasets from OpenML, PMLB, UCI or a folder. |
| **Knowledge Base** | Creates, extends and examines the bases the recommendation learns from. |
| **Recommendation Models** | Trains, tests and manages recommendation models and their versions. |

![Algorithm Recommender](https://raw.githubusercontent.com/gualbe/orange_gualbe_green/main/doc/images/algorithmrecommender_en.png)

### What to expect

It includes a model trained with 387 public datasets. Tested on datasets it had not seen, this is how
much worse its choice is, on average, than the best algorithm of each dataset:

| Average loss | Classification (MCC) | Regression (R²) |
|---|---|---|
| First recommended | 0.030 | 0.023 |
| Always the same algorithm | 0.036 (XGBoost) | 0.024 (CatBoost) |
| **Best of the three recommended** | **0.011** | **0.008** |
| Best of always the same three | 0.014 | 0.009 |
| One at random | 0.092 | 0.096 |

The way to use it is to **try the three**: that takes about half the time of trying them all. In
classification, the three improve on a fixed choice by a small but clear margin; the first one alone
probably does too, but that is at the limit of what the tests can show. In regression there is no proven
difference. Energy and CO₂ are estimates (formula of
[Green Algorithms](https://doi.org/10.1002/advs.202100707), electricity data from
[Ember](https://ember-energy.org/)), not the reading of a meter.

### Privacy

The network is only used by Dataset Catalog and by Knowledge Base when it measures datasets chosen
there that have not been downloaded yet. Your data, bases and models stay on your computer.

### Citing

Cite the add-on with its DOI, [10.5281/zenodo.25567384](https://doi.org/10.5281/zenodo.25567384), which always leads to the latest
version:

> Asencio Cortés, G. (2026). *orange_gualbe_green* [Software]. Zenodo.
> https://doi.org/10.5281/zenodo.25567384

## Español

Add-on para [Orange Data Mining](https://orangedatamining.com/) que recomienda **qué algoritmos de
aprendizaje probar con unos datos antes de entrenar ninguno**, y dice lo que cuestan en tiempo, energía
y CO₂. Seis widgets, en la categoría **Green Computing**, con interfaz y ayuda en inglés y español.

### Instalación

En Orange: **Options → Add-ons… → Add more…**, escriba `orange_gualbe_green` y reinicie Orange. O con
`pip`, en el mismo entorno de Python que Orange:

```bash
pip install orange_gualbe_green
```

No necesita nada más que Orange. XGBoost y CatBoost solo se recomiendan si están instalados (la
aplicación Orange los trae).

### Workflows de ejemplo

En Orange, **Help → Example Workflows**: cuatro workflows listos para abrir, cuyo título empieza por
«Green Computing»: pedir una recomendación, describir un conjunto de datos, medir energía y CO₂, y
entrenar un modelo de recomendación propio.

### Manual de usuario

Guía práctica con nueve ejercicios paso a paso, capturas y soluciones:

- [Manual en la web](https://gualbe.github.io/orange_gualbe_green/), con buscador
- [Manual en PDF](https://github.com/gualbe/orange_gualbe_green/blob/main/manual/Manual_usuario_orange_gualbe_green.pdf)
- [Manual en Word](https://github.com/gualbe/orange_gualbe_green/blob/main/manual/Manual_usuario_orange_gualbe_green.docx)

### Widgets

| Widget | Qué hace |
|---|---|
| **Algorithm Recommender** | Propone tres algoritmos que se complementan, con su pérdida esperada, su tiempo y su riesgo. En menos de un segundo y sin entrenar. |
| **Green Evaluation** | Los entrena y mide acierto, tiempo y memoria; estima la energía y el CO₂, y lo que se ahorra al no probarlos todos. |
| **Meta-Features** | Describe un conjunto de datos con números y lo sitúa entre los conocidos. |
| **Dataset Catalog** | Busca y descarga conjuntos de OpenML, PMLB, UCI o una carpeta. |
| **Knowledge Base** | Crea, amplía y examina las bases de las que aprende la recomendación. |
| **Recommendation Models** | Entrena, prueba y gestiona los modelos de recomendación y sus versiones. |

![Algorithm Recommender](https://raw.githubusercontent.com/gualbe/orange_gualbe_green/main/doc/images/algorithmrecommender_es.png)

### Qué se puede esperar

Trae un modelo entrenado con 387 conjuntos públicos. Probado con conjuntos que no había visto, esto es
lo que pierde de media su elección frente al mejor algoritmo de cada conjunto:

| Pérdida media | Clasificación (MCC) | Regresión (R²) |
|---|---|---|
| El primero recomendado | 0,030 | 0,023 |
| Siempre el mismo algoritmo | 0,036 (XGBoost) | 0,024 (CatBoost) |
| **El mejor de los tres recomendados** | **0,011** | **0,008** |
| El mejor de siempre los mismos tres | 0,014 | 0,009 |
| Uno al azar | 0,092 | 0,096 |

Lo que conviene es **probar los tres**: lleva cerca de la mitad de tiempo que probarlos todos. En
clasificación, los tres mejoran a una elección fija por un margen pequeño, pero claro; el primero solo
probablemente también, pero queda en el límite de lo que las pruebas pueden demostrar. En regresión no
hay una diferencia demostrada. La energía y el CO₂ son estimaciones (fórmula de
[Green Algorithms](https://doi.org/10.1002/advs.202100707), datos de electricidad de
[Ember](https://ember-energy.org/)), no la lectura de un contador.

### Privacidad

Solo usan la red Dataset Catalog y Knowledge Base, esta última cuando mide conjuntos elegidos allí que
aún no se han descargado. Sus datos, bases y modelos se quedan en su ordenador.

### Programar con el add-on

Todo lo que hacen los widgets está también en `orangecontrib.orange_gualbe_green.api`, sin interfaz:

```python
from Orange.data import Table
from orangecontrib.orange_gualbe_green import api

store = api.Store()
advice = api.recommend(Table("heart_disease"), store.load_model(store.active().model))
print(advice.portfolio)
```

### Desarrollo

Cada `tests/test_*.py` es un script que se ejecuta con el Python de Orange. La ayuda (F1 / «?») se
genera con Sphinx dentro del paquete antes de empaquetar; `assets/` guarda los programas que hacen las
capturas, el esquema, el catálogo, la base de fábrica y los workflows de ejemplo
(`assets/generar_ejemplos.py`, con el Python de Orange 3.40).

```bash
python -m sphinx -b html doc orangecontrib/orange_gualbe_green/_help/html
```

El manual en Word y PDF (`manual/`) y su versión web (`docs/`, que publica GitHub Pages) salen de los
mismos textos con `manual/fuentes/generar.sh`; no se editan a mano. No confunda `docs/` con `doc/`, la
ayuda de Orange.

Este repositorio es la **fuente de verdad**. Al publicar una release `vX.Y.Z` en GitHub, el workflow
`.github/workflows/publish.yml` genera la ayuda, construye el paquete, lo sube a
[PyPI](https://pypi.org/project/orange-gualbe-green/) con
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/) y adjunta los ficheros a la release. Se
niega si la etiqueta no coincide con la versión de `pyproject.toml`.

### Origen

La idea parte del Trabajo Fin de Grado de Antonio García Olivero (Universidad Pablo de Olavide,
2025-2026), dirigido por Gualberto Asencio Cortés. El add-on es un diseño y un código nuevos: no
contiene código, datos ni modelos de aquel trabajo.

### Licencia y autoría

**Autor:** Gualberto Asencio Cortés · Copyright © 2026.

`orange_gualbe_green` es software libre bajo la licencia
[GPL-3.0-or-later](https://github.com/gualbe/orange_gualbe_green/blob/main/LICENSE)
(GNU GPL versión 3 o posterior), la misma familia de licencia que Orange, del que
el add-on importa y hereda clases.

Además, al amparo del artículo 7 de la GPL-3, el fichero
[`NOTICE`](https://github.com/gualbe/orange_gualbe_green/blob/main/NOTICE) añade
unos términos adicionales que se aplican al material del autor:

- **Atribución (7 b):** toda copia o versión modificada, completa o parcial, debe
  conservar el aviso de copyright y la atribución de autoría a Gualberto Asencio
  Cortés en los ficheros fuente, en la documentación y en `NOTICE`.
- **Origen y versiones modificadas (7 c):** no se puede falsear el origen del
  material; las versiones modificadas deben marcarse como distintas del original
  y no pueden presentarse como el add-on original ni como publicadas o
  respaldadas por su autor.
- **Nombres (7 e):** no se concede ningún derecho sobre los nombres
  «orange_gualbe», «Orange Gualbe» ni «Gualbe».

**Forks y versiones derivadas.** Se puede estudiar, modificar y redistribuir el
código en los términos de la GPL-3, pero quien distribuya una versión modificada
debe publicarla con otro nombre de paquete y de proyecto (que no contenga esos
nombres), indicar que es una versión modificada de `orange_gualbe_green` y no
presentarla como oficial ni como obra del autor.

**Cómo citar.** Cite el add-on con su DOI general de Zenodo,
[10.5281/zenodo.25567384](https://doi.org/10.5281/zenodo.25567384), que remite siempre a la
última versión (cada una tiene además el suyo). También puede tomar los metadatos de
[`CITATION.cff`](https://github.com/gualbe/orange_gualbe_green/blob/main/CITATION.cff)
(GitHub ofrece «Cite this repository» con el formato APA o BibTeX), por ejemplo:

> Asencio Cortés, G. (2026). *orange_gualbe_green* (versión X.Y.Z)
> [Software]. Zenodo. https://doi.org/10.5281/zenodo.25567384

**Componentes de terceros.** El add-on depende de Orange Data Mining (GPL-3.0 o
posterior, Bioinformatics Laboratory, Universidad de Liubliana), que se instala
aparte. No se ha copiado código de Orange ni de otros proyectos.
