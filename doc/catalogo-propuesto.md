# Propuesta de catálogo para la base de conocimiento

Aprobada por el usuario el 15-12-2026; lo que se quitó después está en «Descartados al ver el
contenido». Lo que sigue es la propuesta tal como se presentó. Fecha de los metadatos: 15-12-2026. **No se ha descargado ningún
conjunto**: todo sale de las fichas de OpenML, PMLB y UCI y de las cabeceras de sus ficheros.

## Resumen

| | Clasificación | Regresión | Total |
|---|---:|---:|---:|
| Conjuntos | 269 | 130 | **399** |
| Familias | 260 | 125 | |
| Horas de CPU | 16,6 | 6,3 | **22,9** |

- **Descarga:** unos 3.620 MB (63 conjuntos no declaran su tamaño y está estimado, «≈»).
- **Cálculo en este Mac** (M4 Max): unas **3,3 horas de reloj** con 11 procesos a la vez (entre 2 y 6);
  5.057 mediciones.
- **Huella estimada:** 0,15 kWh y 23 g de CO₂e (6,5 W por núcleo, electricidad de España en
  2025, 154 g/kWh). Es una estimación, no una medida.

Comparación con la base del TFG: 1000 conjuntos, pero solo 226 familias en clasificación, 121
objetivos de regresión con 10 valores distintos o menos, y hasta 128 copias de una misma familia.

## Criterios

1. **Un fenómeno, una familia.** Se elige un conjunto por familia. Unas pocas familias llevan
   varios porque aportan tamaños o atributos distintos: van marcadas con ⧉ y, al validar, todos
   sus conjuntos caen en el mismo pliegue. Son: breast-cancer-wisconsin (3), thyroid (3), boolean (2), heart-disease (2), mushroom (2), phishing (2), ring-twonorm (2), air-oslo (2), automobile (2), cps-wages (2), topo-yprop (2), weather-turkey (2).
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

| Filas | Clasificación | Regresión | Total |
|---|---:|---:|---:|
| 150 a 499 | 54 | 29 | 83 |
| 500 a 1.999 | 64 | 28 | 92 |
| 2.000 a 9.999 | 66 | 22 | 88 |
| 10.000 a 49.999 | 41 | 33 | 74 |
| 50.000 o más | 44 | 18 | 62 |

### Por dominio

| Dominio | Clasificación | Regresión | Total |
|---|---:|---:|---:|
| Medicina y salud | 54 | 6 | 60 |
| Biología y química | 28 | 13 | 41 |
| Finanzas y empresa | 31 | 27 | 58 |
| Sociedad, educación y deporte | 26 | 13 | 39 |
| Ingeniería e industria | 25 | 27 | 52 |
| Informática y seguridad | 22 | 14 | 36 |
| Imagen | 21 | 0 | 21 |
| Texto, voz y sensores | 16 | 0 | 16 |
| Juegos y lógica | 12 | 0 | 12 |
| Física, Tierra y medio ambiente | 11 | 17 | 28 |
| Transporte | 4 | 4 | 8 |
| Sintéticos o anónimos | 19 | 9 | 28 |

### Por origen

| Origen | Conjuntos |
|---|---:|
| OpenML, fuera de las colecciones | 138 |
| Colección revisada de OpenML | 132 |
| PMLB | 67 |
| UCI | 62 |

### Otros rasgos

| Rasgo | Clasificación | Regresión | Total |
|---|---:|---:|---:|
| Con atributos categóricos | 137 | 54 | 191 |
| Con valores desconocidos, según la fuente | 50 | 23 | 73 |
| Más de 100 atributos | 38 | 14 | 52 |
| Más de 2 clases | 98 | 0 | 98 |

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

1. Se han medido 1.912 parejas conjunto × algoritmo con el propio motor, sobre
   155 conjuntos: 139 del TFG que ya estaban en el ordenador (uno por familia) y 16
   sintéticos grandes (hasta 50.000 filas, 2000 columnas y 100 clases), que el TFG no tenía.
2. Para cada algoritmo se ha ajustado el tiempo de CPU como una potencia de las filas, las columnas
   codificadas y las clases. Dejando fuera cada conjunto, el error típico es un factor 1,4.
3. Se aplica a cada conjunto con el protocolo previsto: validación cruzada de 5 pliegues (repetida
   3 veces con menos de 500 filas y 2 con menos de 1500), 50.000 filas como mucho y 10 minutos por
   algoritmo. Si tras un pliegue se ve que no va a terminar, se corta: se esperan 11 cortes.
4. Se suman 1,5 s por proceso. Comparado con lo que de verdad se gastó en los conjuntos medidos, el
   cálculo acierta en los normales (2,2 horas previstas, 2,0 reales) y se queda corto en los de más
   de un millón de celdas: a esos se les aplica la corrección observada, 1,7.
5. Se reparte entre 11 núcleos con el aprovechamiento que se midió, el 63 %: al final siempre
   quedan unos pocos ajustes largos.

Donde más incertidumbre hay es en las categóricas: la ficha no dice cuántas categorías tienen, y se
suponen 5. El total puede variar de la mitad al doble. Lo medido se guarda al momento: se puede parar
y seguir otro día.

Los diez más caros:

| Conjunto | Filas | Atributos | Horas de CPU |
|---|---:|---:|---:|
| Fashion-MNIST | 70.000 | 784 | 0,98 |
| helena | 65.196 | 27 | 0,65 |
| internet_usage | 10.108 | 71 | 0,65 |
| Allstate_Claims_Severity | 188.318 | 130 | 0,62 |
| kddcup | 494.020 | 41 | 0,59 |
| relative_location_of_ct | 53.500 | 384 | 0,57 |
| dilbert | 10.000 | 2.000 | 0,55 |
| isolet | 7.797 | 617 | 0,55 |
| ujiindoorloc_latitude | 21.048 | 525 | 0,55 |
| KDD98 | 82.318 | 477 | 0,53 |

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

### Clasificación (269)

**Medicina y salud** (54)

