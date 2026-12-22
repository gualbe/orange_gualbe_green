# Propuesta de catálogo para la base de conocimiento

Aprobada por el usuario el 15-12-2026; lo que se quitó después está en «Descartados al ver el
contenido». Lo que sigue es la propuesta tal como se presentó. Fecha de los metadatos: 15-12-2026. **No se ha descargado ningún
conjunto**: todo sale de las fichas de OpenML, PMLB y UCI y de las cabeceras de sus ficheros.

## Resumen

| | Clasificación | Regresión | Total |
|---|---:|---:|---:|
| Conjuntos | {{nc}} | {{nr}} | **{{n}}** |
| Familias | {{fc}} | {{fr}} | |
| Horas de CPU | {{cpuc}} | {{cpur}} | **{{cpu}}** |

- **Descarga:** unos {{mb}} MB ({{est}} conjuntos no declaran su tamaño y está estimado, «≈»).
- **Cálculo en este Mac** (M4 Max): unas **{{reloj}} horas de reloj** con {{trab}} procesos a la vez (entre 2 y 6);
  {{medidas}} mediciones.
- **Huella estimada:** {{kwh}} kWh y {{co2}} g de CO₂e (6,5 W por núcleo, electricidad de España en
  2025, 154 g/kWh). Es una estimación, no una medida.

Comparación con la base del TFG: 1000 conjuntos, pero solo 226 familias en clasificación, 121
objetivos de regresión con 10 valores distintos o menos, y hasta 128 copias de una misma familia.

## Criterios

1. **Un fenómeno, una familia.** Se elige un conjunto por familia. Unas pocas familias llevan
   varios porque aportan tamaños o atributos distintos: van marcadas con ⧉ y, al validar, todos
   sus conjuntos caen en el mismo pliegue. Son: {{marcadas}}.
2. **Objetivo válido.** Uno solo, declarado por la fuente y con sentido para predecir. En
   regresión, con más de 10 valores distintos (cuando la ficha no lo dice, se comprobará al
   descargar).
3. **Licencia que permita usarlos**, según declara la fuente (véanse las dudas).
4. **Tamaños variados:** de 150 filas a 1,1 millones, y de 2 a 3000 atributos. De cada conjunto se
   miden como mucho 50.000 filas, elegidas siempre igual.
5. **Preferencia por lo ya revisado:** primero las colecciones de OpenML (CC18, CTR23 y AutoML
   Benchmark), después PMLB y UCI, y al final el resto de OpenML, revisado uno a uno por nombre,
   tamaño y objetivo.
6. **Pocos sintéticos**, y ninguna ampliación artificial de un conjunto real.
7. **Ficheros de 200 MB como mucho.**

## Totales

### Por tamaño

{{tamanos}}

### Por dominio

{{dominios}}

### Por origen

{{origen}}

### Otros rasgos

{{rasgos}}

## De dónde salen: el embudo

| Paso | OpenML | PMLB | UCI | Total |
|---|---:|---:|---:|---:|
| Fichas activas | 7.218 | 450 | 208 | 7.876 |
| Sin tarea que se pueda deducir | 2.124 | 0 | 16 | 2.140 |
| Menos de 150 filas | 1.131 | 56 | 20 | 1.207 |
| Más de 3000 atributos | 109 | 0 | 0 | 109 |
| Más de 1,1 millones de filas | 82 | 0 | 1 | 83 |
| Una clase con menos de 5 filas, fuera de las colecciones | 76 | 0 | 0 | 76 |
| Menos de 2 atributos | 52 | 4 | 0 | 56 |
| Más de 100 clases | 38 | 0 | 0 | 38 |
| Más de 60 millones de celdas | 32 | 0 | 0 | 32 |
| **Quedan** | **3.574** | **390** | **171** | **4.135** |

Esos 4.135 son 1.344 familias, y 1.034 tienen licencia abierta y un objetivo claro. De ellas se han
elegido a mano las de esta propuesta.

## Descartados, con su motivo

