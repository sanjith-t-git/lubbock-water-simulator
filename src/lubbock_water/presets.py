"""Ready-made data center scenarios for the app.

Water use = size (MW) x gallons per day per MW for the cooling type. The exception is Project
Infrared, where we use the company's own figure. All of these are assumptions, not forecasts:
no Lubbock data center has published metered water use. Sources are in docs/presets.md.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Cooling:
    name: str
    description: str
    low: float  # gallons per day per MW
    typical: float
    high: float
    meets_draft_rule: str  # "yes", "no" or "unclear"


COOLING = {
    "sealed": Cooling(
        "Sealed loop, air-cooled",
        "The same water circulates inside and fans remove the heat. Uses more electricity.",
        low=56, typical=760, high=760, meets_draft_rule="yes"),
    "hybrid": Cooling(
        "Hybrid",
        "Fans most of the time, evaporating water on hot days.",
        low=1_370, typical=2_170, high=2_970, meets_draft_rule="unclear"),
    "evaporative": Cooling(
        "Evaporative (water-cooled)",
        "Evaporates water all year to remove heat. Uses less electricity.",
        low=11_190, typical=14_270, high=23_340, meets_draft_rule="no"),
}


@dataclass(frozen=True)
class Preset:
    key: str
    name: str
    megawatts: float
    cooling: str
    stated_gallons_per_day: float | None = None  # a company's own figure, if there is one

    def gallons_per_day(self, level="typical"):
        if self.stated_gallons_per_day is not None and level != "high":
            return self.stated_gallons_per_day
        return self.megawatts * getattr(COOLING[self.cooling], level)


PRESETS = [
    Preset("infrared", "Project Infrared, as proposed", 27, "sealed", 1_500),
    Preset("small_evaporative", "Infrared-size, evaporative cooling", 27, "evaporative"),
    Preset("large_sealed", "Large, sealed loop", 100, "sealed"),
    Preset("large_hybrid", "Large, hybrid cooling", 100, "hybrid"),
    Preset("large_evaporative", "Large, evaporative cooling", 100, "evaporative"),
    Preset("campus_sealed", "Giant campus, sealed loop", 540, "sealed"),
    Preset("campus_evaporative", "Giant campus, evaporative cooling", 540, "evaporative"),
]

RESERVATION_FEE_THRESHOLD = 100_000  # gallons per day at full build-out


def reservation_fee_applies(gallons_per_day):
    """Adopted Dec 8, 2026. Assumes the city treats data centers as industrial."""
    return gallons_per_day >= RESERVATION_FEE_THRESHOLD
