# orange_gualbe_green

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_green/main/assets/banner.svg" alt="orange_gualbe_green" width="860">
</p>

<p align="center">
  <a href="https://pypi.org/project/orange-gualbe-green/"><img src="https://img.shields.io/pypi/v/orange-gualbe-green?label=PyPI&color=blue" alt="PyPI"></a>
  <a href="https://github.com/gualbe/orange_gualbe_green/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue" alt="License: GPL-3.0-or-later"></a>
  <a href="https://orangedatamining.com/"><img src="https://img.shields.io/badge/Orange3-add--on-F7941D" alt="Orange3 add-on"></a>
  <a href="https://doi.org/10.5281/zenodo.25567384"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25567384.svg" alt="DOI"></a>
</p>

**[English](#english)** · **[Español](#español)**

## English

Add-on for [Orange Data Mining](https://orangedatamining.com/) that recommends **which learning algorithms to try on a
dataset before training any of them**, and tells what they cost in time, energy and CO₂. It adds the **Green Computing**
category, with six widgets whose interface and help are in English and Spanish.

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_green/main/doc/images/workflow.svg" alt="How the six widgets connect: a data table goes to Algorithm Recommender, whose algorithms are tried in Test and Score or measured in Green Evaluation; Dataset Catalog, Knowledge Base and Recommendation Models build your own model" width="860">
</p>

### Widgets

| Widget | What it does |
|---|---|
| **Algorithm Recommender** | Names three algorithms that complement each other, with their expected loss, time and risk. In less than a second, without training. |
| **Green Evaluation** | Trains them and measures accuracy, time and memory; estimates energy and CO₂, and what is saved by not trying them all. |
| **Meta-Features** | Describes a dataset with numbers and places it among the known ones. |
| **Dataset Catalog** | Searches and downloads datasets from OpenML, PMLB, UCI or a folder. |
| **Knowledge Base** | Creates, extends and examines the bases the recommendation learns from. |
| **Recommendation Models** | Trains, tests and manages recommendation models and their versions. |

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_green/main/doc/images/algorithmrecommender_en.png" alt="Algorithm Recommender: the three recommended algorithms, the table with all of them, and a chart of loss against time" width="860">
</p>

### Installation

In Orange: **Options → Add-ons… → Add more…**, type `orange_gualbe_green`, and restart Orange. Or with `pip`, in the
same Python environment as Orange:

```bash
pip install orange_gualbe_green
```

It needs nothing but Orange 3.32 or later. XGBoost and CatBoost are recommended only if they are installed (the Orange
application includes them). Tested on macOS with Orange 3.40 and 3.41; not yet on Windows or Linux.

### Example workflows

In Orange, **Help → Example Workflows**: four workflows ready to open, whose titles start with “Green Computing”. Their
notes are in English and Spanish, and their data come with Orange:

1. Three algorithms to try, before training any.
2. Whether a dataset is like the known ones.
3. Measuring accuracy, time, energy and CO₂.
4. A recommendation model with your own data.

### User manual

In Orange, **Help → Add-on User Manuals → Green Computing**. It is a practical guide **in Spanish**, with nine
step-by-step exercises, screenshots and solutions. The help of each widget (F1) is in English and Spanish.

- [Manual on the web (Spanish)](https://gualbe.github.io/orange_gualbe_green/), with a search box and the examples to download
- [Manual in PDF (Spanish)](https://github.com/gualbe/orange_gualbe_green/blob/main/manual/Manual_usuario_orange_gualbe_green.pdf)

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

### Origin

The idea comes from the bachelor's thesis of Antonio García Olivero (Universidad Pablo de Olavide, 2025-2026),
supervised by Gualberto Asencio Cortés. The add-on is a new design and new code: it contains no code, data or models
from that work.

### Development

How to build, test and publish it: [`DESARROLLO.md`](https://github.com/gualbe/orange_gualbe_green/blob/main/DESARROLLO.md)
(in Spanish). What changed in each version:
[`CHANGELOG.md`](https://github.com/gualbe/orange_gualbe_green/blob/main/CHANGELOG.md) (in Spanish).

### License and authorship

**Author:** Gualberto Asencio Cortés · Copyright © 2026.

Free software under the [GPL-3.0-or-later](https://github.com/gualbe/orange_gualbe_green/blob/main/LICENSE), with the
additional terms in [`NOTICE`](https://github.com/gualbe/orange_gualbe_green/blob/main/NOTICE): keep the attribution to the
author, mark modified versions as such, and publish them under another name.

It runs on Orange Data Mining (GPL-3.0 or later, Bioinformatics Laboratory, University of Ljubljana), which is
installed separately. No code from Orange or from other projects has been copied.

### Citing

With its general Zenodo DOI, which always leads to the latest version:

> Asencio Cortés, G. (2026). *orange_gualbe_green* [Software]. Zenodo.
> https://doi.org/10.5281/zenodo.25567384

The metadata are in [`CITATION.cff`](https://github.com/gualbe/orange_gualbe_green/blob/main/CITATION.cff); GitHub gives them
in APA or BibTeX format with “Cite this repository”. Each release also has its own DOI on Zenodo.

## Español

Add-on para [Orange Data Mining](https://orangedatamining.com/) que recomienda **qué algoritmos de aprendizaje probar
con unos datos antes de entrenar ninguno**, y dice lo que cuestan en tiempo, energía y CO₂. Añade la categoría
**Green Computing**, con seis widgets cuya interfaz y ayuda están en inglés y español.

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_green/main/doc/images/workflow.svg" alt="Cómo se conectan los seis widgets: una tabla de datos va a Algorithm Recommender, cuyos algoritmos se prueban en Test and Score o se miden en Green Evaluation; Dataset Catalog, Knowledge Base y Recommendation Models crean un modelo propio" width="860">
</p>

### Widgets

| Widget | Qué hace |
|---|---|
| **Algorithm Recommender** | Propone tres algoritmos que se complementan, con su pérdida esperada, su tiempo y su riesgo. En menos de un segundo y sin entrenar. |
| **Green Evaluation** | Los entrena y mide acierto, tiempo y memoria; estima la energía y el CO₂, y lo que se ahorra al no probarlos todos. |
| **Meta-Features** | Describe un conjunto de datos con números y lo sitúa entre los conocidos. |
| **Dataset Catalog** | Busca y descarga conjuntos de OpenML, PMLB, UCI o una carpeta. |
| **Knowledge Base** | Crea, amplía y examina las bases de las que aprende la recomendación. |
| **Recommendation Models** | Entrena, prueba y gestiona los modelos de recomendación y sus versiones. |

<p align="center">
  <img src="https://raw.githubusercontent.com/gualbe/orange_gualbe_green/main/doc/images/algorithmrecommender_es.png" alt="Algorithm Recommender: los tres algoritmos recomendados, la tabla con todos y un gráfico de la pérdida frente al tiempo" width="860">
</p>

### Instalación

En Orange: **Options → Add-ons… → Add more…**, escribe `orange_gualbe_green` y reinicia Orange. O con `pip`, en el
mismo entorno de Python que Orange:

```bash
pip install orange_gualbe_green
```

No necesita nada más que Orange 3.32 o posterior. XGBoost y CatBoost solo se recomiendan si están instalados (la
aplicación Orange los trae). Probado en macOS con Orange 3.40 y 3.41; en Windows y Linux, todavía no.

### Workflows de ejemplo

En Orange, **Help → Example Workflows**: cuatro workflows listos para abrir, cuyo título empieza por «Green Computing».
Sus notas están en inglés y en español, y sus datos vienen con Orange:

1. Tres algoritmos que probar, antes de entrenar ninguno.
2. Si un conjunto de datos se parece a los conocidos.
3. Medir el acierto, el tiempo, la energía y el CO₂.
4. Un modelo de recomendación con datos propios.

### Manual de usuario

En Orange, **Help → Add-on User Manuals → Green Computing**. Es una guía práctica con nueve ejercicios paso a paso,
capturas y soluciones. También:

- [Manual en la web](https://gualbe.github.io/orange_gualbe_green/), con buscador y con los ejemplos para descargar
- [Manual en PDF](https://github.com/gualbe/orange_gualbe_green/blob/main/manual/Manual_usuario_orange_gualbe_green.pdf)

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
aún no se han descargado. Tus datos, bases y modelos se quedan en tu ordenador.

### Origen

La idea parte del Trabajo Fin de Grado de Antonio García Olivero (Universidad Pablo de Olavide,
2025-2026), dirigido por Gualberto Asencio Cortés. El add-on es un diseño y un código nuevos: no
contiene código, datos ni modelos de aquel trabajo.

### Desarrollo

Cómo se construye, se prueba y se publica:
[`DESARROLLO.md`](https://github.com/gualbe/orange_gualbe_green/blob/main/DESARROLLO.md). Qué cambió en cada versión:
[`CHANGELOG.md`](https://github.com/gualbe/orange_gualbe_green/blob/main/CHANGELOG.md).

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

**Componentes de terceros.** El add-on depende de Orange Data Mining (GPL-3.0 o
posterior, Bioinformatics Laboratory, Universidad de Liubliana), que se instala
aparte. No se ha copiado código de Orange ni de otros proyectos.

### Cómo citar

Con su DOI general de Zenodo, que remite siempre a la última versión:

> Asencio Cortés, G. (2026). *orange_gualbe_green* [Software]. Zenodo.
> https://doi.org/10.5281/zenodo.25567384

Los metadatos están en [`CITATION.cff`](https://github.com/gualbe/orange_gualbe_green/blob/main/CITATION.cff); GitHub los da en
formato APA o BibTeX con «Cite this repository». Cada release tiene además su propio DOI en Zenodo.
