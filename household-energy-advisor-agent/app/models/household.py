# household.py
# Purpose: Pydantic v2 domain models for household profile inputs.
# Called by: energy tools, benchmark service, recommendation service, Streamlit UI.
# Calls: nothing (pure data models, no external imports beyond pydantic).

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Literal

# ---------------------------------------------------------------------------
# Literal type aliases — exact strings required by CLAUDE.md Section 3
# ---------------------------------------------------------------------------

ClimateZone = Literal["Hot & Humid", "Hot & Dry", "Composite", "Temperate", "Cold"]
CityTier = Literal["Tier 1", "Tier 2", "Tier 3"]
HouseType = Literal["Apartment", "Independent House", "Villa", "Row House"]
InsulationQuality = Literal["Poor", "Average", "Good", "Excellent"]
WindowType = Literal["Single Pane", "Double Pane", "Triple Pane"]
RoofType = Literal["Flat RCC", "Sloped Tiled", "Green Roof", "Insulated RCC"]
WaterHeaterType = Literal["Electric Geyser", "Solar + Backup", "Heat Pump", "None"]
WashingMachineType = Literal["Top Load", "Front Load", "Semi-Automatic", "None"]

# ---------------------------------------------------------------------------
# Error message constants (referenced in acceptance criteria)
# ---------------------------------------------------------------------------

BEDROOMS_RANGE = "Bedrooms must be between 1 and 10"
STAR_RATING_RANGE = "AC star rating must be 1–5"
SOLAR_CAPACITY_REQUIRED = "solar_capacity_kWp is required when has_solar_panels is True"
FLOOR_AREA_RANGE = "Floor area must be between 100 and 15,000 sq ft"
TARIFF_POSITIVE = "Tariff must be positive"


# ---------------------------------------------------------------------------
# BuildingEnvelope
# ---------------------------------------------------------------------------

class BuildingEnvelope(BaseModel):
    """Physical characteristics of the building shell that affect thermal load."""

    insulation_quality: InsulationQuality
    window_type: WindowType
    roof_type: RoofType


# ---------------------------------------------------------------------------
# ApplianceInventory
# ---------------------------------------------------------------------------

class ApplianceInventory(BaseModel):
    """Inventory of all household appliances with usage parameters.

    All fields have safe defaults so a partially-specified inventory is valid.
    Range validators enforce physical plausibility (e.g. star ratings 1–5).
    """

    # Air conditioning
    has_ac: bool = False
    num_ac_units: int = Field(default=0, ge=0, le=10)
    ac_star_rating: int = Field(default=3, ge=1, le=5)
    ac_usage_hrs_per_day: float = Field(default=0.0, ge=0.0, le=24.0)

    # Lighting
    num_ceiling_fans: int = Field(default=0, ge=0)
    num_led_bulbs: int = Field(default=0, ge=0)
    num_cfl_bulbs: int = Field(default=0, ge=0)
    num_incandescent_bulbs: int = Field(default=0, ge=0)
    avg_lighting_hrs_per_day: float = Field(default=6.0, ge=0.0, le=24.0)

    # Water heating
    water_heater_type: WaterHeaterType = "None"
    water_heater_capacity_L: int = Field(default=0, ge=0)
    water_heater_usage_hrs_per_day: float = Field(default=0.0, ge=0.0, le=24.0)

    # Kitchen
    has_refrigerator: bool = False
    fridge_capacity_L: int = Field(default=0, ge=0)
    fridge_star_rating: int = Field(default=3, ge=1, le=5)
    has_microwave: bool = False
    has_electric_stove: bool = False
    has_dishwasher: bool = False
    dishwasher_cycles_per_week: int = Field(default=0, ge=0)

    # Laundry
    has_washing_machine: bool = False
    washing_machine_type: WashingMachineType = "None"
    washing_cycles_per_week: int = Field(default=0, ge=0)
    has_dryer: bool = False

    # Entertainment / computing
    num_tvs: int = Field(default=0, ge=0)
    tv_screen_size_inch: int = Field(default=40, ge=0)
    tv_usage_hrs_per_day: float = Field(default=0.0, ge=0.0, le=24.0)
    num_computers: int = Field(default=0, ge=0)
    computer_usage_hrs_per_day: float = Field(default=0.0, ge=0.0, le=24.0)

    @field_validator("ac_star_rating", mode="before")
    @classmethod
    def validate_ac_star_rating(cls, v: int) -> int:
        """Enforce 1–5 BEE star rating range for AC units."""
        if not (1 <= int(v) <= 5):
            raise ValueError(STAR_RATING_RANGE)
        return v

    @field_validator("fridge_star_rating", mode="before")
    @classmethod
    def validate_fridge_star_rating(cls, v: int) -> int:
        """Enforce 1–5 BEE star rating range for refrigerators."""
        if not (1 <= int(v) <= 5):
            raise ValueError(STAR_RATING_RANGE)
        return v


