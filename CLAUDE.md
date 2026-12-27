# orange_gualbe_green — Green Computing

Recomendación de algoritmos de aprendizaje automático con meta-aprendizaje y medida de su tiempo, energía y CO₂, para Orange Data Mining. Responde siempre en español de España. Esta carpeta es la de la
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
  verdad) · PyPI https://pypi.org/project/orange-gualbe-green/
  · DOI general 10.5281/zenodo.25567384 (Zenodo archiva cada release).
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
- Publicar (repo, PyPI, release, instalar en las apps, activar GitHub Pages) exige su permiso
  expreso, versión a versión. Lo ha dado para la 0.1.0, la 0.1.1, la 0.1.2 y la 0.2.0
  (esta, con GitHub Pages).

## Fases

1. Motor sin interfaz, conectores y propuesta de catálogo (hecha y verificada).
2. Con el catálogo aprobado (15-12-2026): descarga, experimentos y modelo de fábrica (hecha el
   22-12-2026, desde cero y con el protocolo 2: los tiempos de la primera pasada estaban
   contaminados). Nada de `fabrica-contaminada-2026-12-15.greenkb` se usa.
3. Los seis widgets, ayuda y README en los dos idiomas (hecha el 23-12-2026 y probada por el
   usuario en el lienzo).
4. Publicación: 0.1.0, 0.1.1 y 0.1.2 (23-12-2026).
5. 0.2.0: ejemplos y manual web (publicada el 23-12-2026). GitHub Pages sirve `docs/` desde `main` en
   https://gualbe.github.io/orange_gualbe_green/ y lo actualiza con cada push.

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
| `evaluation.py` | `evaluate`: mide unos algoritmos con una tabla, como en las bases (Green Evaluation). |
| `flow.py` | Lo que viaja entre widgets: `DatasetSelection`, `KnowledgeRef`, `ModelInUse`, `Advice`. |
| `sources/` | Recomendados (`curated.py`), OpenML, PMLB, UCI, carpeta y tablas. `http.py` solo visita los servidores de `HOSTS`. |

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
  clasificación, el trío 0,0109 frente a 0,0136 (mejora de 0,0007 a 0,0049): clara pero pequeña. El
  primero, 0,0302 frente a 0,0355 de «siempre xgboost» (de 0,0013 a 0,0101): solo probable. Con la
  validación independiente de la coordinadora (`fabrica.py`) y 24 particiones, su límite inferior es
  0,0002, y de cada dos grupos de seis particiones uno incluye el cero; el del trío, 0,0011, siempre
  por encima. Por eso `Validation.first_is_clear` pide más margen al primero. Regresión, el trío
  0,0083 frente a 0,0095 y el primero 0,0232 frente a 0,0244 de «siempre catboost»: sin diferencia
  demostrada. En las dos, lo que se destaca es el trío: pierde alrededor de un tercio que el primero.
- En la validación, la referencia fija juega con las reglas del modelo: si los límites rechazaron
  su algoritmo en un conjunto, usa el siguiente. Antes pagaba la peor pérdida y nuestra ventaja en
  clasificación parecía casi el doble.
- El encogimiento hacia «siempre lo mismo» (`prior`) se elige con validación interna: con pocos
  conjuntos el modelo iguala la referencia en vez de empeorarla.
- Las referencias baratas (landmarkers) no se usan por defecto (`DEFAULT_LANDMARKS`): con la base
  de fábrica no mejoran nada claro. Se guardan siempre en la base.
- QDA se quitó del registro: falla en cuanto una clase tiene menos filas que columnas.
- La carpeta de datos es la de Orange **sin versión**: actualizar Orange no pierde nada.
- UCI da las fichas una a una: `entries(partial=…)` las enseña por lotes (`Source.by_batches`). Tras
  `PATIENCE` fichas sin respuesta no se insiste con el resto: `Listing.missing` dice cuántas faltan.
  A un servidor que no contesta se le pregunta `UNANSWERED` veces, y en otro hilo, para que parar o
  cerrar el widget sea inmediato.
- Importar: nada de pickle, y nunca se usa el archivo ajeno directamente. Cualquier campo nuevo
  de los formatos necesita su comprobación y su caso en `tests/test_almacen.py`.
- Los mensajes del motor son `LocalizedError`/`LocalizedMessage`; `tests/test_i18n.py` exige su
  traducción.

| Widget | Fichero / clase | Qué hace |
|---|---|---|
| Dataset Catalog | `owdatasetcatalog.py` / `OWDatasetCatalog` | Buscar, filtrar y descargar conjuntos. |
| Knowledge Base | `owknowledgebase.py` / `OWKnowledgeBase` | Gestionar las bases y medir los conjuntos conectados. |
| Recommendation Models | `owrecommendationmodels.py` / `OWRecommendationModels` | Entrenar, probar y versionar modelos. |
| Meta-Features | `owmetafeatures.py` / `OWMetaFeatures` | Describir un conjunto y situarlo entre los conocidos. |
| Algorithm Recommender | `owalgorithmrecommender.py` / `OWAlgorithmRecommender` | El trío, la tabla y el gráfico; sus tres Learner. |
| Green Evaluation | `owgreenevaluation.py` / `OWGreenEvaluation` | Entrenar, medir y estimar energía y CO₂. |

