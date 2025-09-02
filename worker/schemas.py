# schemas.py
from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Optional
from datetime import date, datetime

class ParsedResult(BaseModel):
    file_id: str = Field(..., description="Unique ID assigned to this file by orchestrator")
    file_path: str = Field(..., description="Path or URL to the original file for preview")
    purchase_date: Optional[date] = Field(None, alias="date", description="Purchase date in YYYY-MM-DD format")
    vendor: Optional[str] = Field(None, description="Name of the vendor or store")
    amount: float = Field(..., description="Total amount on the receipt")
    vat: Optional[float] = Field(default=0.0, description="VAT amount, can be null if missing")

    # ✅ Config for Pydantic v2
    model_config = ConfigDict(
        populate_by_name=True,
        validate_by_name=True
    )

    @field_validator("vendor")
    @classmethod
    def vendor_not_empty(cls, v: Optional[str]) -> str:
        if not v or not v.strip():
            return "Unknown Vendor"
        return v.strip()

    @field_validator("amount")
    @classmethod
    def amount_positive(cls, v: float) -> float:
        if v is None or v <= 0:
            return 0.0
        return v

    @field_validator("purchase_date", mode="before")
    @classmethod
    def parse_purchase_date(cls, v):
        """Normalize any format into YYYY-MM-DD"""
        if not v:
            return None

        if isinstance(v, date):
            return v

        if isinstance(v, datetime):
            return v.date()

        if isinstance(v, str):
            v = v.strip()

            # Case: full ISO (2025-01-25)
            try:
                return datetime.strptime(v, "%Y-%m-%d").date()
            except ValueError:
                pass

            # Case: DD-MM-YYYY (25-01-2025)
            try:
                return datetime.strptime(v, "%d-%m-%Y").date()
            except ValueError:
                pass

            # Case: DD-MM-YY (25-01-11 → 2025-01-11, not 2011)
            try:
                d = datetime.strptime(v, "%d-%m-%y").date()
                if d.year < 2020:
                    d = d.replace(year=d.year + 2000)
                return d
            except ValueError:
                pass

            # Case: YY-MM-DD (25-01-11 → 2025-01-11)
            try:
                d = datetime.strptime(v, "%y-%m-%d").date()
                if d.year < 2020:
                    d = d.replace(year=d.year + 2000)
                return d
            except ValueError:
                pass

        raise ValueError(f"Unrecognized date format: {v}")
