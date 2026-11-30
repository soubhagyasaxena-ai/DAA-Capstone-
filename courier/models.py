"""Core data types and shared constants for the courier planner."""
from __future__ import annotations

from dataclasses import dataclass

MAX_DEADLINE_DAY = 7   # deadline_day runs from 1 (must arrive today) to 7 (latest acceptable day)
MIN_PRIORITY = 1       # 1 = low ... 5 = urgent
MAX_PRIORITY = 5
WEIGHT_UNIT_KG = 0.1   # the knapsack works in integer units of 0.1 kg


@dataclass(frozen=True)
class Parcel:
    """A parcel waiting to be delivered.

    parcel_id    -- unique text id such as "P0007"
    weight_units -- weight in 0.1 kg units (12.5 kg is stored as 125).
                    Integers are required because the DP table is indexed by weight.
    priority     -- 1 (low) .. 5 (urgent), chosen by the sender
    deadline_day -- 1 (must arrive today) .. 7 (latest acceptable day)
    destination  -- graph node id of the customer who receives the parcel
    """

    parcel_id: str
    weight_units: int
    priority: int
    deadline_day: int
    destination: int

    @property
    def weight_kg(self) -> float:
        return round(self.weight_units * WEIGHT_UNIT_KG, 1)

    @property
    def value(self) -> int:
        """Urgency-weighted value that the knapsack tries to maximise.

        multiplier = MAX_DEADLINE_DAY + 1 - deadline_day
                     deadline 1 -> x7 (most urgent), deadline 7 -> x1
        value      = priority * multiplier   (always a whole number)
        """
        return self.priority * (MAX_DEADLINE_DAY + 1 - self.deadline_day)
