# Desarrollo de orange_gualbe_green

## Entorno

```bash
git clone https://github.com/gualbe/orange_gualbe_green.git
cd orange_gualbe_green
python -m venv .venv && source .venv/bin/activate
pip install Orange3 PyQt5 sphinx
pip install -e .
python -m Orange.canvas
```

XGBoost y CatBoost son opcionales: `pip install xgboost catboost`. También `psutil`: sin él no hay límite de memoria al
medir.

## Programar con el add-on

Todo lo que hacen los widgets está también en `orangecontrib.orange_gualbe_green.api`, sin interfaz:

```python
from Orange.data import Table
from orangecontrib.orange_gualbe_green import api

store = api.Store()
advice = api.recommend(Table("heart_disease"), store.load_model(store.active().model))
print(advice.portfolio)
```

La ayuda (F1) trae un ejemplo más completo, en `doc/api.rst`, y el manual, en su apéndice B.

## Pruebas

Cada `tests/test_*.py` es un script que se ejecuta con el Python de Orange y sale con un código distinto de 0 si algo
falla:

```bash
python tests/test_recomendador.py
```

`test_metafeatures.py` y `test_carga.py` miden tiempos y carga: necesitan el ordenador desocupado.

## Cabecera del README

`assets/banner.svg` sale de la descripción de `pyproject.toml` y del icono y el color de la categoría:

```bash
python3 assets/cabecera.py
```

## Capturas, esquema, catálogo y base de fábrica

`assets/` guarda los programas que los hacen:

| Programa | Qué hace |
|---|---|
| `capturas_ayuda.py en` y `capturas_ayuda.py es` | Las capturas de los widgets (`doc/images/`), que usan la ayuda y el README |
| `esquema_flujo.py` | El esquema de los widgets, `doc/images/workflow.svg` |
| `generar_catalogo.py` | El catálogo de conjuntos recomendados, a partir de `seleccion_catalogo.txt` |
| `construir_base.py` | La base de conocimiento y el modelo de fábrica: lleva horas, y se puede parar y reanudar |

## Workflows de ejemplo

Se describen en `assets/generar_ejemplos.py`, que los monta con los widgets reales, con el Python de Orange 3.40, y los
guarda en `orangecontrib/orange_gualbe_green/tutorials/`:

```bash
python assets/generar_ejemplos.py
```

## Ayuda de los widgets

La ayuda (F1 o el icono «?») se genera con [Sphinx](https://www.sphinx-doc.org/) desde `doc/`, dentro del propio
paquete, y debe rehacerse antes de empaquetar:

```bash
python -m sphinx -b html doc orangecontrib/orange_gualbe_green/_help/html
```

## Manual de usuario

El PDF (`manual/`) y la versión web (`docs/`, que publica GitHub Pages) salen de los mismos textos con
`manual/fuentes/generar.sh`; no se editan a mano. Funciona en macOS, con Orange y LibreOffice instalados. El guion hace
también un Word, que se queda en el equipo donde se genera: no se sube.
[`manual/fuentes/web/LEEME.md`](manual/fuentes/web/LEEME.md) explica cómo se hace la web. No confundas `docs/` con
`doc/`, la ayuda de los widgets.

En Orange, el manual se abre desde **Help → Add-on User Manuals** (`orangecontrib/orange_gualbe_green/_manuales.py`).

## Mantenimiento y publicación en PyPI

Este repositorio es la **fuente de verdad** del add-on. Al publicar una release `vX.Y.Z` en GitHub, el workflow
`.github/workflows/publish.yml` genera la ayuda, construye el paquete, lo sube a
[PyPI](https://pypi.org/project/orange-gualbe-green/) con
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/) y adjunta los ficheros a la release. Se niega si la
etiqueta no coincide con la versión de `pyproject.toml`.
