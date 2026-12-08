"""SENTINEL: a small, deterministic transaction-risk demonstration API."""

from typing import Annotated

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

APP_VERSION = "1.0.1"

app = FastAPI(title="SENTINEL Transaction Risk API", version=APP_VERSION)

NonNegativeNumber = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class Transaction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: NonNegativeNumber
    customer_avg_90d: NonNegativeNumber
    is_new_device: bool
    distance_km: NonNegativeNumber
    hour: int = Field(ge=0, le=23, strict=True)
    failed_attempts: int = Field(ge=0, strict=True)
    account_age_days: int = Field(
        default=365,
        ge=0,
        strict=True,
        description="Age in days; fewer than 7 days triggers R06. Defaults to an established account.",
    )


class ScoreResponse(BaseModel):
    risk_score: int = Field(ge=0, le=100)
    reason_codes: list[str]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "sentinel", "version": APP_VERSION}


@app.post("/score", response_model=ScoreResponse)
def score(transaction: Transaction) -> ScoreResponse:
    """Add triggered rule weights, capped at 100; reason codes stay in R01–R06 order."""
    rules = (
        ("R01", 20, transaction.is_new_device),
        ("R02", 20, transaction.distance_km > 500),
        ("R03", 10, 0 <= transaction.hour < 6),
        ("R04", 20, transaction.failed_attempts >= 3),
        ("R05", 25, transaction.amount > 3 * transaction.customer_avg_90d),
        ("R06", 15, transaction.account_age_days < 7),
    )
    fired = [(code, weight) for code, weight, matches in rules if matches]
    return ScoreResponse(
        risk_score=min(100, sum(weight for _, weight in fired)),
        reason_codes=[code for code, _ in fired],
    )
