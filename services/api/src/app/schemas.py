from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: str
    service: str
    version: str


class UnitConversionRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    from_unit: str
    to_unit: str
    value: float = Field(gt=0)