| Conjunto | Fuente | Filas | Atributos | Clases | MB | Licencia | Familia |
|---|---|---:|---:|---:|---:|---|---|
| [AIDS Clinical Trials Group Study 175](https://archive.ics.uci.edu/dataset/890/aids+clinical+trials+group+study+175) | UCI | 2.139 | 23 | ? | ≈0,3 | CC BY 4.0 | aids-trial |
| [arrhythmia](https://www.openml.org/d/1017) | OpenML | 452 | 279 | 2 | 0,4 | Public | arrhythmia |
| [Autism Screening Adult](https://archive.ics.uci.edu/dataset/426/autism+screening+adult) | UCI | 704 | 20 | ? | ≈0,1 | CC BY 4.0 | autism |
| [backache](https://epistasislab.github.io/pmlb/profile/backache.html) | PMLB | 180 | 32 | 2 | <0,1 | MIT (PMLB) | backache |
| [biomed](https://epistasislab.github.io/pmlb/profile/biomed.html) | PMLB | 209 | 8 | 2 | <0,1 | MIT (PMLB) | biomed |
| [blood-transfusion-service-center](https://www.openml.org/d/1464) | OpenML | 748 | 4 | 2 | <0,1 | Public | blood-transfusion |
| [breast_cancer](https://epistasislab.github.io/pmlb/profile/breast_cancer.html) | PMLB | 286 | 9 | 2 | <0,1 | MIT (PMLB) | breast-cancer-ljubljana |
| [Breast Cancer Wisconsin (Prognostic)](https://archive.ics.uci.edu/dataset/16/breast+cancer+wisconsin+prognostic) | UCI | 198 | 33 | ? | ≈<0,1 | CC BY 4.0 | breast-cancer-wisconsin ⧉ |
| [breast-w](https://www.openml.org/d/15) | OpenML | 699 | 9 | 2 | <0,1 | Public | breast-cancer-wisconsin ⧉ |
| [wdbc](https://www.openml.org/d/1510) | OpenML | 569 | 30 | 2 | 0,1 | Public | breast-cancer-wisconsin ⧉ |
| [cardiotocography](https://www.openml.org/d/1466) | OpenML | 2.126 | 35 | 10 | 0,2 | Public | cardiotocography |
| [Cirrhosis Patient Survival Prediction](https://archive.ics.uci.edu/dataset/878/cirrhosis+patient+survival+prediction+dataset-1) | UCI | 418 | 17 | ? | ≈<0,1 | CC BY 4.0 | cirrhosis |
| [cmc](https://www.openml.org/d/23) | OpenML | 1.473 | 9 | 3 | <0,1 | Public | contraceptive |
| [DARWIN](https://archive.ics.uci.edu/dataset/732/darwin) | UCI | 174 | 451 | ? | ≈0,4 | CC BY 4.0 | darwin-alzheimer |
| [dermatology](https://epistasislab.github.io/pmlb/profile/dermatology.html) | PMLB | 366 | 34 | 6 | <0,1 | MIT (PMLB) | dermatology |
| [Early Stage Diabetes Risk Prediction](https://archive.ics.uci.edu/dataset/529/early+stage+diabetes+risk+prediction+dataset) | UCI | 520 | 16 | ? | ≈<0,1 | CC BY 4.0 | diabetes-early |
| [Diabetes130US](https://www.openml.org/d/4541) | OpenML | 101.766 | 49 | 3 | 26,6 | Public | diabetes-hospitals |
| [CDC Diabetes Health Indicators](https://archive.ics.uci.edu/dataset/891/cdc+diabetes+health+indicators) | UCI | 253.680 | 21 | ? | ≈27,9 | CC BY 4.0 | diabetes-indicators |
| [analcatdata_dmft](https://www.openml.org/d/469) | OpenML | 797 | 4 | 6 | <0,1 | Public | dmft |
| [eeg-eye-state](https://www.openml.org/d/1471) | OpenML | 14.980 | 14 | 2 | 1,7 | Public | eeg-eye-state |
| [Glioma Grading Clinical and Mutation Features](https://archive.ics.uci.edu/dataset/759/glioma+grading+clinical+and+mutation+features+dataset) | UCI | 839 | 23 | ? | ≈0,1 | CC BY 4.0 | glioma |
| [haberman](https://epistasislab.github.io/pmlb/profile/haberman.html) | PMLB | 306 | 3 | 2 | <0,1 | MIT (PMLB) | haberman |
| [HCV data](https://archive.ics.uci.edu/dataset/571/hcv+data) | UCI | 615 | 12 | ? | ≈<0,1 | CC BY 4.0 | hcv |
| [Hepatitis C Virus (HCV) for Egyptian patients](https://archive.ics.uci.edu/dataset/503/hepatitis+c+virus+hcv+for+egyptian+patients) | UCI | 1.385 | 28 | ? | ≈0,2 | CC BY 4.0 | hcv-egypt |
| [National Poll on Healthy Aging (NPHA)](https://archive.ics.uci.edu/dataset/936/national+poll+on+healthy+aging+(npha)) | UCI | 714 | 14 | ? | ≈0,1 | CC BY 4.0 | healthy-aging |
| [heart_disease_cleveland](https://epistasislab.github.io/pmlb/profile/heart_disease_cleveland.html) | PMLB | 303 | 13 | 2 | <0,1 | MIT (PMLB) | heart-disease ⧉ |
| [heart_disease_hungarian](https://epistasislab.github.io/pmlb/profile/heart_disease_hungarian.html) | PMLB | 294 | 13 | 2 | <0,1 | MIT (PMLB) | heart-disease ⧉ |
| [Heart Failure Clinical Records](https://archive.ics.uci.edu/dataset/519/heart+failure+clinical+records) | UCI | 299 | 12 | ? | ≈<0,1 | CC BY 4.0 | heart-failure |
| [hepatitis](https://epistasislab.github.io/pmlb/profile/hepatitis.html) | PMLB | 155 | 19 | 2 | <0,1 | MIT (PMLB) | hepatitis |
| [horse_colic_surgery](https://epistasislab.github.io/pmlb/profile/horse_colic_surgery.html) | PMLB | 368 | 20 | 2 | <0,1 | MIT (PMLB) | horse-colic |
| [ilpd](https://www.openml.org/d/1480) | OpenML | 583 | 10 | 2 | <0,1 | Public | indian-liver |
| [Chronic Kidney Disease](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease) | UCI | 400 | 24 | ? | ≈0,1 | CC BY 4.0 | kidney-disease |
| [Mammographic Mass](https://archive.ics.uci.edu/dataset/161/mammographic+mass) | UCI | 961 | 5 | ? | ≈<0,1 | CC BY 4.0 | mammographic-mass |
| [mammography](https://www.openml.org/d/310) | OpenML | 11.183 | 6 | 2 | 0,8 | Public | mammography |
| [Maternal Health Risk](https://archive.ics.uci.edu/dataset/863/maternal+health+risk) | UCI | 1.013 | 6 | ? | ≈<0,1 | CC BY 4.0 | maternal-health |
| [MIC](https://www.openml.org/d/45648) | OpenML | 1.649 | 104 | 2 | 0,7 | Public | myocardial |
| [National Health and Nutrition Health Survey 2013-2014 (NHANE](https://archive.ics.uci.edu/dataset/887/national+health+and+nutrition+health+survey+2013-2014+(nhanes)+age+prediction+subset) | UCI | 6.287 | 7 | ? | ≈0,3 | CC BY 4.0 | nhanes |
| [Estimation of Obesity Levels Based On Eating Habits and Phys](https://archive.ics.uci.edu/dataset/544/estimation+of+obesity+levels+based+on+eating+habits+and+physical+condition) | UCI | 2.111 | 16 | ? | ≈0,2 | CC BY 4.0 | obesity |
| [Parkinsons](https://archive.ics.uci.edu/dataset/174/parkinsons) | UCI | 197 | 22 | ? | ≈<0,1 | CC BY 4.0 | parkinsons |
| [diabetes](https://www.openml.org/d/37) | OpenML | 768 | 8 | 2 | <0,1 | Public | pima-diabetes |
| [PostPartum_Depression](https://www.openml.org/d/46758) | OpenML | 1.503 | 10 | 2 | 0,1 | Kaggle, CC0: Public Domain | postpartum |
| [Primary Tumor](https://archive.ics.uci.edu/dataset/83/primary+tumor) | UCI | 339 | 17 | ? | ≈<0,1 | CC BY 4.0 | primary-tumor |
| [Diabetic Retinopathy Debrecen](https://archive.ics.uci.edu/dataset/329/diabetic+retinopathy+debrecen) | UCI | 1.151 | 19 | ? | ≈0,1 | CC BY 4.0 | retinopathy |
| [saheart](https://epistasislab.github.io/pmlb/profile/saheart.html) | PMLB | 462 | 9 | 2 | <0,1 | MIT (PMLB) | saheart |
| [schizo](https://epistasislab.github.io/pmlb/profile/schizo.html) | PMLB | 340 | 14 | 3 | <0,1 | MIT (PMLB) | schizo |
| [Sepsis Survival Minimal Clinical Records](https://archive.ics.uci.edu/dataset/827/sepsis+survival+minimal+clinical+records) | UCI | 110.341 | 3 | ? | ≈2,2 | CC BY 4.0 | sepsis |
| [sleep](https://epistasislab.github.io/pmlb/profile/sleep.html) | PMLB | 105.908 | 13 | 5 | 0,9 | MIT (PMLB) | sleep-stages |
| [spectf](https://epistasislab.github.io/pmlb/profile/spectf.html) | PMLB | 349 | 44 | 2 | <0,1 | MIT (PMLB) | spect-heart |
| [Thoracic Surgery Data](https://archive.ics.uci.edu/dataset/277/thoracic+surgery+data) | UCI | 470 | 16 | ? | ≈<0,1 | CC BY 4.0 | thoracic-surgery |
| [ann_thyroid](https://epistasislab.github.io/pmlb/profile/ann_thyroid.html) | PMLB | 7.200 | 21 | 3 | 0,1 | MIT (PMLB) | thyroid ⧉ |
| [new_thyroid](https://epistasislab.github.io/pmlb/profile/new_thyroid.html) | PMLB | 215 | 5 | 3 | <0,1 | MIT (PMLB) | thyroid ⧉ |
| [sick](https://www.openml.org/d/38) | OpenML | 3.772 | 29 | 2 | 0,3 | Public | thyroid ⧉ |
| [Differentiated Thyroid Cancer Recurrence](https://archive.ics.uci.edu/dataset/915/differentiated+thyroid+cancer+recurrence) | UCI | 383 | 16 | ? | ≈<0,1 | CC BY 4.0 | thyroid-recurrence |
| [Vertebral Column](https://archive.ics.uci.edu/dataset/212/vertebral+column) | UCI | 310 | 6 | ? | ≈<0,1 | CC BY 4.0 | vertebral-column |

**Biología y química** (28)

| Conjunto | Fuente | Filas | Atributos | Clases | MB | Licencia | Familia |
|---|---|---:|---:|---:|---:|---|---|
| [Bioresponse](https://www.openml.org/d/4134) | OpenML | 3.751 | 1.776 | 2 | 30,2 | Public ⚑ | bioresponse |
| [codrna](https://www.openml.org/d/351) | OpenML | 488.565 | 8 | 2 | 50,1 | Public | codrna |
| [prnn_crabs](https://epistasislab.github.io/pmlb/profile/prnn_crabs.html) | PMLB | 200 | 7 | 2 | <0,1 | MIT (PMLB) | crabs |
| [Dry Bean](https://archive.ics.uci.edu/dataset/602/dry+bean+dataset) | UCI | 13.611 | 16 | ? | ≈1,2 | CC BY 4.0 | dry-bean |
| [ecoli](https://epistasislab.github.io/pmlb/profile/ecoli.html) | PMLB | 327 | 7 | 5 | <0,1 | MIT (PMLB) | ecoli |
| [eucalyptus](https://www.openml.org/d/188) | OpenML | 736 | 19 | 5 | 0,1 | Public | eucalyptus |
| [Glass Identification](https://archive.ics.uci.edu/dataset/42/glass+identification) | UCI | 214 | 9 | ? | ≈<0,1 | CC BY 4.0 | glass |
| [hiva_agnostic](https://www.openml.org/d/1039) | OpenML | 4.229 | 1.617 | 2 | 13,7 | Public | hiva |
| [iris](https://epistasislab.github.io/pmlb/profile/iris.html) | PMLB | 150 | 4 | 3 | <0,1 | MIT (PMLB) | iris |
| [leaf](https://www.openml.org/d/1482) | OpenML | 340 | 15 | 30 | <0,1 | Public | leaf |
| [MiceProtein](https://www.openml.org/d/40966) | OpenML | 1.080 | 81 | 8 | 1,0 | Public | mice-protein |
| [micro-mass](https://www.openml.org/d/1515) | OpenML | 571 | 1.300 | 20 | 2,1 | Public | micro-mass |
| [Secondary Mushroom](https://archive.ics.uci.edu/dataset/848/secondary+mushroom+dataset) | UCI | 61.068 | 20 | ? | ≈6,4 | CC BY 4.0 | mushroom ⧉ |
| [mushroom](https://www.openml.org/d/24) | OpenML | 8.124 | 22 | 2 | 0,8 | Public | mushroom ⧉ |
| [clean1](https://epistasislab.github.io/pmlb/profile/clean1.html) | PMLB | 476 | 168 | 2 | 0,1 | MIT (PMLB) | musk |
| [penguins](https://epistasislab.github.io/pmlb/profile/penguins.html) | PMLB | 344 | 7 | 3 | <0,1 | MIT (PMLB) | penguins |
| [one-hundred-plants-margin](https://www.openml.org/d/1491) | OpenML | 1.600 | 64 | 100 | 0,7 | Public | plant-species |
| [Pumpkin_Seeds](https://www.openml.org/d/46951) | OpenML | 2.500 | 12 | 2 | 0,3 | Public | pumpkin-seeds |
| [qsar-biodeg](https://www.openml.org/d/1494) | OpenML | 1.055 | 41 | 2 | 0,2 | Public | qsar-biodegradation |
| [Raisin](https://archive.ics.uci.edu/dataset/850/raisin) | UCI | 900 | 7 | ? | ≈<0,1 | CC BY 4.0 | raisin |
| [Rice (Cammeo and Osmancik)](https://archive.ics.uci.edu/dataset/545/rice+cammeo+and+osmancik) | UCI | 3.810 | 7 | ? | ≈0,2 | CC BY 4.0 | rice |
| [seeds](https://www.openml.org/d/1499) | OpenML | 210 | 7 | 3 | <0,1 | Public | seeds |
| [soybean](https://www.openml.org/d/42) | OpenML | 683 | 35 | 19 | 0,2 | Public | soybean |
| [splice](https://www.openml.org/d/46) | OpenML | 3.190 | 60 | 3 | 0,5 | Public | splice |
| [Toxicity](https://archive.ics.uci.edu/dataset/728/toxicity-2) | UCI | 171 | 1.203 | ? | ≈1,0 | CC BY 4.0 | toxicity |
| [wine_recognition](https://epistasislab.github.io/pmlb/profile/wine_recognition.html) | PMLB | 178 | 13 | 3 | <0,1 | MIT (PMLB) | wine-cultivars |
| [wine-quality-white](https://www.openml.org/d/40498) | OpenML | 4.898 | 11 | 7 | 0,3 | Public | wine-quality |
| [yeast](https://www.openml.org/d/181) | OpenML | 1.484 | 8 | 10 | 0,1 | Public | yeast |

**Finanzas y empresa** (31)

| Conjunto | Fuente | Filas | Atributos | Clases | MB | Licencia | Familia |
|---|---|---:|---:|---:|---:|---|---|
| [customer_satisfaction_in_airline](https://www.openml.org/d/46920) | OpenML | 129.880 | 21 | 2 | 12,5 | CC0: Public Domain | airline-satisfaction |
| [bank-marketing](https://www.openml.org/d/1461) | OpenML | 45.211 | 16 | 2 | 3,7 | Public | bank-marketing |
| [Polish Companies Bankruptcy](https://archive.ics.uci.edu/dataset/365/polish+companies+bankruptcy+data) | UCI | 10.503 | 65 | ? | ≈3,5 | CC BY 4.0 | bankruptcy-poland |
| [Taiwanese Bankruptcy Prediction](https://archive.ics.uci.edu/dataset/572/taiwanese+bankruptcy+prediction) | UCI | 6.819 | 95 | ? | ≈3,3 | CC BY 4.0 | bankruptcy-taiwan |
| [Bank_Customer_Churn](https://www.openml.org/d/46911) | OpenML | 10.000 | 10 | 2 | 0,5 | Public | churn-bank |
| [Iranian Churn](https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset) | UCI | 3.150 | 13 | ? | ≈0,2 | CC BY 4.0 | churn-iran |
| [Click_prediction_small](https://www.openml.org/d/42733) | OpenML | 39.948 | 11 | 2 | 4,2 | Public | click-prediction |
| [coil2000](https://epistasislab.github.io/pmlb/profile/coil2000.html) | PMLB | 9.822 | 85 | 2 | 0,2 | MIT (PMLB) | coil2000 |
| [In-Vehicle Coupon Recommendation](https://archive.ics.uci.edu/dataset/603/in+vehicle+coupon+recommendation) | UCI | 12.684 | 25 | ? | ≈1,6 | CC BY 4.0 | coupon |
| [credit-approval](https://www.openml.org/d/29) | OpenML | 690 | 15 | 2 | <0,1 | Public | credit-approval |
| [credit_card_clients_default](https://www.openml.org/d/46919) | OpenML | 30.000 | 23 | 2 | 2,7 | CC BY 4.0 | credit-default-taiwan |
| [creditcard](https://www.openml.org/d/1597) | OpenML | 284.807 | 30 | 2 | 150,8 | Public | creditcard-fraud |
| [dresses-sales](https://www.openml.org/d/23381) | OpenML | 500 | 12 | 2 | <0,1 | Public | dresses-sales |
| [credit-g](https://www.openml.org/d/31) | OpenML | 1.000 | 20 | 2 | 0,2 | Public | german-credit |
| [heloc](https://www.openml.org/d/46932) | OpenML | 10.459 | 23 | 2 | 0,7 | Public ⚑ | heloc |
| [HR_Analytics_Job_Change_of_Data_Scientists](https://www.openml.org/d/46935) | OpenML | 19.158 | 12 | 2 | 2,0 | CC0: Public Domain | hr-analytics |
| [ibm-employee-attrition](https://www.openml.org/d/43893) | OpenML | 1.470 | 34 | 2 | 0,3 | Open Database License (ODbL) | ibm-attrition |
| [KDD98](https://www.openml.org/d/42343) | OpenML | 82.318 | 477 | 2 | 112,2 | Public ⚑ | kdd98 |
| [KDDCup09_appetency](https://www.openml.org/d/1111) | OpenML | 50.000 | 230 | 2 | 34,9 | Public ⚑ | kddcup09 |
| [kick](https://www.openml.org/d/41162) | OpenML | 72.983 | 32 | 2 | 16,1 | CC0 ⚑ | kick |
| [Marketing_Campaign](https://www.openml.org/d/46940) | OpenML | 2.240 | 25 | 2 | 0,2 | Public | marketing-campaign |
| [marketing-income](https://www.openml.org/d/47588) | OpenML | 8.993 | 13 | 9 | 0,4 | Public | marketing-income |
| [Mobile_Price](https://www.openml.org/d/46944) | OpenML | 2.000 | 20 | 4 | 0,1 | Public | mobile-price |
| [numerai28.6](https://www.openml.org/d/23517) | OpenML | 96.320 | 21 | 2 | 36,6 | Public | numerai |
| [Online Shoppers Purchasing Intention Dataset](https://archive.ics.uci.edu/dataset/468/online+shoppers+purchasing+intention+dataset) | UCI | 12.330 | 17 | ? | ≈1,1 | CC BY 4.0 | online-shoppers |
| [open_payments](https://www.openml.org/d/42738) | OpenML | 73.558 | 5 | 2 | 8,8 | Public Domain (CC0) | open-payments |
| [porto-seguro](https://www.openml.org/d/42742) | OpenML | 595.212 | 57 | 2 | 124,9 | Public ⚑ | porto-seguro |
| [E-CommereShippingData](https://www.openml.org/d/46924) | OpenML | 10.999 | 10 | 2 | 0,4 | Public Domain | shipping |
| [telco-customer-churn](https://www.openml.org/d/42178) | OpenML | 7.043 | 19 | 2 | 1,0 | Public | telco-churn |
| [churn](https://www.openml.org/d/40701) | OpenML | 5.000 | 20 | 2 | 0,4 | public | telecom-churn |
| [Wholesale customers](https://archive.ics.uci.edu/dataset/292/wholesale+customers) | UCI | 440 | 7 | ? | ≈<0,1 | CC BY 4.0 | wholesale |

**Sociedad, educación y deporte** (26)

| Conjunto | Fuente | Filas | Atributos | Clases | MB | Licencia | Familia |
|---|---|---:|---:|---:|---:|---|---|
| [baseball](https://www.openml.org/d/185) | OpenML | 1.340 | 16 | 3 | 0,1 | Public | baseball |
| [braziltourism](https://www.openml.org/d/957) | OpenML | 412 | 8 | 2 | <0,1 | Public | brazil-tourism |
| [calendarDOW](https://epistasislab.github.io/pmlb/profile/calendarDOW.html) | PMLB | 399 | 32 | 5 | <0,1 | MIT (PMLB) | calendar |
| [adult](https://www.openml.org/d/1590) | OpenML | 48.842 | 14 | 2 | 6,0 | Public | census-income |
| [compas-two-years](https://www.openml.org/d/45039) | OpenML | 4.966 | 11 | 2 | 0,1 | Public | compas |
| [congressional_voting_records](https://epistasislab.github.io/pmlb/profile/congressional_voting_records.html) | PMLB | 435 | 16 | 2 | <0,1 | MIT (PMLB) | congress-votes |
| [Student Performance on an Entrance Examination](https://archive.ics.uci.edu/dataset/582/student+performance+on+an+entrance+examination) | UCI | 666 | 11 | ? | ≈<0,1 | CC BY 4.0 | entrance-exam |
| [football-player-position](https://www.openml.org/d/46764) | OpenML | 3.611 | 11 | 4 | 0,4 | CC0 | football-position |
| [profb](https://www.openml.org/d/470) | OpenML | 672 | 9 | 2 | <0,1 | Public | football-profb |
| [analcatdata_germangss](https://epistasislab.github.io/pmlb/profile/analcatdata_germangss.html) | PMLB | 400 | 5 | 4 | <0,1 | MIT (PMLB) | german-survey |
| [hayes_roth](https://epistasislab.github.io/pmlb/profile/hayes_roth.html) | PMLB | 160 | 4 | 3 | <0,1 | MIT (PMLB) | hayes-roth |
| [internet_usage](https://www.openml.org/d/372) | OpenML | 10.108 | 71 | 46 | 2,8 | Public | internet-usage |
| [ipums_la_99-small](https://www.openml.org/d/378) | OpenML | 8.844 | 60 | 7 | 3,9 | Public | ipums |
| [irish](https://www.openml.org/d/451) | OpenML | 500 | 5 | 2 | <0,1 | Public | irish-education |
| [law-school-admission-bianry](https://www.openml.org/d/43890) | OpenML | 20.800 | 11 | 2 | 1,1 | Public | law-school |
| [analcatdata_lawsuit](https://epistasislab.github.io/pmlb/profile/analcatdata_lawsuit.html) | PMLB | 264 | 4 | 2 | <0,1 | MIT (PMLB) | lawsuit |
| [national-longitudinal-survey-binary](https://www.openml.org/d/43892) | OpenML | 4.908 | 16 | 2 | 0,4 | Public | longitudinal-survey |
| [Midwest_Survey_nominal](https://www.openml.org/d/42532) | OpenML | 2.778 | 27 | 10 | 0,5 | Public | midwest-survey |
| [nursery](https://epistasislab.github.io/pmlb/profile/nursery.html) | PMLB | 12.958 | 8 | 4 | <0,1 | MIT (PMLB) | nursery |
| [okcupid-stem](https://www.openml.org/d/42734) | OpenML | 50.789 | 19 | 3 | 13,3 | Public | okcupid |
| [PopularKids](https://www.openml.org/d/1100) | OpenML | 478 | 10 | 3 | <0,1 | Public | popular-kids |
| [SpeedDating](https://www.openml.org/d/40536) | OpenML | 8.378 | 120 | 2 | 5,0 | Public | speed-dating |
| [Predict Students' Dropout and Academic Success](https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success) | UCI | 4.424 | 36 | ? | ≈0,8 | CC BY 4.0 | student-dropout |
| [tae](https://epistasislab.github.io/pmlb/profile/tae.html) | PMLB | 151 | 5 | 3 | <0,1 | MIT (PMLB) | teaching-assistant |
| [titanic](https://epistasislab.github.io/pmlb/profile/titanic.html) | PMLB | 2.207 | 8 | 2 | <0,1 | MIT (PMLB) | titanic |
| [User Knowledge Modeling](https://archive.ics.uci.edu/dataset/257/user+knowledge+modeling) | UCI | 403 | 5 | ? | ≈<0,1 | CC BY 4.0 | user-knowledge |

**Ingeniería e industria** (25)

| Conjunto | Fuente | Filas | Atributos | Clases | MB | Licencia | Familia |
|---|---|---:|---:|---:|---:|---|---|
| [Annealing](https://archive.ics.uci.edu/dataset/3/annealing) | UCI | 798 | 38 | ? | ≈0,2 | CC BY 4.0 | anneal |
| [APSFailure](https://www.openml.org/d/41138) | OpenML | 76.000 | 170 | 2 | 78,4 | CC0 | aps-failure |
| [car](https://www.openml.org/d/40975) | OpenML | 1.728 | 6 | 4 | 0,1 | Public | car-evaluation |
| [synthetic_control](https://www.openml.org/d/377) | OpenML | 600 | 60 | 6 | 0,3 | Public | control-charts |
| [cylinder-bands](https://www.openml.org/d/6332) | OpenML | 540 | 39 | 2 | 0,1 | Public | cylinder-bands |
| [electricity](https://www.openml.org/d/151) | OpenML | 45.312 | 8 | 2 | 3,1 | Public | electricity-nsw |
| [gas-drift](https://www.openml.org/d/1476) | OpenML | 13.910 | 128 | 6 | 17,3 | Public | gas-drift |
| [hazelnut-spread-contaminant-detection](https://www.openml.org/d/46930) | OpenML | 2.400 | 30 | 2 | 0,7 | CC BY-SA | hazelnut-microwave |
| [ionosphere](https://epistasislab.github.io/pmlb/profile/ionosphere.html) | PMLB | 351 | 34 | 2 | <0,1 | MIT (PMLB) | ionosphere |
| [Land Mines](https://archive.ics.uci.edu/dataset/763/land+mines-1) | UCI | 338 | 3 | ? | ≈<0,1 | CC BY 4.0 | land-mines |
| [Occupancy Detection](https://archive.ics.uci.edu/dataset/357/occupancy+detection) | UCI | 20.560 | 6 | ? | ≈0,7 | CC BY 4.0 | occupancy |
| [oil_spill](https://www.openml.org/d/311) | OpenML | 937 | 49 | 2 | 0,2 | Public | oil-spill |
| [ozone-level-8hr](https://www.openml.org/d/1487) | OpenML | 2.534 | 72 | 2 | 0,9 | Public | ozone-level |
| [page_blocks](https://epistasislab.github.io/pmlb/profile/page_blocks.html) | PMLB | 5.473 | 10 | 5 | 0,1 | MIT (PMLB) | page-blocks |
| [rl](https://www.openml.org/d/41160) | OpenML | 31.406 | 22 | 2 | 9,7 | Public | rl-control |
| [robot-failures-lp5](https://www.openml.org/d/1520) | OpenML | 164 | 90 | 5 | <0,1 | Public | robot-failures |
| [Room Occupancy Estimation](https://archive.ics.uci.edu/dataset/864/room+occupancy+estimation) | UCI | 10.129 | 18 | ? | ≈1,0 | CC BY 4.0 | room-occupancy |
| [shuttle](https://www.openml.org/d/40685) | OpenML | 58.000 | 9 | 7 | 1,5 | public | shuttle |
| [sonar](https://epistasislab.github.io/pmlb/profile/sonar.html) | PMLB | 208 | 60 | 2 | <0,1 | MIT (PMLB) | sonar |
| [Steel Industry Energy Consumption](https://archive.ics.uci.edu/dataset/851/steel+industry+energy+consumption) | UCI | 35.040 | 9 | ? | ≈1,8 | CC BY 4.0 | steel-energy |
| [steel-plates-fault](https://www.openml.org/d/40982) | OpenML | 1.941 | 27 | 7 | 0,3 | Public | steel-faults |
| [tamilnadu-electricity](https://www.openml.org/d/40985) | OpenML | 45.781 | 3 | 20 | 1,2 | Public | tamilnadu-electricity |
| [tokyo1](https://epistasislab.github.io/pmlb/profile/tokyo1.html) | PMLB | 959 | 44 | 2 | 0,1 | MIT (PMLB) | tokyo-performance |
| [wall-robot-navigation](https://www.openml.org/d/1497) | OpenML | 5.456 | 24 | 4 | 0,7 | Public | wall-robot |
| [water-treatment](https://www.openml.org/d/940) | OpenML | 527 | 36 | 2 | 0,1 | Public | water-treatment |

**Informática y seguridad** (22)

| Conjunto | Fuente | Filas | Atributos | Clases | MB | Licencia | Familia |
|---|---|---:|---:|---:|---:|---|---|
| [Amazon_employee_access](https://www.openml.org/d/4135) | OpenML | 32.769 | 9 | 2 | 2,1 | Public ⚑ | amazon-access |
| [ASP-POTASSCO-classification](https://www.openml.org/d/41705) | OpenML | 1.294 | 142 | 11 | 0,9 | Public | asp-potassco |
| [BitcoinHeist_Ransomware](https://www.openml.org/d/45037) | OpenML | 24.780 | 7 | 2 | 0,9 | Public | bitcoinheist |
| [CPMP-2015-classification](https://www.openml.org/d/41701) | OpenML | 527 | 26 | 4 | 0,1 | Public | cpmp |
| [internet_firewall](https://www.openml.org/d/46936) | OpenML | 65.532 | 11 | 4 | 2,8 | CC BY 4.0 | firewall |
| [Internet-Advertisements](https://www.openml.org/d/40978) | OpenML | 3.279 | 1.558 | 2 | 20,5 | Public | internet-ads |
| [jEdit_4.0_4.2](https://www.openml.org/d/1073) | OpenML | 274 | 8 | 2 | <0,1 | Public | jedit-defects |
| [meta](https://www.openml.org/d/757) | OpenML | 528 | 21 | 2 | 0,1 | Public | meta-learning |
| [mozilla4](https://www.openml.org/d/1046) | OpenML | 15.545 | 5 | 2 | 0,4 | Public | mozilla-defects |
| [pc4](https://www.openml.org/d/1049) | OpenML | 1.458 | 37 | 2 | 0,2 | Public | nasa-defects |
| [NATICUSdroid (Android Permissions)](https://archive.ics.uci.edu/dataset/722/naticusdroid+android+permissions+dataset) | UCI | 29.333 | 86 | ? | ≈12,8 | CC BY 4.0 | naticusdroid |
| [kddcup](https://epistasislab.github.io/pmlb/profile/kddcup.html) | PMLB | 494.020 | 41 | 23 | 1,8 | MIT (PMLB) | network-intrusion |
| [nomao](https://www.openml.org/d/1486) | OpenML | 34.465 | 118 | 2 | 20,2 | Public | nomao |
| [padding-attack-dataset-DamnVulnerableOpenSSL-2023-04-28](https://www.openml.org/d/45914) | OpenML | 219.920 | 94 | 11 | 81,6 | Open Database License (ODbL) | padding-attack |
| [PhishingWebsites](https://www.openml.org/d/4534) | OpenML | 11.055 | 30 | 2 | 0,8 | Public | phishing ⧉ |
| [Website Phishing](https://archive.ics.uci.edu/dataset/379/website+phishing) | UCI | 1.353 | 9 | ? | ≈0,1 | CC BY 4.0 | phishing ⧉ |
| [PhiUSIIL Phishing URL (Website)](https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset) | UCI | 235.795 | 54 | ? | ≈64,8 | CC BY 4.0 | phishing-phiusiil |
| [PizzaCutter1](https://www.openml.org/d/1443) | OpenML | 661 | 37 | 2 | 0,1 | Public | pizzacutter |
| [RT-IoT2022](https://archive.ics.uci.edu/dataset/942/rt-iot2022) | UCI | 123.117 | 83 | ? | ≈51,7 | CC BY 4.0 | rt-iot |
| [spambase](https://www.openml.org/d/44) | OpenML | 4.601 | 57 | 2 | 0,7 | Public | spambase |
| [first-order-theorem-proving](https://www.openml.org/d/1475) | OpenML | 6.118 | 51 | 6 | 2,7 | Public | theorem-proving |
| [TuningSVMs](https://www.openml.org/d/41976) | OpenML | 156 | 80 | 2 | 0,1 | CC0 | tuning-svms |

**Imagen** (21)

| Conjunto | Fuente | Filas | Atributos | Clases | MB | Licencia | Familia |
|---|---|---:|---:|---:|---:|---|---|
| [artificial-characters](https://www.openml.org/d/1459) | OpenML | 10.218 | 7 | 10 | 0,3 | Public | artificial-characters |
| [banknote-authentication](https://www.openml.org/d/1462) | OpenML | 1.372 | 4 | 2 | <0,1 | Public | banknote |
| [optdigits](https://www.openml.org/d/28) | OpenML | 5.620 | 64 | 10 | 0,8 | Public | digits-optical |
| [pendigits](https://www.openml.org/d/32) | OpenML | 10.992 | 16 | 10 | 0,7 | Public | digits-pen |
| [Fashion-MNIST](https://www.openml.org/d/40996) | OpenML | 70.000 | 784 | 10 | 155,2 | Public | fashion-mnist |
| [hill-valley](https://www.openml.org/d/1479) | OpenML | 1.212 | 100 | 2 | 0,8 | Public | hill-valley |
| [Indian_pines](https://www.openml.org/d/41972) | OpenML | 9.144 | 220 | 8 | 10,1 | CC0 | indian-pines |
| [satimage](https://www.openml.org/d/182) | OpenML | 6.430 | 36 | 6 | 2,2 | Public | landsat-satellite |
| [letter](https://www.openml.org/d/6) | OpenML | 20.000 | 16 | 26 | 0,7 | Public | letter |
| [movement_libras](https://epistasislab.github.io/pmlb/profile/movement_libras.html) | PMLB | 360 | 90 | 15 | 0,1 | MIT (PMLB) | libras |
| [mfeat-factors](https://www.openml.org/d/12) | OpenML | 2.000 | 216 | 10 | 1,5 | Public | mfeat |
| [gina](https://www.openml.org/d/41158) | OpenML | 3.153 | 970 | 2 | 7,8 | Public | mnist |
| [scene](https://www.openml.org/d/312) | OpenML | 2.407 | 299 | 2 | 6,2 | Public | scene |
| [segment](https://www.openml.org/d/40984) | OpenML | 2.310 | 19 | 7 | 0,3 | Public | segment |
| [semeion](https://www.openml.org/d/1501) | OpenML | 1.593 | 256 | 10 | 0,8 | Public | semeion |
| [Skin Segmentation](https://archive.ics.uci.edu/dataset/229/skin+segmentation) | UCI | 245.057 | 3 | ? | ≈4,9 | CC BY 4.0 | skin-segmentation |
| [texture](https://www.openml.org/d/40499) | OpenML | 5.500 | 40 | 11 | 1,5 | Public | texture |
| [USPS](https://www.openml.org/d/41082) | OpenML | 9.298 | 256 | 10 | 21,5 | CC0 | usps |
| [vehicle](https://www.openml.org/d/54) | OpenML | 846 | 18 | 4 | 0,1 | Public | vehicle |
| [volcanoes-a1](https://www.openml.org/d/1527) | OpenML | 3.252 | 3 | 5 | 0,1 | Public | volcanoes |
| [wilt](https://www.openml.org/d/40983) | OpenML | 4.839 | 5 | 2 | 0,3 | Public | wilt |

**Texto, voz y sensores** (16)

| Conjunto | Fuente | Filas | Atributos | Clases | MB | Licencia | Familia |
|---|---|---:|---:|---:|---:|---|---|
| [ldpa](https://www.openml.org/d/1483) | OpenML | 164.860 | 7 | 11 | 6,2 | Public | activity-ldpa |
| [analcatdata_authorship](https://www.openml.org/d/458) | OpenML | 841 | 70 | 4 | 0,1 | Public | authorship |
| [cnae-9](https://www.openml.org/d/1468) | OpenML | 1.080 | 856 | 9 | 1,9 | Public | cnae-9 |
| [eye_movements](https://www.openml.org/d/1044) | OpenML | 10.936 | 27 | 3 | 1,4 | Public | eye-movements |
| [fbis.wc](https://www.openml.org/d/389) | OpenML | 2.463 | 2.000 | 17 | 2,5 | Public | fbis |
| [GesturePhaseSegmentationProcessed](https://www.openml.org/d/4538) | OpenML | 9.873 | 32 | 5 | 3,5 | Public | gesture-phase |
| [har](https://www.openml.org/d/1478) | OpenML | 10.299 | 561 | 6 | 55,4 | Public | har-smartphone |
| [isolet](https://www.openml.org/d/300) | OpenML | 7.797 | 617 | 26 | 31,5 | Public | isolet |
| [JapaneseVowels](https://www.openml.org/d/375) | OpenML | 9.961 | 14 | 9 | 1,2 | Public | japanese-vowels |
| [phoneme](https://www.openml.org/d/1489) | OpenML | 5.404 | 5 | 2 | 0,3 | Public | phoneme |
| [Run_or_walk_information](https://www.openml.org/d/40922) | OpenML | 88.588 | 6 | 2 | 4,3 | Public | run-or-walk |
| [vehicle_sensIT](https://www.openml.org/d/357) | OpenML | 98.528 | 100 | 2 | 143,1 | Public | sensit-vehicle |
| [Speech](https://www.openml.org/d/40910) | OpenML | 3.686 | 400 | 2 | 12,1 | Public | speech-accent |
| [spoken-arabic-digit](https://www.openml.org/d/1503) | OpenML | 263.256 | 14 | 10 | 29,3 | Public | spoken-arabic |
| [vowel](https://www.openml.org/d/307) | OpenML | 990 | 12 | 11 | 0,1 | Public | vowel |
| [walking-activity](https://www.openml.org/d/1509) | OpenML | 149.332 | 4 | 22 | 4,8 | Public | walking-activity |

**Juegos y lógica** (12)

| Conjunto | Fuente | Filas | Atributos | Clases | MB | Licencia | Familia |
|---|---|---:|---:|---:|---:|---|---|
| [balance-scale](https://www.openml.org/d/11) | OpenML | 625 | 4 | 3 | <0,1 | Public | balance-scale |
| [parity5+5](https://epistasislab.github.io/pmlb/profile/parity5+5.html) | PMLB | 1.124 | 10 | 2 | <0,1 | MIT (PMLB) | boolean ⧉ |
| [xd6](https://epistasislab.github.io/pmlb/profile/xd6.html) | PMLB | 973 | 9 | 2 | <0,1 | MIT (PMLB) | boolean ⧉ |
| [connect-4](https://www.openml.org/d/40668) | OpenML | 67.557 | 42 | 3 | 5,8 | public | connect-4 |
| [Dota2 Games Results](https://archive.ics.uci.edu/dataset/367/dota2+games+results) | UCI | 102.944 | 115 | ? | ≈59,7 | CC BY 4.0 | dota2 |
| [jungle_chess_2pcs_raw_endgame_complete](https://www.openml.org/d/41027) | OpenML | 44.819 | 6 | 3 | 0,6 | Public | jungle-chess |
| [Klaverjas2018](https://www.openml.org/d/41228) | OpenML | 981.541 | 32 | 2 | 164,1 | Public | klaverjas |
| [kr-vs-kp](https://www.openml.org/d/3) | OpenML | 3.196 | 36 | 2 | 0,5 | Public | kr-vs-kp |
| [krkopt](https://epistasislab.github.io/pmlb/profile/krkopt.html) | PMLB | 28.056 | 6 | 18 | 0,1 | MIT (PMLB) | krkopt |
| [monks-problems-1](https://www.openml.org/d/333) | OpenML | 556 | 6 | 2 | <0,1 | Public | monks |
| [poker](https://epistasislab.github.io/pmlb/profile/poker.html) | PMLB | 1.025.010 | 10 | 10 | 6,0 | MIT (PMLB) | poker |
| [tic-tac-toe](https://www.openml.org/d/50) | OpenML | 958 | 9 | 2 | <0,1 | Public | tic-tac-toe |

**Física, Tierra y medio ambiente** (11)

| Conjunto | Fuente | Filas | Atributos | Clases | MB | Licencia | Familia |
|---|---|---:|---:|---:|---:|---|---|
| [Algerian Forest Fires](https://archive.ics.uci.edu/dataset/547/algerian+forest+fires+dataset) | UCI | 244 | 14 | ? | ≈<0,1 | CC BY 4.0 | algerian-fires |
| [climate-model-simulation-crashes](https://www.openml.org/d/40994) | OpenML | 540 | 20 | 2 | 0,2 | Public | climate-crashes |
| [covertype](https://www.openml.org/d/1596) | OpenML | 581.012 | 54 | 7 | 75,2 | Public | cover-type |
| [higgs](https://www.openml.org/d/23512) | OpenML | 98.050 | 28 | 2 | 45,4 | Public | higgs |
| [HTRU2](https://archive.ics.uci.edu/dataset/372/htru2) | UCI | 17.898 | 8 | ? | ≈0,8 | CC BY 4.0 | htru2 |
| [WMO-Hurricane-Survival-Dataset](https://www.openml.org/d/43607) | OpenML | 5.021 | 22 | 2 | 1,0 | CC0: Public Domain | hurricanes |
| [magic](https://epistasislab.github.io/pmlb/profile/magic.html) | PMLB | 19.020 | 10 | 2 | 0,7 | MIT (PMLB) | magic-telescope |
| [MiniBooNE](https://www.openml.org/d/41150) | OpenML | 130.064 | 50 | 2 | 72,7 | CC0 | miniboone |
| [planning-relax](https://www.openml.org/d/1490) | OpenML | 182 | 12 | 2 | <0,1 | Public | planning-relax |
| [SDSS17](https://www.openml.org/d/46955) | OpenML | 78.053 | 11 | 3 | 8,3 | Public Domain | sdss |
| [spectrometer](https://www.openml.org/d/954) | OpenML | 531 | 101 | 2 | 0,5 | Public | spectrometer |

**Transporte** (4)

| Conjunto | Fuente | Filas | Atributos | Clases | MB | Licencia | Familia |
|---|---|---:|---:|---:|---:|---|---|
| [airlines](https://www.openml.org/d/1169) | OpenML | 539.383 | 7 | 2 | 19,2 | Public | airlines |
| [fars](https://epistasislab.github.io/pmlb/profile/fars.html) | PMLB | 100.968 | 29 | 8 | 0,6 | MIT (PMLB) | fars |
| [flags](https://epistasislab.github.io/pmlb/profile/flags.html) | PMLB | 178 | 43 | 5 | <0,1 | MIT (PMLB) | flags |
| [Traffic_violations](https://www.openml.org/d/42345) | OpenML | 70.340 | 20 | 3 | 13,4 | Public Domain (CC0) | traffic-violations |

**Sintéticos o anónimos** (19)

| Conjunto | Fuente | Filas | Atributos | Clases | MB | Licencia | Familia |
|---|---|---:|---:|---:|---:|---|---|
| [albert](https://www.openml.org/d/41147) | OpenML | 425.240 | 78 | 2 | 172,8 | Public | albert |
| [banana](https://epistasislab.github.io/pmlb/profile/banana.html) | PMLB | 5.300 | 2 | 2 | <0,1 | MIT (PMLB) | banana |
| [christine](https://www.openml.org/d/41142) | OpenML | 5.418 | 1.636 | 2 | 32,9 | Public | christine |
| [cjs](https://www.openml.org/d/23380) | OpenML | 2.796 | 34 | 6 | 0,3 | Public | cjs-trees |
| [dilbert](https://www.openml.org/d/41163) | OpenML | 10.000 | 2.000 | 5 | 184,6 | Public | dilbert |
| [fabert](https://www.openml.org/d/41164) | OpenML | 8.237 | 800 | 7 | 13,7 | Public | fabert |
| [GAMETES_Epistasis_2_Way_1000atts_0.4H_EDM_1_EDM_1_1](https://epistasislab.github.io/pmlb/profile/GAMETES_Epistasis_2_Way_1000atts_0.4H_EDM_1_EDM_1_1.html) | PMLB | 1.600 | 1.000 | 2 | 0,4 | MIT (PMLB) | gametes |
| [helena](https://www.openml.org/d/41169) | OpenML | 65.196 | 27 | 100 | 15,3 | Public | helena |
| [jannis](https://www.openml.org/d/41168) | OpenML | 83.733 | 54 | 4 | 38,4 | Public | jannis |
| [jasmine](https://www.openml.org/d/41143) | OpenML | 2.984 | 144 | 2 | 1,8 | Public | jasmine |
| [LED-display-domain-7digit](https://www.openml.org/d/40496) | OpenML | 500 | 7 | 10 | <0,1 | Public | led |
| [madelon](https://www.openml.org/d/1485) | OpenML | 2.600 | 500 | 2 | 5,2 | Public | madelon |
| [microaggregation2](https://www.openml.org/d/41671) | OpenML | 20.000 | 20 | 5 | 1,9 | CC0 | microaggregation |
| [philippine](https://www.openml.org/d/41145) | OpenML | 5.832 | 308 | 2 | 14,2 | Public | philippine |
| [ring](https://epistasislab.github.io/pmlb/profile/ring.html) | PMLB | 7.400 | 20 | 2 | 0,3 | MIT (PMLB) | ring-twonorm ⧉ |
| [twonorm](https://epistasislab.github.io/pmlb/profile/twonorm.html) | PMLB | 7.400 | 20 | 2 | 0,4 | MIT (PMLB) | ring-twonorm ⧉ |
| [sylvine](https://www.openml.org/d/41146) | OpenML | 5.124 | 20 | 2 | 0,4 | Public | sylvine |
| [volkert](https://www.openml.org/d/41166) | OpenML | 58.310 | 180 | 10 | 68,2 | Public | volkert |
| [waveform-5000](https://www.openml.org/d/60) | OpenML | 5.000 | 40 | 3 | 1,1 | Public | waveform |


### Regresión (130)

**Medicina y salud** (6)

| Conjunto | Fuente | Filas | Atributos | MB | Licencia | Familia |
|---|---|---:|---:|---:|---|---|
| [556_analcatdata_apnea2](https://epistasislab.github.io/pmlb/profile/556_analcatdata_apnea2.html) | PMLB | 475 | 3 | <0,1 | MIT (PMLB) | apnea |
| [560_bodyfat](https://epistasislab.github.io/pmlb/profile/560_bodyfat.html) | PMLB | 252 | 14 | <0,1 | MIT (PMLB) | bodyfat |
| [breastTumor](https://www.openml.org/d/224) | OpenML | 286 | 9 | <0,1 | Public | breast-tumor |
| [Diabetes(scikit-learn)](https://www.openml.org/d/41514) | OpenML | 442 | 10 | 0,1 | BSD (from scikit-learn) | diabetes-lars |
| [Liver Disorders](https://archive.ics.uci.edu/dataset/60/liver+disorders) | UCI | 345 | 5 | ≈<0,1 | CC BY 4.0 | liver-disorders |
| [plasma_retinol](https://www.openml.org/d/511) | OpenML | 315 | 13 | <0,1 | Public | plasma-retinol |

**Biología y química** (13)

| Conjunto | Fuente | Filas | Atributos | MB | Licencia | Familia |
|---|---|---:|---:|---:|---|---|
| [abalone](https://www.openml.org/d/42726) | OpenML | 4.177 | 8 | 0,2 | Public | abalone |
| [fishcatch](https://www.openml.org/d/232) | OpenML | 158 | 7 | <0,1 | Public | fishcatch |
| [kegg_metabolic_directed](https://www.openml.org/d/46288) | OpenML | 53.413 | 22 | 8,2 | CC BY 4.0 | kegg |
| [LimeSoda_SSP.460_dataset](https://www.openml.org/d/47097) | OpenML | 460 | 832 | 3,9 | CC-BY-SA-4.0 | limesoda |
| [physiochemical_protein](https://www.openml.org/d/44963) | OpenML | 45.730 | 9 | 3,5 | CC BY 4.0 | physicochemical-protein |
| [qsar_aquatic_toxicity](https://www.openml.org/d/46295) | OpenML | 546 | 8 | <0,1 | CC BY 4.0 | qsar-aquatic-toxicity |
| [QSAR_fish_toxicity](https://www.openml.org/d/44970) | OpenML | 908 | 6 | <0,1 | CC BY 4.0 | qsar-fish-toxicity |
| [SoilHydroDB](https://www.openml.org/d/42333) | OpenML | 155.649 | 37 | 39,3 | CC_BY-SA | soilhydrodb |
| [Tallo](https://www.openml.org/d/45081) | OpenML | 307.014 | 20 | 81,5 | CC BY 4.0 | tallo-trees |
| [tecator](https://www.openml.org/d/505) | OpenML | 240 | 124 | 0,3 | Public | tecator |
| [topo_2_1](https://www.openml.org/d/422) | OpenML | 8.885 | 266 | 18,0 | Public | topo-yprop ⧉ |
| [yprop_4_1](https://www.openml.org/d/416) | OpenML | 8.885 | 251 | 6,1 | Public | topo-yprop ⧉ |
| [triazines](https://www.openml.org/d/206) | OpenML | 186 | 60 | 0,1 | Public | triazines |

**Finanzas y empresa** (27)

| Conjunto | Fuente | Filas | Atributos | MB | Licencia | Familia |
|---|---|---:|---:|---:|---|---|
| [Allstate_Claims_Severity](https://www.openml.org/d/42571) | OpenML | 188.318 | 130 | 78,1 | Public ⚑ | allstate |
| [auto_insurance_losses](https://epistasislab.github.io/pmlb/profile/auto_insurance_losses.html) | PMLB | 164 | 24 | <0,1 | MIT (PMLB) | automobile ⧉ |
| [auto_insurance_price](https://epistasislab.github.io/pmlb/profile/auto_insurance_price.html) | PMLB | 201 | 23 | <0,1 | MIT (PMLB) | automobile ⧉ |
| [avocado_sales](https://www.openml.org/d/43927) | OpenML | 18.249 | 13 | 1,8 | public | avocado |
| [bengaluru_real_estate_price](https://www.openml.org/d/46284) | OpenML | 13.320 | 7 | 1,0 | CC0: Public Domain | bengaluru-housing |
| [black_friday](https://www.openml.org/d/41540) | OpenML | 166.821 | 9 | 4,8 | GPL-1 ⚑ | black-friday |
| [Brazilian_houses](https://www.openml.org/d/42688) | OpenML | 10.692 | 12 | 0,7 | Public | brazilian-houses |
| [california_housing](https://www.openml.org/d/44977) | OpenML | 20.640 | 8 | 1,0 | Public | california-housing |
| [cars](https://www.openml.org/d/44994) | OpenML | 804 | 17 | <0,1 | Public | cars-kelley |
| [diamonds](https://www.openml.org/d/42225) | OpenML | 53.940 | 9 | 2,6 | public domain | diamonds |
| [employee_salaries](https://www.openml.org/d/42125) | OpenML | 9.228 | 12 | 1,6 | Public Domain (CC0) | employee-salaries |
| [Another-Dataset-on-used-Fiat-500-(1538-rows)](https://www.openml.org/d/43828) | OpenML | 1.538 | 7 | 0,1 | CC0: Public Domain | fiat-500 |
| [Productivity Prediction of Garment Employees](https://archive.ics.uci.edu/dataset/597/productivity+prediction+of+garment+employees) | UCI | 1.197 | 14 | ≈0,1 | CC BY 4.0 | garment-productivity |
| [health_insurance](https://www.openml.org/d/44993) | OpenML | 22.272 | 11 | 1,6 | GPL (>= 2) | health-insurance |
| [house_16H](https://www.openml.org/d/574) | OpenML | 22.784 | 16 | 4,4 | Public | house-census |
| [house_prices_nominal](https://www.openml.org/d/42563) | OpenML | 1.460 | 79 | 0,5 | Public ⚑ | house-prices-ames |
| [Job_Profitability](https://www.openml.org/d/44311) | OpenML | 14.480 | 29 | 2,3 | Public | job-profitability |
| [kings_county](https://www.openml.org/d/44989) | OpenML | 21.613 | 21 | 2,1 | CC 0: Public Domain | kings-county |
| [medical_charges_nominal](https://www.openml.org/d/42559) | OpenML | 163.065 | 11 | 30,4 | Public | medical-charges |
| [miami_housing](https://www.openml.org/d/44983) | OpenML | 13.932 | 15 | 1,8 | CC0: Public Domain | miami-housing |
| [munich-rent-index-1999](https://www.openml.org/d/46772) | OpenML | 3.082 | 8 | ≈0,1 | CC0: Public Domain | munich-rent |
| [Real Estate Valuation](https://archive.ics.uci.edu/dataset/477/real+estate+valuation+data+set) | UCI | 414 | 6 | ≈<0,1 | CC BY 4.0 | real-estate-taiwan |
| [Riga-real-estate-dataset](https://www.openml.org/d/43462) | OpenML | 4.689 | 12 | 0,5 | CC0: Public Domain | riga-housing |
| [stock](https://www.openml.org/d/223) | OpenML | 950 | 9 | 0,1 | Public | stock |
| [strikes](https://www.openml.org/d/549) | OpenML | 625 | 6 | <0,1 | Public | strikes |
| [treasury](https://www.openml.org/d/42367) | OpenML | 1.049 | 15 | 0,1 | CC0 | treasury |
| [WorkersCompensation](https://www.openml.org/d/42876) | OpenML | 100.000 | 13 | 12,6 | CC0 | workers-compensation |

**Sociedad, educación y deporte** (13)

| Conjunto | Fuente | Filas | Atributos | MB | Licencia | Familia |
|---|---|---:|---:|---:|---|---|
| [baseball-hitter](https://www.openml.org/d/525) | OpenML | 322 | 22 | <0,1 | Public | baseball-hitters |
| [colleges_usnews](https://www.openml.org/d/538) | OpenML | 1.302 | 32 | 0,2 | Public | colleges |
| [cps88wages](https://www.openml.org/d/44984) | OpenML | 28.155 | 6 | 1,1 | Public | cps-wages ⧉ |
| [cps_85_wages](https://www.openml.org/d/534) | OpenML | 534 | 10 | <0,1 | Public | cps-wages ⧉ |
| [fifa](https://www.openml.org/d/45012) | OpenML | 19.178 | 28 | 1,8 | CC0: Public Domain | fifa |
| [Moneyball](https://www.openml.org/d/41021) | OpenML | 1.232 | 14 | 0,1 | Public | moneyball |
| [OnlineNewsPopularity](https://www.openml.org/d/42724) | OpenML | 39.644 | 59 | 24,4 | Public | online-news |
| [socmob](https://www.openml.org/d/541) | OpenML | 1.156 | 5 | 0,1 | Public | socmob |
| [space_ga](https://www.openml.org/d/507) | OpenML | 3.107 | 6 | 0,5 | Public | space-ga |
| [Short_Track_Speed_Skating](https://www.openml.org/d/41022) | OpenML | 5.125 | 26 | 0,7 | Public | speed-skating |
| [student_performance_por](https://www.openml.org/d/44967) | OpenML | 649 | 30 | 0,1 | CC BY 4.0 | student-performance |
| [Buzzinsocialmedia_Twitter](https://www.openml.org/d/4549) | OpenML | 583.250 | 77 | 176,2 | Public | twitter-buzz |
| [us_crime](https://www.openml.org/d/42730) | OpenML | 1.994 | 126 | 1,1 | Public | us-crime |

**Ingeniería e industria** (27)

| Conjunto | Fuente | Filas | Atributos | MB | Licencia | Familia |
|---|---|---:|---:|---:|---|---|
| [Ailerons](https://www.openml.org/d/296) | OpenML | 13.750 | 40 | 3,7 | Public | ailerons |
| [airfoil_self_noise](https://www.openml.org/d/44957) | OpenML | 1.503 | 5 | 0,1 | CC BY 4.0 | airfoil |
| [Appliances Energy Prediction](https://archive.ics.uci.edu/dataset/374/appliances+energy+prediction) | UCI | 19.735 | 28 | ≈2,9 | CC BY 4.0 | appliances-energy |
| [Auto MPG](https://archive.ics.uci.edu/dataset/9/auto+mpg) | UCI | 398 | 7 | ≈<0,1 | CC BY 4.0 | auto-mpg |
| [concrete_compressive_strength](https://www.openml.org/d/44959) | OpenML | 1.030 | 8 | <0,1 | CC BY 4.0 | concrete |
| [debutanizer](https://www.openml.org/d/23516) | OpenML | 2.394 | 7 | 0,2 | Public | debutanizer |
| [electricity_prices_ICON](https://www.openml.org/d/1168) | OpenML | 38.014 | 16 | 4,0 | Public | electricity-prices-icon |
| [elevators](https://www.openml.org/d/216) | OpenML | 16.599 | 18 | 2,2 | Public | elevators |
| [energy_efficiency](https://www.openml.org/d/44960) | OpenML | 768 | 8 | <0,1 | CC BY 4.0 | energy-efficiency |
| [NewFuelCar](https://www.openml.org/d/41506) | OpenML | 36.203 | 17 | 3,4 | CC0 | fuel-consumption |
| [grid_stability](https://www.openml.org/d/44973) | OpenML | 10.000 | 12 | 2,4 | CC BY 4.0 | grid-stability |
| [french_load_consumption](https://www.openml.org/d/46340) | OpenML | 105.168 | 16 | 19,8 | Public | load-france |
| [Mercedes_Benz_Greener_Manufacturing](https://www.openml.org/d/42570) | OpenML | 4.209 | 376 | 3,2 | Public ⚑ | mercedes |
| [NASA_PHM2008](https://www.openml.org/d/42821) | OpenML | 45.918 | 21 | 13,4 | BSD (from scikit-learn) | nasa-phm2008 |
| [naval_propulsion_plant](https://www.openml.org/d/44969) | OpenML | 11.934 | 14 | 1,3 | CC BY 4.0 | naval-propulsion |
| [nikuradse_1](https://epistasislab.github.io/pmlb/profile/nikuradse_1.html) | PMLB | 362 | 2 | <0,1 | MIT (PMLB) | nikuradse |
| [Combined Cycle Power Plant](https://archive.ics.uci.edu/dataset/294/combined+cycle+power+plant) | UCI | 9.568 | 4 | ≈0,2 | CC BY 4.0 | power-plant |
| [pumadyn32nh](https://www.openml.org/d/44981) | OpenML | 8.192 | 32 | 2,9 | Public | puma |
| [residential_building](https://www.openml.org/d/42366) | OpenML | 372 | 108 | 0,2 | CC0 | residential-building |
| [sarcos](https://www.openml.org/d/44976) | OpenML | 48.933 | 21 | 13,0 | Public | sarcos |
| [Servo](https://archive.ics.uci.edu/dataset/87/servo) | UCI | 167 | 4 | ≈<0,1 | CC BY 4.0 | servo |
| [stock_fardamento02](https://www.openml.org/d/42545) | OpenML | 6.277 | 6 | 0,2 | CC0 | stock-fardamento |
| [sulfur](https://www.openml.org/d/23515) | OpenML | 10.081 | 6 | 0,6 | Public | sulfur |
| [superconductivity](https://www.openml.org/d/44964) | OpenML | 21.263 | 81 | 23,8 | CC BY 4.0 | superconductivity |
| [synchronous_machine](https://www.openml.org/d/44968) | OpenML | 557 | 4 | <0,1 | CC BY 4.0 | synchronous-machine |
| [wave_energy](https://www.openml.org/d/44975) | OpenML | 72.000 | 48 | 33,2 | CC BY 4.0 | wave-energy |
| [yacht_hydrodynamics](https://www.openml.org/d/42370) | OpenML | 308 | 6 | <0,1 | CC0 | yacht |

**Informática y seguridad** (14)

| Conjunto | Fuente | Filas | Atributos | MB | Licencia | Familia |
|---|---|---:|---:|---:|---|---|
| [ASP-POTASSCO-regression](https://www.openml.org/d/41704) | OpenML | 14.234 | 142 | 10,1 | Public | asp-potassco |
| [auction_verification](https://www.openml.org/d/44958) | OpenML | 2.043 | 7 | 0,1 | CC BY 4.0 | auction-verification |
| [CPMP-2015-regression](https://www.openml.org/d/41700) | OpenML | 2.108 | 26 | 0,4 | Public | cpmp |
| [cpu_activity](https://www.openml.org/d/44978) | OpenML | 8.192 | 21 | 0,7 | Public | cpu-act |
| [relative_location_of_ct](https://www.openml.org/d/46300) | OpenML | 53.500 | 384 | 108,1 | CC BY 4.0 | ct-slices |
| [fps_benchmark](https://www.openml.org/d/44992) | OpenML | 24.624 | 43 | 6,9 | CC BY | fps-benchmark |
| [230_machine_cpu](https://epistasislab.github.io/pmlb/profile/230_machine_cpu.html) | PMLB | 209 | 6 | <0,1 | MIT (PMLB) | machine-cpu |
| [meta](https://www.openml.org/d/566) | OpenML | 528 | 21 | 0,1 | Public | meta-learning |
| [MIP-2016-regression](https://www.openml.org/d/43071) | OpenML | 1.090 | 144 | 0,9 | Public | mip-2016 |
| [pol](https://www.openml.org/d/201) | OpenML | 15.000 | 48 | 1,7 | Public | pol |
| [SAT11-HAND-runtime-regression](https://www.openml.org/d/41980) | OpenML | 4.440 | 116 | 3,5 | Public | sat11 |
| [SGEMM_GPU_kernel_performance](https://www.openml.org/d/44069) | OpenML | 241.600 | 9 | 11,9 | CC BY 4.0 | sgemm-gpu |
| [ujiindoorloc_latitude](https://www.openml.org/d/46293) | OpenML | 21.048 | 525 | 66,7 | CC BY 4.0 | ujiindoor |
| [video_transcoding](https://www.openml.org/d/44974) | OpenML | 68.784 | 18 | 8,8 | CC BY 4.0 | video-transcoding |

**Física, Tierra y medio ambiente** (17)

| Conjunto | Fuente | Filas | Atributos | MB | Licencia | Familia |
|---|---|---:|---:|---:|---|---|
| [Beijing PM2.5](https://archive.ics.uci.edu/dataset/381/beijing+pm2+5+data) | UCI | 43.824 | 11 | ≈2,6 | CC BY 4.0 | air-beijing |
| [522_pm10](https://epistasislab.github.io/pmlb/profile/522_pm10.html) | PMLB | 500 | 7 | <0,1 | MIT (PMLB) | air-oslo ⧉ |
| [547_no2](https://epistasislab.github.io/pmlb/profile/547_no2.html) | PMLB | 500 | 7 | <0,1 | MIT (PMLB) | air-oslo ⧉ |
| [kdd_coil_1](https://www.openml.org/d/567) | OpenML | 316 | 11 | <0,1 | Public | algae-coil |
| [mauna-loa-atmospheric-co2](https://www.openml.org/d/41187) | OpenML | 2.225 | 6 | 0,1 | CC0 | co2-mauna-loa |
| [COMET_MC_SAMPLE](https://www.openml.org/d/23395) | OpenML | 89.640 | 5 | 3,4 | Public | comet |
| [kdd_el_nino-small](https://www.openml.org/d/563) | OpenML | 782 | 8 | <0,1 | Public | el-nino |
| [forest_fires](https://www.openml.org/d/44962) | OpenML | 517 | 12 | <0,1 | CC BY 4.0 | forest-fires |
| [690_visualizing_galaxy](https://epistasislab.github.io/pmlb/profile/690_visualizing_galaxy.html) | PMLB | 323 | 4 | <0,1 | MIT (PMLB) | galaxy |
| [712_chscase_geyser1](https://epistasislab.github.io/pmlb/profile/712_chscase_geyser1.html) | PMLB | 222 | 2 | <0,1 | MIT (PMLB) | geyser |
| [geographical_origin_of_music](https://www.openml.org/d/44965) | OpenML | 1.059 | 116 | 1,2 | CC BY 4.0 | music-origin |
| [666_rmftsa_ladata](https://epistasislab.github.io/pmlb/profile/666_rmftsa_ladata.html) | PMLB | 508 | 10 | <0,1 | MIT (PMLB) | pollution-los-angeles |
| [quake](https://www.openml.org/d/550) | OpenML | 2.178 | 3 | <0,1 | Public | quake |
| [rainfall_bangladesh](https://www.openml.org/d/41539) | OpenML | 16.755 | 3 | 0,4 | CC0 1.0 | rainfall-bangladesh |
| [weather_ankara](https://www.openml.org/d/42368) | OpenML | 321 | 9 | <0,1 | CC0 | weather-turkey ⧉ |
| [weather_izmir](https://www.openml.org/d/42369) | OpenML | 1.461 | 9 | 0,1 | CC0 | weather-turkey ⧉ |
| [503_wind](https://epistasislab.github.io/pmlb/profile/503_wind.html) | PMLB | 6.574 | 14 | 0,2 | MIT (PMLB) | wind-ireland |

**Transporte** (4)

| Conjunto | Fuente | Filas | Atributos | MB | Licencia | Familia |
|---|---|---:|---:|---:|---|---|
| [Airlines_DepDelay_1M](https://www.openml.org/d/45047) | OpenML | 1.000.000 | 5 | 45,0 | CC0 | airlines-delay |
| [Bike Sharing](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset) | UCI | 17.389 | 13 | ≈1,2 | CC BY 4.0 | bike-sharing |
| [Metro Interstate Traffic Volume](https://archive.ics.uci.edu/dataset/492/metro+interstate+traffic+volume) | UCI | 48.204 | 8 | ≈2,2 | CC BY 4.0 | interstate-traffic |
| [nyc-taxi-green-dec-2016](https://www.openml.org/d/42729) | OpenML | 581.835 | 18 | 34,9 | Public | taxi-nyc |

**Sintéticos o anónimos** (9)

| Conjunto | Fuente | Filas | Atributos | MB | Licencia | Familia |
|---|---|---:|---:|---:|---|---|
| [215_2dplanes](https://epistasislab.github.io/pmlb/profile/215_2dplanes.html) | PMLB | 40.768 | 10 | 0,6 | MIT (PMLB) | 2dplanes |
| [695_chatfield_4](https://epistasislab.github.io/pmlb/profile/695_chatfield_4.html) | PMLB | 235 | 12 | <0,1 | MIT (PMLB) | chatfield |
| [feynman_III_10_19](https://epistasislab.github.io/pmlb/profile/feynman_III_10_19.html) | PMLB | 100.000 | 4 | 4,4 | MIT (PMLB) | feynman |
| [579_fri_c0_250_5](https://epistasislab.github.io/pmlb/profile/579_fri_c0_250_5.html) | PMLB | 250 | 5 | <0,1 | MIT (PMLB) | friedman |
| [Long](https://www.openml.org/d/42636) | OpenML | 4.477 | 19 | 0,5 | CC0 | long |
| [529_pollen](https://epistasislab.github.io/pmlb/profile/529_pollen.html) | PMLB | 3.848 | 4 | 0,1 | MIT (PMLB) | pollen |
| [229_pwLinear](https://epistasislab.github.io/pmlb/profile/229_pwLinear.html) | PMLB | 200 | 10 | <0,1 | MIT (PMLB) | pwlinear |
| [strogatz_bacres1](https://epistasislab.github.io/pmlb/profile/strogatz_bacres1.html) | PMLB | 400 | 2 | <0,1 | MIT (PMLB) | strogatz |
| [519_vinnie](https://epistasislab.github.io/pmlb/profile/519_vinnie.html) | PMLB | 380 | 2 | <0,1 | MIT (PMLB) | vinnie |