# ---------------------------------------------------------------------------
# RenewableAssets
# ---------------------------------------------------------------------------

class RenewableAssets(BaseModel):
    """On-site renewable energy generation and storage assets."""

    has_solar_panels: bool = False
    solar_capacity_kWp: float = Field(default=0.0, ge=0.0)
    has_battery_storage: bool = False
    battery_capacity_kWh: float = Field(default=0.0, ge=0.0)

    @model_validator(mode="after")
    def solar_capacity_required_when_panels_present(self) -> RenewableAssets:
        """Raise a clear error when has_solar_panels is True but no capacity is given."""
        if self.has_solar_panels and self.solar_capacity_kWp == 0.0:
            raise ValueError(SOLAR_CAPACITY_REQUIRED)
        return self


# ---------------------------------------------------------------------------
# HouseholdProfile — top-level aggregate
# ---------------------------------------------------------------------------

class HouseholdProfile(BaseModel):
    """Complete household profile used as input to all analysis tools.

    Aggregates property details, occupancy, location, sub-models for building
    envelope, appliance inventory, and renewable assets. Tariff can be
    overridden by the user (defaults to Rs 8/kWh per CLAUDE.md Section 3).
    """

    # Property
    house_type: HouseType
    num_bedrooms: int = Field(ge=1, le=10)
    floor_area_sqft: float = Field(ge=100.0, le=15000.0)
    num_floors: int = Field(default=1, ge=1, le=5)

    # Occupancy
    num_adults: int = Field(ge=1, le=20)
    num_children: int = Field(default=0, ge=0)

    # Location
    climate_zone: ClimateZone
    city_tier: CityTier

    # Sub-models
    building_envelope: BuildingEnvelope
    appliances: ApplianceInventory
    renewables: RenewableAssets = Field(default_factory=RenewableAssets)

    # Tariff override (default per CLAUDE.md Section 3)
    tariff_per_kwh: float = Field(default=8.0, gt=0.0)

    @field_validator("num_bedrooms", mode="before")
    @classmethod
    def validate_num_bedrooms(cls, v: int) -> int:
        """Enforce bedroom range and emit the canonical error message."""
        if not (1 <= int(v) <= 10):
            raise ValueError(BEDROOMS_RANGE)
        return v

    @field_validator("floor_area_sqft", mode="before")
    @classmethod
    def validate_floor_area(cls, v: float) -> float:
        """Enforce floor area bounds."""
        if not (100.0 <= float(v) <= 15000.0):
            raise ValueError(FLOOR_AREA_RANGE)
        return v

    @field_validator("tariff_per_kwh", mode="before")
    @classmethod
    def validate_tariff(cls, v: float) -> float:
        """Tariff must be strictly positive."""
        if float(v) <= 0:
            raise ValueError(TARIFF_POSITIVE)
        return v

    @property
    def num_occupants(self) -> int:
        """Total number of people in the household."""
        return self.num_adults + self.num_children
