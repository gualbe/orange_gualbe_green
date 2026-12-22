# orange_gualbe_green — Green Computing

Recomendación de algoritmos de aprendizaje automático con meta-aprendizaje y medida de su tiempo, energía y CO₂, para Orange Data Mining Responde siempre en español de España. Esta carpeta es la de la
sesión de trabajo `green-mant`; la coordinadora del grupo vive en
`../orange-hub` y te manda las peticiones.

Antes de tocar widgets, ayuda o empaquetado lee
`../orange-hub/conocimiento/trampas-orange.md`.

**`PropuestaInicial/` es de solo lectura y no sale de aquí**: está en `.gitignore`, no se sube, no
entra en el sdist y no se copia su código ni sus datos. La memoria lleva datos personales y
`db.sqlite3`, usuarios reales. Sus conjuntos solo se usan en local para comprobar cosas.

## Identidad

- Distribución y namespace: `orange_gualbe_green` / `orangecontrib.orange_gualbe_green` (en PyPI
  normalizado como `orange-gualbe-green`).
- Categoría: «Green Computing», color `#7CB342`.
- Dependencias: `Orange3>=3.32.0`. Lo demás llega con Orange (numpy, scipy, scikit-learn,
  threadpoolctl, pandas, requests, pyyaml). `catboost` y `xgboost` son opcionales en el código
  (`Algorithm.requires`), y `psutil` también: sin él no hay límite de memoria. No se añaden
  dependencias sin permiso del usuario.
- Repo público https://github.com/gualbe/orange_gualbe_green (rama `main`, fuente de
  verdad) · PyPI https://pypi.org/project/orange-gualbe-green/ (aún no creados: fase 4).
- **Bilingüe EN/ES** con el patrón de pred y transfer: nombres de widgets, categoría y señales
  fijos en inglés; el resto, con `i18n.tr()`.
- Autor: Gualberto Asencio Cortés, con crédito al TFG de Antonio García Olivero en `NOTICE`,
  README y ayuda.

## Decisiones fijadas por el usuario

Petición 2026-12-15-green-alta (ficha en `../orange-hub/peticiones/`):

- «El objetivo no es replicar lo ya hecho, sino mejorarlo todo»: widgets «visuales, prácticas y
  usables, eficaces y eficientes (optimizado en tiempo de ejecución y en espacio ocupado en
  memoria)».
- Base de conocimiento nueva, «sólida, diversa, voluminosa y adecuada», con conjuntos propuestos
  por nosotros. Los conjuntos no se descargan hasta que el usuario apruebe el catálogo
  (`doc/catalogo-propuesto.md`).
- El usuario de Orange puede «descargar datasets de fuentes recomendadas conectadas para crear o
  ampliar nuevas bases de conocimiento y entrenar desde Orange modelos de recomendación mejores».
  «Habrá un listado gestionable de modelos de recomendación y versionado.»
- Widgets: Dataset Catalog, Knowledge Base, Recommendation Models, Meta-Features, Algorithm
  Recommender y Green Evaluation.
- Publicar (repo, PyPI, release, instalar en las apps) exige su permiso expreso.

## Fases

1. Motor sin interfaz, conectores y propuesta de catálogo (hecha y verificada).
2. Con el catálogo aprobado (15-12-2026): descarga, experimentos y modelo de fábrica (hecha el
   22-12-2026, desde cero y con el protocolo 2: los tiempos de la primera pasada estaban
   contaminados). Nada de `fabrica-contaminada-2026-12-15.greenkb` se usa.
3. Los seis widgets, ayuda y README en los dos idiomas.
4. Publicación de la 0.1.0.

## Arquitectura

`api.py` es lo público. `core/` no importa Qt:

| Módulo | Qué hace |
|---|---|
| `dataset.py` | `prepare`: de la tabla a lo que se mide. El mismo camino al crear la base y al recomendar. |
| `metafeatures.py` | `extract`: 5000 filas × 256 columnas como mucho. `SET_VERSION` sube si cambia el significado de alguna. |
| `learners.py`, `algorithms.py` | Learner de Orange, propios donde los suyos fallan, y el registro. Si cambian los parámetros de un algoritmo, sube su `version`. |
| `experiments.py`, `_worker.py`, `process.py`, `load.py` | Un proceso por conjunto × algoritmo, reanudable. Dos fases: tiempos (tranquilo) y calidad (en paralelo). |
| `metrics.py`, `speed.py`, `energy.py` | Calidad (mayor es mejor), velocidad del ordenador, energía y CO₂. |
| `knowledge.py` | Base en SQLite; importación validada fila a fila; `training_data`. |
| `recommender.py`, `validation.py` | Bosque → pesos → pérdida, riesgo, tiempo e intervalo; validación por familias. |
| `store.py` | Carpeta del add-on, modelos con versiones, `train`. |
| `similarity.py` | Huella, parecido y familias. |
| `sources/` | OpenML, PMLB, UCI, carpeta y tablas. `http.py` solo visita los servidores de `HOSTS`. |

Detalles que importan:

