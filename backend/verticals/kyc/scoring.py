"""Deterministic four-factor risk scoring.

Adapted from kyc-analyst v1.0.0:
  Geographic  30%
  Customer    35%
  Product     25%
  Channel     10%

Bands:
  LOW       0-20    Standard CDD
  MEDIUM    21-60   Enhanced monitoring
  HIGH      61-80   Enhanced Due Diligence (EDD)
  CRITICAL  81-100  Senior management review or decline

Determinism is a feature: same inputs → same score. No ML, no black boxes.
This is exactly what regulators want to see.
"""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# India-flavoured country risk (FATF + RBI lens, simplified for demo).
# ---------------------------------------------------------------------------

HIGH_RISK_COUNTRIES = {
    "AF", "IR", "KP", "MM", "SY", "YE",  # FATF black/grey list (illustrative)
    "RU", "BY",
}
MEDIUM_RISK_COUNTRIES = {
    "PK", "BD", "NP",  # neighbouring jurisdictions per RBI sensitivity
    "AE", "SG",  # high transaction-corridor jurisdictions
}


class RiskBand(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


CustomerType = Literal["individual", "sme", "hnwi", "corporate"]
Channel = Literal["branch", "remote_video", "remote_aadhaar", "agent_assisted"]


class ScoringInput(BaseModel):
    # Geographic 30%
    country_of_residence: str  # ISO-2
    nationality: str  # ISO-2
    high_risk_transaction_corridors: list[str] = []

    # Customer 35%
    customer_type: CustomerType
    occupation_risk: int = Field(ge=0, le=100, default=10)  # 0 clean → 100 high-risk
    source_of_wealth_clarity: int = Field(ge=0, le=100, default=80)  # higher = clearer
    is_pep: bool = False

    # Product 25%
    product_risk: int = Field(ge=0, le=100, default=20)  # e.g., basic savings = 10, FX trading = 80
    expected_monthly_volume_inr_lakhs: float = 1.0

    # Channel 10%
    channel: Channel = "branch"


class ScoreBreakdown(BaseModel):
    geographic: float
    customer: float
    product: float
    channel: float
    total: float
    band: RiskBand
    rationale: list[str]


def _geo_subscore(inp: ScoringInput) -> tuple[float, list[str]]:
    r: list[str] = []
    sub = 0.0
    if inp.country_of_residence in HIGH_RISK_COUNTRIES:
        sub += 80
        r.append(f"country_of_residence={inp.country_of_residence} on FATF high-risk list (+80)")
    elif inp.country_of_residence in MEDIUM_RISK_COUNTRIES:
        sub += 35
        r.append(f"country_of_residence={inp.country_of_residence} on FATF watch list (+35)")
    if inp.nationality in HIGH_RISK_COUNTRIES:
        sub += 50
        r.append(f"nationality={inp.nationality} on FATF high-risk list (+50)")
    if inp.high_risk_transaction_corridors:
        sub += 15 * min(len(inp.high_risk_transaction_corridors), 3)
        r.append(f"{len(inp.high_risk_transaction_corridors)} high-risk corridor(s) declared")
    return min(sub, 100.0), r


def _cust_subscore(inp: ScoringInput) -> tuple[float, list[str]]:
    r: list[str] = []
    sub = 0.0
    base = {"individual": 10, "sme": 25, "corporate": 35, "hnwi": 50}[inp.customer_type]
    sub += base
    r.append(f"customer_type={inp.customer_type} base risk +{base}")
    sub += inp.occupation_risk * 0.4
    r.append(f"occupation_risk={inp.occupation_risk}/100 (weighted ×0.4)")
    sub += (100 - inp.source_of_wealth_clarity) * 0.3
    r.append(f"source_of_wealth opacity={(100 - inp.source_of_wealth_clarity)}/100 (×0.3)")
    if inp.is_pep:
        sub += 35
        r.append("PEP confirmed (+35)")
    return min(sub, 100.0), r


def _prod_subscore(inp: ScoringInput) -> tuple[float, list[str]]:
    r: list[str] = []
    sub = inp.product_risk * 0.7
    r.append(f"product_risk={inp.product_risk}/100 (×0.7)")
    vol_inr_lakhs = inp.expected_monthly_volume_inr_lakhs
    if vol_inr_lakhs >= 50:
        sub += 30
        r.append(f"expected volume ₹{vol_inr_lakhs:.1f} lakhs/mo (+30)")
    elif vol_inr_lakhs >= 10:
        sub += 15
        r.append(f"expected volume ₹{vol_inr_lakhs:.1f} lakhs/mo (+15)")
    return min(sub, 100.0), r


def _chan_subscore(inp: ScoringInput) -> tuple[float, list[str]]:
    base = {
        "branch": 5,
        "agent_assisted": 25,
        "remote_video": 35,
        "remote_aadhaar": 20,
    }[inp.channel]
    return float(base), [f"channel={inp.channel} (+{base})"]


def _band(total: float) -> RiskBand:
    if total <= 20:
        return RiskBand.LOW
    if total <= 60:
        return RiskBand.MEDIUM
    if total <= 80:
        return RiskBand.HIGH
    return RiskBand.CRITICAL


def score_case(inp: ScoringInput) -> ScoreBreakdown:
    geo_sub, geo_r = _geo_subscore(inp)
    cust_sub, cust_r = _cust_subscore(inp)
    prod_sub, prod_r = _prod_subscore(inp)
    chan_sub, chan_r = _chan_subscore(inp)

    geo = geo_sub * 0.30
    cust = cust_sub * 0.35
    prod = prod_sub * 0.25
    chan = chan_sub * 0.10
    total = round(geo + cust + prod + chan, 2)

    return ScoreBreakdown(
        geographic=round(geo, 2),
        customer=round(cust, 2),
        product=round(prod, 2),
        channel=round(chan, 2),
        total=total,
        band=_band(total),
        rationale=[
            f"Geographic ({geo:.2f}/30): " + "; ".join(geo_r) if geo_r else "Geographic: clean",
            f"Customer ({cust:.2f}/35): " + "; ".join(cust_r),
            f"Product ({prod:.2f}/25): " + "; ".join(prod_r),
            f"Channel ({chan:.2f}/10): " + "; ".join(chan_r),
        ],
    )