| Qué | Motivo |
|---|---|
| FOREX (192), QSAR-TID (509), BNG (167), Friedman (174, queda 1), Feynman (118, queda 1), Strogatz (14, queda 1), ataques de temporización (78) y de relleno (9, queda 1) | Cientos de variantes de un mismo fenómeno o generador |
| Copias «seed_N» de OpenML y TabClustPFN | Muestras de conjuntos que ya están |
| Versiones «binarizadas» de conjuntos de regresión (abalone, pol, elevators, wind…) | Objetivo inventado cortando por la media |
| ESL, ERA, LEV, SWD, wine-quality y solar-flare como regresión | El objetivo tiene 10 valores o menos |
| Boston Housing | Incluye un atributo racial; scikit-learn lo retiró por ese motivo |
| flchain, support (OpenML) | El objetivo es un tiempo de supervivencia censurado |
| Facebook Metrics (UCI) | El objetivo es la suma de otras columnas |
| mu284, visualizing_soil, seattlecrime6 | El objetivo es un identificador o no se puede predecir con esos atributos |
| Contaminantes en crema de avellana como regresión (5) | El objetivo es binario; queda uno, como clasificación |
| Higgs de 1 millón de filas (504 MB), Yolanda (394 MB), Santander (315 MB), hls4ml (252 MB) | Pasan de 200 MB. De Higgs queda la versión de 98.050 filas |
| Home Credit, Give Me Some Credit, Rossmann | Datos de concursos subidos por particulares, fuera de las colecciones revisadas |
| Licencias NC o ND, «Kaggle», «ver la fuente» o sin licencia | No consta que se puedan usar libremente |
| MNIST, Kuzushiji-MNIST, CIFAR y otras imágenes en píxeles | Queda Fashion-MNIST y pocas más: no son el uso habitual en Orange |
| Guillermo, Riccardo, Robert (AutoML Benchmark) | Más de 4000 atributos |
| Simulaciones de vivienda, lucha libre, sorteos y otras subidas recientes de 2026 | Generados o sin procedencia clara |

## Descartados al ver el contenido

Tras aprobarse la propuesta se descargaron los 399 y se miró su contenido (15-12-2026). Quedan 387:
262 de clasificación y 125 de regresión. No había conjuntos iguales ni casi iguales.

| Conjunto | Motivo |
|---|---|
| cardiotocography | Los atributos incluyen indicadores de la propia clase |
| Autism Screening Adult | La columna «result» decide la clase |
| clean1 | El nombre de la molécula identifica la clase |
| irish | «Educational_level» contiene el objetivo (98,8 % con esa sola columna) |
| national-longitudinal-survey | El objetivo es «income96» cortado |
| law-school-admission | El objetivo es «ugpa» cortado |
| Brazilian_houses | El objetivo es la suma exacta de otras columnas |
| SGEMM | Tres repeticiones de la misma medida entre los atributos |
| synchronous_machine | El objetivo es una columna más una constante |
| COMET | El objetivo solo tiene 2 valores |
| Long | El objetivo solo tiene 2 valores |
| open_payments | Sin los textos libres quedan 2 atributos |

## Cómo se han estimado las horas

1. Se han medido {{muestras}} parejas conjunto × algoritmo con el propio motor, sobre
   {{conjuntos_t}} conjuntos: 139 del TFG que ya estaban en el ordenador (uno por familia) y 16
   sintéticos grandes (hasta 50.000 filas, 2000 columnas y 100 clases), que el TFG no tenía.
2. Para cada algoritmo se ha ajustado el tiempo de CPU como una potencia de las filas, las columnas
   codificadas y las clases. Dejando fuera cada conjunto, el error típico es un factor {{factor}}.
3. Se aplica a cada conjunto con el protocolo previsto: validación cruzada de 5 pliegues (repetida
   3 veces con menos de 500 filas y 2 con menos de 1500), 50.000 filas como mucho y 10 minutos por
   algoritmo. Si tras un pliegue se ve que no va a terminar, se corta: se esperan {{cortes}} cortes.
4. Se suman 1,5 s por proceso. Comparado con lo que de verdad se gastó en los conjuntos medidos, el
   cálculo acierta en los normales (2,2 horas previstas, 2,0 reales) y se queda corto en los de más
   de un millón de celdas: a esos se les aplica la corrección observada, 1,7.
5. Se reparte entre {{trab}} núcleos con el aprovechamiento que se midió, el 63 %: al final siempre
   quedan unos pocos ajustes largos.

Donde más incertidumbre hay es en las categóricas: la ficha no dice cuántas categorías tienen, y se
suponen 5. El total puede variar de la mitad al doble. Lo medido se guarda al momento: se puede parar
y seguir otro día.

Los diez más caros:

{{caros}}

## Dudas para el usuario

1. **Licencias.** OpenML pone «Public» por defecto a lo que suben los usuarios, así que no siempre es
   una licencia de verdad. Los marcados con ⚑ vienen de concursos, con condiciones propias. El add-on
   no redistribuye datos: cada usuario los baja de la fuente y en la base solo van medidas y
   meta-características. ¿Se quedan, o se quitan los ⚑?
2. **PMLB** publica su colección con licencia MIT, pero cada conjunto conserva las condiciones de
   su origen.
3. **Tamaño.** Con la mitad de conjuntos se tardaría menos de la mitad, pero la recomendación
   mejora con más familias. Mi propuesta es medirlos todos.

Al descargar se comprobará lo que las fichas no dicen: valores distintos del objetivo, columnas
constantes y casi duplicados por contenido. Lo que no pase se quitará y constará con su motivo.

## Lista completa

⧉ familia con varios conjuntos · ⚑ procede de un concurso · ≈ tamaño estimado
{{listas}}
