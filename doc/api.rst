.. _programming api:

Programming API / API para programar
====================================

.. container:: lang-en

   Everything the widgets do can be done from Python (for example, in the *Python
   Script* widget) with ``orangecontrib.orange_gualbe_green.api``, which does not need
   the interface.

.. container:: lang-es

   Todo lo que hacen los widgets se puede hacer desde Python (por ejemplo, en el widget
   *Python Script*) con ``orangecontrib.orange_gualbe_green.api``, que no necesita la
   interfaz.

.. code-block:: python

   from Orange.data import Table
   from orangecontrib.orange_gualbe_green import api

   # Recomendar / Recommend
   store = api.Store()
   data = Table("heart_disease")
   advice = api.recommend(data, store.load_model(store.active().model))
   print(advice.portfolio)                       # los tres / the three
   for c in advice.candidates:
       print(c.algorithm, c.cost, c.seconds, c.failure_risk)

   # Medir / Measure
   result = api.evaluate(data, advice.portfolio)
   best = result.best()
   print(best.algorithm, best.quality, best.kwh(api.EnergyModel()))

   # Base y modelo propios / Your own base and model
   key, base = store.create_knowledge("Mi base")
   api.run(base, [api.Item("iris", lambda: Table("iris"))])      # se puede reanudar
   # ref = store.save_model(api.train([base]), name="Mi modelo")   # >= 20 conjuntos
