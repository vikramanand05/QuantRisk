import os
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from quantrisk.data.prepare import FIELDS


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Book(Request):
    n: int = Field(10000, ge=1, le=int(os.getenv("MAX_BORROWERS", "50000")))
    seed: int = Field(42, ge=0, lt=2**32)
    rho: float | None = Field(None, ge=0, le=1)
    ccf: float = Field(0.5, ge=0, le=1)


class Simulation(Request):
    portfolio_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    scenarios: int = Field(10000, ge=100, le=int(os.getenv("MAX_SCENARIOS", "200000")))
    engine: Literal["numpy", "cpp"] = "numpy"
    seed: int = Field(17, ge=0, lt=2**32)
    threads: int = Field(1, ge=1, le=int(os.getenv("MAX_THREADS", "8")))
    threshold: float | None = Field(None, gt=0)
    independent: bool = False


class Stress(Simulation):
    quarter: str | None = Field(None, pattern=r"^202[6-9]Q[1-4]$")
    unemployment: float = Field(0.26, ge=0, le=2)
    rate: float = Field(0.045, ge=-1, le=1)
    moderate_fraction: float = Field(0.5, ge=0, le=1)

    @model_validator(mode="after")
    def valid(self):
        if self.independent:
            raise ValueError("Stress uses scenario-specific dependence")
        return self


class Prediction(Request):
    model_id: str = Field("reference", pattern=r"^(reference|[0-9a-f]{32})$")
    fields: dict[str, Annotated[float, Field(ge=-1e10, le=1e10)]]

    @model_validator(mode="after")
    def valid(self):
        if set(self.fields) != set(FIELDS) or self.fields["LIMIT_BAL"] < 1:
            raise ValueError("Require LIMIT_BAL, six PAY, BILL_AMT and PAY_AMT fields")
        return self


class Job(BaseModel):
    id: str
    kind: str
    status: Literal["queued", "running", "completed", "failed"]
    config: dict
    created: str
    result: dict | None = None


class Score(BaseModel):
    horizon: str
    probabilities: dict[str, list[float]]


class Health(BaseModel):
    status: str
