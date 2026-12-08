"""Water unit conversions. Every conversion in the project goes through here."""

GALLONS_PER_ACRE_FOOT = 325_851  # the factor TWDB prints on its own reports
DAYS_PER_YEAR = 365.25  # average year, for converting long-run rates


def gallons_to_acre_feet(gallons):
    return gallons / GALLONS_PER_ACRE_FOOT


def acre_feet_to_gallons(acre_feet):
    return acre_feet * GALLONS_PER_ACRE_FOOT


def gallons_per_day_to_acre_feet_per_year(gpd, days=DAYS_PER_YEAR):
    return gallons_to_acre_feet(gpd * days)


def mgd_to_acre_feet_per_year(mgd, days=DAYS_PER_YEAR):
    """MGD = million gallons per day."""
    return gallons_per_day_to_acre_feet_per_year(mgd * 1e6, days)


def acre_feet_per_year_to_mgd(acre_feet, days=DAYS_PER_YEAR):
    return acre_feet_to_gallons(acre_feet) / days / 1e6
