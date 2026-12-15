# orange_gualbe_green — Green Computing

Recomendación de algoritmos de aprendizaje automático con meta-aprendizaje y medida de su tiempo, energía y CO₂, para Orange Data Mining Responde siempre en español de España. Esta carpeta es la de la
sesión de trabajo `green-mant`; la coordinadora del grupo vive en
`../orange-hub` y te manda las peticiones.

Antes de tocar widgets, ayuda o empaquetado lee
`../orange-hub/conocimiento/trampas-orange.md`.

## Identidad

- Distribución y namespace: `orange_gualbe_green` / `orangecontrib.orange_gualbe_green` (en PyPI
  normalizado como `orange-gualbe-green`).
- Categoría: «Green Computing», color `#7CB342`.
- Dependencias: `Orange3>=3.32.0`.
- Repo público https://github.com/gualbe/orange_gualbe_green (rama `main`, fuente de
  verdad) · PyPI https://pypi.org/project/orange-gualbe-green/
- Idioma de la ayuda: `en`.

## Decisiones fijadas por el usuario

(Apunta aquí cada decisión de diseño que tome el usuario.)

## Widgets

| Widget | Fichero / clase | Qué hace |
|---|---|---|
| Ejemplo | `owejemplo.py` / `OWEjemplo` | Widget de la plantilla: sustitúyelo por el primero real. |

## Pruebas

```bash
../orange-hub/scripts/probar.sh .            # humo + tests/test_*.py + ayuda + paquete
../orange-hub/scripts/probar.sh . --rapido   # solo humo y tests, en Orange.app
```

Cada `tests/test_*.py` es un script ejecutable con el Python de Orange que sale con
código distinto de 0 si algo falla.

## Ficheros comunes con los otros add-ons

Iguales en todos salvo el nombre del paquete: `.github/workflows/publish.yml`,
`.gitignore`, `LICENSE`, `doc/conf.py` (salvo idioma y estáticos), la estructura de
`pyproject.toml` y la cabecera de `widgets/__init__.py` (`WIDGET_HELP_PATH`). Si un
cambio toca uno de ellos, dilo en el informe a la coordinadora.

Licencia y autoría: cada `.py` nuevo lleva la cabecera SPDX y de copyright de los
demás; `NOTICE` (términos adicionales del art. 7 de la GPL-3) y `CITATION.cff` se
mantienen al día, y `NOTICE` recoge cualquier componente o código de terceros.
`../orange-hub/scripts/comparar.sh <ruta>` muestra cuánto difiere.

## Cierre obligatorio de cada mantenimiento

Skill `orange-release`. En resumen: pruebas en verde → `version` en
`pyproject.toml` (parche para correcciones, menor para funciones nuevas) →
sección `## X.Y.Z (AAAA-MM-DD)` en `CHANGELOG.md` → si cambia un widget, su ayuda y
el README → commit en `main` («Descripción (X.Y.Z)») →
`../orange-hub/scripts/publicar.sh .` (push, release `vX.Y.Z`, CI a PyPI e
instalación en Orange.app y Orange-Gualbe.app). Los cambios que solo afectan al
repo no necesitan versión nueva.

## Pendientes conocidos

- Sustituir el widget de ejemplo por los widgets reales.
