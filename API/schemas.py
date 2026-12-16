from typing import List, Optional

from pydantic import BaseModel, Field


class UserPreferences(BaseModel):
    water:           float          = Field(..., ge=1, le=10)
    sunlight:        float          = Field(..., ge=1, le=10)
    temp:            float          = Field(..., ge=10, le=40)
    pet_safe:        Optional[bool] = None
    space:           Optional[str]  = None
    allergy_concern: Optional[bool] = None
    existing_plants: List[str]      = Field(default=[])


class PlantRecommendation(BaseModel):
    name:             str
    pet_safe:         bool
    space:            str
    water:            int
    sunlight:         int
    temperature:      int
    pollen_allergies: bool
    existing_plants:  List[str]
    score:            float


class DataVector(BaseModel):
    days_passed:        float
    avg_direct_light:   float
    avg_indirect_light: float
    avg_nighttime:      float
    avg_temp:           float
    min_temp:           float
    max_temp:           float
    times_watered:      float
    initial_height:     float
    color_before:       List[int]


class DetectBase64Request(BaseModel):
    image: str
