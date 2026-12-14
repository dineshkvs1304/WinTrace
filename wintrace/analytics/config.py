from pydantic import BaseModel, Field


class AnalyticsConfig(BaseModel):
    minimum_baseline_samples: int = Field(default=20, ge=5)

    rolling_window: int = Field(default=10, ge=2)

    z_score_threshold: float = Field(default=3.0, gt=0)

    modified_z_score_threshold: float = Field(default=3.5, gt=0)

    iqr_multiplier: float = Field(default=1.5, gt=0)

    minimum_method_agreement: int = Field(default=2, ge=1, le=3)

    minimum_relative_change: float = Field(default=0.10, ge=0)

    minimum_trend_samples: int = Field(default=5, ge=3)

    minimum_trend_r_squared: float = Field(default=0.5, ge=0, le=1)

    trend_change_fraction: float = Field(default=0.10, gt=0)
