"""Request/response models with strict validation."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..data.crop_profiles import PAST_CROP_CHOICES
from ..services.locations import RANGPUR_DISTRICTS

Priority = Literal["water_saving", "soil_health", "max_profit"]


def _check_district(v: str) -> str:
    v = (v or "").strip().lower()
    if v not in RANGPUR_DISTRICTS:
        raise ValueError(f"must be one of: {', '.join(RANGPUR_DISTRICTS)}")
    return v


def _check_optional_district(v: Optional[str]) -> Optional[str]:
    return None if v in (None, "") else _check_district(v)


def _check_crop(v: str) -> str:
    v = (v or "").strip().lower()
    if v not in PAST_CROP_CHOICES:
        raise ValueError(f"must be one of: {', '.join(PAST_CROP_CHOICES)}")
    return v


def _blank_to_none(v: Optional[str]) -> Optional[str]:
    return v or None


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class AnalysisRequest(_Strict):
    region_id: str = Field(default="rangpur", description="District id in Rangpur Division")
    upazila: Optional[str] = Field(default=None, max_length=60)
    union_id: Optional[str] = Field(default=None, max_length=20)
    union_name: Optional[str] = Field(default=None, max_length=120, description="Ignored – kept for old clients")
    past_crop: str = Field(default="boro_rice")
    monoculture_years: int = Field(default=3, ge=0, le=30)
    priority: Priority = "water_saving"
    land_area_bigha: float = Field(default=2.0, gt=0, le=1000)
    farm_id: Optional[int] = Field(default=None, ge=1, description="Saved farm this analysis belongs to")
    save: bool = Field(default=False, description="Save to history (requires sign-in)")

    _v_district = field_validator("region_id")(_check_district)
    _v_blank = field_validator("upazila", "union_id")(_blank_to_none)
    _v_crop = field_validator("past_crop")(_check_crop)


class SignupRequest(_Strict):
    name: str = Field(min_length=2, max_length=60)
    phone: str = Field(min_length=10, max_length=20)
    password: str = Field(min_length=6, max_length=128)
    district_id: Optional[str] = None

    _v_district = field_validator("district_id")(_check_optional_district)


class LoginRequest(_Strict):
    phone: str = Field(min_length=10, max_length=20)
    password: str = Field(min_length=1, max_length=128)


class ProfileUpdate(_Strict):
    name: Optional[str] = Field(default=None, min_length=2, max_length=60)
    district_id: Optional[str] = None
    language: Optional[Literal["bn", "en"]] = None

    _v_district = field_validator("district_id")(_check_optional_district)


class PasswordChange(_Strict):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=6, max_length=128)


class FarmIn(_Strict):
    name: str = Field(min_length=1, max_length=60)
    district_id: str
    upazila_key: Optional[str] = Field(default=None, max_length=60)
    union_id: Optional[str] = Field(default=None, max_length=20)
    land_area_bigha: float = Field(gt=0, le=1000)
    past_crop: str = "boro_rice"
    monoculture_years: int = Field(default=1, ge=0, le=30)
    priority: Priority = "water_saving"

    _v_district = field_validator("district_id")(_check_district)
    _v_crop = field_validator("past_crop")(_check_crop)
    _v_blank = field_validator("upazila_key", "union_id")(_blank_to_none)
