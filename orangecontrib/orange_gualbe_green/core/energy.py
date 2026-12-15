# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Energía y CO₂ de un cálculo. **Son estimaciones**, no medidas de un contador.

Fórmula de Green Algorithms (Lannelongue, Grealey e Inouye, 2021, Advanced Science
8(12):2100707, doi:10.1002/advs.202100707)::

    kWh = (horas de CPU × W por núcleo + horas × GB × 0,3725 W/GB) × PUE / 1000
    gCO₂e = kWh × intensidad de carbono de la electricidad

Dos diferencias con el artículo, para que la cifra sea la del cálculo y no la del ordenador
encendido: se cuenta el tiempo de CPU de verdad (no los núcleos reservados) y la memoria que
ocupa el proceso (no toda la instalada). No entra lo que gasta la pantalla ni el equipo en
reposo, ni su fabricación. PUE = 1 en un ordenador personal, como en el artículo.
"""
import platform
import sys
from dataclasses import dataclass

MEMORY_W_PER_GB = 0.3725       # Green Algorithms (2021; igual en sus datos v3.1)
FORMULA_SOURCE = "Lannelongue et al. (2021), doi:10.1002/advs.202100707"


@dataclass(frozen=True)
class Power:
    """Potencia de un núcleo ocupado."""
    key: str
    watts: float
    label: dict
    source: str


POWER = {p.key: p for p in (
    Power("apple", 6.5, {"en": "Mac with Apple silicon", "es": "Mac con Apple silicon"},
          "Notebookcheck (2024), M4 Pro, one busy core, measured: 6-6.5 W"),
    Power("laptop", 5.63, {"en": "x86 laptop", "es": "Portátil x86"},
          "AMD, Ryzen 7 8845HS (2023): 45 W TDP / 8 cores"),
    Power("desktop", 8.13, {"en": "x86 desktop", "es": "Sobremesa x86"},
          "AMD, Ryzen 7 9700X (2024): 65 W TDP / 8 cores"),
    Power("server", 4.17, {"en": "Server", "es": "Servidor"},
          "AMD, EPYC 9655 (2024): 400 W TDP / 96 cores"),
    Power("unknown", 12.0, {"en": "Unknown processor", "es": "Procesador desconocido"},
          "Green Algorithms data v3.0, row 'Any'"),
)}

CARBON_SOURCE = ("Ember, Yearly Electricity Data, 2025 values, life-cycle emissions of the "
                 "electricity generated, downloaded 2026-12-15, CC BY 4.0")
CARBON_YEAR = 2025
# gCO₂e por kWh
CARBON = {
    "WORLD": (459, {"en": "World", "es": "Mundo"}),
    "EU": (211, {"en": "European Union", "es": "Unión Europea"}),
    "ES": (154, {"en": "Spain", "es": "España"}),
    "FR": (41, {"en": "France", "es": "Francia"}),
    "DE": (334, {"en": "Germany", "es": "Alemania"}),
    "IT": (285, {"en": "Italy", "es": "Italia"}),
    "PT": (128, {"en": "Portugal", "es": "Portugal"}),
    "GB": (218, {"en": "United Kingdom", "es": "Reino Unido"}),
    "US": (384, {"en": "United States", "es": "Estados Unidos"}),
    "MX": (481, {"en": "Mexico", "es": "México"}),
    "CO": (185, {"en": "Colombia", "es": "Colombia"}),
    "AR": (345, {"en": "Argentina", "es": "Argentina"}),
    "CL": (291, {"en": "Chile", "es": "Chile"}),
    "BR": (109, {"en": "Brazil", "es": "Brasil"}),
    "PE": (235, {"en": "Peru", "es": "Perú"}),
    "EC": (158, {"en": "Ecuador", "es": "Ecuador"}),
    "CN": (528, {"en": "China", "es": "China"}),
    "IN": (666, {"en": "India", "es": "India"}),
    "JP": (474, {"en": "Japan", "es": "Japón"}),
}


@dataclass(frozen=True)
class EnergyModel:
    """Supuestos de la estimación. Todo se puede cambiar por el valor propio."""
    watts_per_core: float = 12.0
    carbon_intensity: float = 459.0      # gCO₂e/kWh
    memory_w_per_gb: float = MEMORY_W_PER_GB
    pue: float = 1.0
    power_source: str = POWER["unknown"].source
    carbon_source: str = CARBON_SOURCE

    @classmethod
    def preset(cls, power=None, zone="WORLD"):
        p = POWER[power or guess_power()]
        return cls(p.watts, float(CARBON[zone][0]), power_source=p.source)

    def kwh(self, cpu_seconds, wall_seconds=None, memory_mb=0.0):
        """kWh de un cálculo. Admite números o vectores de numpy."""
        wall = cpu_seconds if wall_seconds is None else wall_seconds
        joules = (cpu_seconds * self.watts_per_core
                  + wall * memory_mb / 1024 * self.memory_w_per_gb)
        return joules * self.pue / 3.6e6

    def grams(self, kwh):
        """gCO₂e de una energía."""
        return kwh * self.carbon_intensity


def guess_power():
    """Perfil de potencia de este ordenador, o ``unknown`` si no se sabe."""
    return "apple" if sys.platform == "darwin" and platform.machine() == "arm64" else "unknown"