- **Procesos: siempre con `process.spawn`**, nunca `subprocess` directo. En macOS `subprocess`
  hace `fork`, y si otro hilo está dentro de BLAS se bloquean los dos para siempre.
- **Cuentas pequeñas con `threads.one_thread()`**: OpenBLAS pone 16 hilos a girar para matrices
  de nada (diez veces más CPU).
- Un fallo no es un 0: `quality` lleva NaN y `failed` lo marca. `refused` (límites) no es un fallo.
- **Tiempos y calidad se miden aparte** (tablas `timings` y `runs`). Tiempos: el primer pliegue,
  de 1 a 10 repeticiones (cuenta la menor), con un proceso por cada 6 núcleos rápidos. Medir con
  11 a la vez infla la CPU un 10 %, y más los ajustes largos (`assets/piloto_tiempos.py`). La
  fase de calidad no guarda tiempos y no decide cortes: usa los de la primera.
- `load.py` mide la CPU que gastan otros programas. En los Mac, solo en los núcleos de
  rendimiento: Spotlight y Fotos trabajan horas en los de eficiencia sin estorbar. Lo contaminado
  se repite hasta `Config.attempts` veces y, si no mejora, queda con `clean = 0`.
- Los tiempos se guardan en CPU junto con la velocidad medida antes y después (`speed`), y se
  comparan en segundos del ordenador de referencia (`speed.REFERENCE`, un M4 Max). La corrección
  es necesaria: quita el sesgo que deja la carga.
- Los tres algoritmos de `portfolio` no son los tres primeros del ranking, sino los que mejor se
  complementan.
- **Qué puede prometer el modelo de fábrica** (validación por familias, 5 particiones; pérdida de
  MCC o R² frente al mejor de cada conjunto; widget, ayuda y README deben decir esto y no más):
  clasificación, el primero 0,0302 frente a 0,0355 de «siempre xgboost» (mejora de 0,0013 a 0,0101)
  y el trío 0,0109 frente a 0,0136 (de 0,0007 a 0,0049): mejora clara pero pequeña. Regresión, 0,0232
  frente a 0,0244 de «siempre catboost» y 0,0083 frente a 0,0095: sin diferencia demostrada. En
  las dos, lo que se destaca es el trío: pierde alrededor de un tercio que el primero.
- En la validación, la referencia fija juega con las reglas del modelo: si los límites rechazaron
  su algoritmo en un conjunto, usa el siguiente. Antes pagaba la peor pérdida y nuestra ventaja en
  clasificación parecía casi el doble.
- El encogimiento hacia «siempre lo mismo» (`prior`) se elige con validación interna: con pocos
  conjuntos el modelo iguala la referencia en vez de empeorarla.
- Las referencias baratas (landmarkers) no se usan por defecto (`DEFAULT_LANDMARKS`): con la base
  de fábrica no mejoran nada claro. Se guardan siempre en la base.
- QDA se quitó del registro: falla en cuanto una clase tiene menos filas que columnas.
- La carpeta de datos es la de Orange **sin versión**: actualizar Orange no pierde nada.
- Importar: nada de pickle, y nunca se usa el archivo ajeno directamente. Cualquier campo nuevo
  de los formatos necesita su comprobación y su caso en `tests/test_almacen.py`.
- Los mensajes del motor son `LocalizedError`/`LocalizedMessage`; `tests/test_i18n.py` exige su
  traducción.

| Widget | Fichero / clase | Qué hace |
|---|---|---|
| Ejemplo | `owejemplo.py` / `OWEjemplo` | Widget de la plantilla: se quita en la fase 3. |

Base de fábrica: `assets/construir_base.py todo` (reanudable; `estado` dice por dónde va), y luego
`paquete`, que la copia con el modelo a `orangecontrib/orange_gualbe_green/factory/` (8 MB, 2,8
comprimidos). Si cambian el modelo o la validación: `modelo` y `paquete`, sin volver a medir. Si
cambian las meta-características o la `version` de un algoritmo, hay que volver a medir. Los
datos están en `~/Library/Caches/orange_gualbe_green`. Se lanza con `setopt NO_BG_NICE` (zsh baja
la prioridad de lo que va con `&`), `nohup` y `caffeinate -i`.

Catálogo: `assets/seleccion_catalogo.txt` (la selección, a mano) → `assets/generar_catalogo.py` →
`doc/catalogo-propuesto.md` y `.json`. `assets/tiempos_catalogo.json` es el modelo de tiempos.

## Pruebas

```bash
../orange-hub/scripts/probar.sh .            # humo + tests/test_*.py + ayuda + paquete
../orange-hub/scripts/probar.sh . --rapido   # solo humo y tests, en Orange.app
```

Cada `tests/test_*.py` es un script ejecutable con el Python de Orange que sale con
código distinto de 0 si algo falla. `probar.sh` los pasa solo en Orange.app: pásalos también con
el Python de Orange-Gualbe.app. `test_fuentes.py` bloquea la red; `test_metafeatures.py` y
`test_carga.py` miden tiempos y carga: pásalos sin nada más en marcha.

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

- Sustituir el widget de ejemplo por los widgets reales (fase 3).
