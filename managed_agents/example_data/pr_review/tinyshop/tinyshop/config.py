"""Settings a shop owner may change."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    tax_rate: int = 8  # a whole percent
    bulk_step_units: int = 10
    bulk_step_rate: int = 5
    bulk_cap_rate: int = 25
    page_size: int = 20
    staff_email: str = "staff@tinyshop.example"