Lo común a los widgets:

- `_base.py` (`GreenWidget`: tareas, mensajes y controles traducidos), `_common.py` (formatos de
  números, tablas, gráficos y lo que se dice de un modelo), `_shared.py` (almacén, modelo en uso y
  los avisos `bus.models` y `bus.knowledge` entre widgets abiertos).
- `_concurrent.py` y `_i18n_qt.py` son los de pred y transfer.
- Ningún ajuste, atributo ni método propio puede llamarse como algo de QDialog (`metric`, `create` y
  `finished` lo son): con `create` tapado, el lienzo no podía abrir el widget. `test_workflow.py` lo
  vigila y, además, monta un workflow de verdad: crear el widget a mano no basta para probarlo.
- `completed()` no lanza otra tarea ni avisa a los demás directamente: con `self._later(...)`.
- Los recuadros se crean con `self.tbox`, que quita el margen nativo de macOS: sin eso se cortan
  las notas de varias líneas.
- Green Evaluation no admite Learner externos: no habría predicción con que comparar.

Ayuda: páginas `.rst` con contenedores `lang-en` y `lang-es`; capturas con
`assets/capturas_ayuda.py <en|es>` (con el Python de Orange) y esquema con `assets/esquema_flujo.py`.
Si cambia el aspecto de un widget, se repiten las capturas.

Manual de usuario (solo en español): PDF en `manual/` y web en `docs/` (GitHub Pages; no confundir con
`doc/`, la ayuda). Ninguno entra en el paquete ni se edita a mano. El Word del que salen se queda en el
equipo (`*.docx`, en `.gitignore`): no se sube ni se enlaza. En Orange se abre desde Help → Add-on User
Manuals (`_manuales.py`).
`manual/fuentes/generar.sh` rehace los tres con las capturas ya hechas (medio minuto) y pasa
`web/comprobar.py`; con `--capturas` repite antes los nueve ejercicios (unos 6 minutos, con el
ordenador tranquilo). Las capturas están en `~/Library/Caches/orange_gualbe_green/manual`.

- Los textos salen de `generar_manual.py` y `ejercicios_texto.py`; `maquetacion.py` los pone en Word y
  `manual_web.py`, en la web, que añade la ayuda en español (`doc/widgets/*.rst` y `doc/methods.rst`)
  y los ejemplos. **Si cambian la ayuda, los ejemplos o la versión, se rehace.**
- Las cifras de `ejercicios_texto.py` van a mano: si cambian un widget o el modelo, se contrastan con
  las que imprime `ejercicios.py`. Las de los ejercicios 2, 3 y 7 a 9 son de la 0.1.1 (el manual lo dice).
- `manual/fuentes/web/` es el generador común de los add-ons, copiado tal cual de
  `../orange_gualbe_fs`: no se cambia aquí; se pide a la sesión de fs y se vuelve a copiar.
- Ninguna captura puede enseñar rutas ni datos personales.

Ejemplos (Help → Example Workflows): `assets/generar_ejemplos.py`, con el Python de Orange.app
(3.40), los monta con los widgets y escribe `tutorials/*.ows`: nunca se editan a mano.
`tests/test_ejemplos.py` los abre, contrasta cada nota y pulsa sus botones;
`tests/comprobar_wheel_ejemplos.py X.whl` los abre desde el paquete.
`power_key` y `zone_key` van vacíos: Green Evaluation los rellena con el ordenador y el país de cada uno.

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
el Python de Orange-Gualbe.app. `test_fuentes.py` bloquea la red. `test_metafeatures.py` y
`test_carga.py` miden tiempos y carga: necesitan el Mac desocupado. Si fallan dentro de `probar.sh` con
otras sesiones trabajando, repítelos solos antes de buscar un error, y dilo en el informe.
`tests/_util.py` cambia la carpeta del almacén por una temporal: ninguna prueba toca las bases ni los modelos del usuario.

## Ficheros comunes con los otros add-ons

Iguales en todos salvo el nombre del paquete: `.github/workflows/publish.yml`,
`.gitignore`, `LICENSE`, `doc/conf.py` (salvo idioma y estáticos), la estructura de
`pyproject.toml`, la cabecera de `widgets/__init__.py` (`WIDGET_HELP_PATH`) y su `registra(NAME)`,
`_manuales.py`, `tests/test_manuales.py`, `assets/cabecera.py`, `assets/ejemplos_lienzo.py`,
`tests/comprobar_wheel_ejemplos.py` y `manual/fuentes/web/`. Si un cambio toca uno de ellos, dilo en el
informe a la coordinadora.

El README (el mismo en GitHub y PyPI) y la ficha de `pyproject.toml` siguen
`../orange-hub/conocimiento/presentacion.md`, y `probar.sh` lo comprueba. Cómo se construye y se publica va
en `DESARROLLO.md`. Si cambia la `description`, se rehace el banner con `assets/cabecera.py`.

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

- Ninguno.
