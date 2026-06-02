# __init__.py
# Purpose: Public re-exports for the app.models package.
# Called by: all layers that import domain models.
# Calls: household, results sub-modules.

from app.models.household import (
    ClimateZone,
    CityTier,
    HouseType,
    InsulationQuality,
    WindowType,
    RoofType,
    WaterHeaterType,
    WashingMachineType,
    BuildingEnvelope,
    ApplianceInventory,
    RenewableAssets,
    HouseholdProfile,
    BEDROOMS_RANGE,
    STAR_RATING_RANGE,
    SOLAR_CAPACITY_REQUIRED,
    FLOOR_AREA_RANGE,
    TARIFF_POSITIVE,
)

from app.models.results import (
    ApplianceBreakdown,
    EnergyResult,
    BenchmarkResult,
    SolarScenario,
    Recommendation,
)

__all__ = [
    # Literal type aliases
    "ClimateZone",
    "CityTier",
    "HouseType",
    "InsulationQuality",
    "WindowType",
    "RoofType",
    "WaterHeaterType",
    "WashingMachineType",
    # Error message constants
    "BEDROOMS_RANGE",
    "STAR_RATING_RANGE",
    "SOLAR_CAPACITY_REQUIRED",
    "FLOOR_AREA_RANGE",
    "TARIFF_POSITIVE",
    # Household profile models
    "BuildingEnvelope",
    "ApplianceInventory",
    "RenewableAssets",
    "HouseholdProfile",
    # Result models
    "ApplianceBreakdown",
    "EnergyResult",
    "BenchmarkResult",
    "SolarScenario",
    "Recommendation",
]
