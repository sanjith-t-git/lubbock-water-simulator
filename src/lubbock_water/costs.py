"""What data centers could add to, or take off, a typical household water bill.

This is accounting under stated assumptions, not a prediction of rates. It counts only what
changes because of data centers: a project the city would build anyway, on the same date, is
not charged to them.
"""
from dataclasses import dataclass


def annual_payment(principal, rate, years):
    """Level yearly payment on a loan."""
    if rate == 0:
        return principal / years
    return principal * rate / (1 - (1 + rate) ** -years)


def household_bill(gallons, rates):
    """Monthly single-family water bill. `rates` = (base, [(block top, $ per 1,000 gal), ...])."""
    base, blocks = rates
    total, floor = base, 0
    for top, price in blocks:
        total += max(min(gallons, top) - floor, 0) / 1000 * price
        floor = top
    return total


@dataclass
class CostInputs:
    gallons_per_day: float  # city drinking water sold to data centers, at full use
    project_cost: float = 528_450_000
    project_share: float = 0  # share of the project needed only because of data centers
    upfront_share: float = 0  # share of that cost data centers pay themselves
    interest: float = 0.035
    years: int = 30
    operating_cost: float = 6_405_000  # per year, once built
    project_yield_gpd: float = 7_405_000  # 8,300 acre-feet per year
    price: float = 4.94  # $ per 1,000 gallons paid by data centers
    cost_to_serve: float = 2.00  # $ per 1,000 gallons to pump and treat their water
    household_share: float = 0.60  # share of system costs recovered from households
    households: int = 84_218


def yearly_effects(c: CostInputs):
    """Yearly dollars. Positive numbers raise bills, negative numbers lower them."""
    sold = c.gallons_per_day * 365.25 / 1000
    # The project's running costs already cover pumping and treating the water it supplies, so
    # the general cost to serve applies only to the rest.
    from_project = min(c.project_share * c.project_yield_gpd, c.gallons_per_day)
    from_existing = (c.gallons_per_day - from_project) * 365.25 / 1000
    return {
        "New supply: loan payments": annual_payment(
            c.project_cost * c.project_share * (1 - c.upfront_share), c.interest, c.years),
        "New supply: running costs": c.operating_cost * c.project_share,
        "Cost of serving data centers": from_existing * c.cost_to_serve,
        "Water payments from data centers": -sold * c.price,
    }


def monthly_bill_change(c: CostInputs):
    return sum(yearly_effects(c).values()) * c.household_share / c.households / 12


def reservation_fee(gallons_per_day, block1_rate=4.94):
    """Monthly fee from the ordinance text: 20% of estimated use at the block 1 rate."""
    if gallons_per_day < 100_000:
        return 0.0
    return 0.20 * gallons_per_day * (365 / 12) / 1000 * block1_rate


def share_by_use(gallons_per_day, project_yield_gpd):
    """Share of a project's yield that data centers would use up, at most all of it."""
    return min(gallons_per_day / project_yield_gpd, 1.0)
