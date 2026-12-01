
"""
CPI category series for the sticky-vs-flexible project (H1 + H2).

BLS CPI series IDs are built like this:

    CU  S  R  0000  SEHA
    |   |  |  |     |
    |   |  |  |     +-- item code (what's being priced)
    |   |  |  +-------- area code (0000 = U.S. city average)
    |   |  +----------- periodicity (R = monthly)
    |   +-------------- S = seasonally adjusted, U = not seasonally adjusted
    +------------------ CU = CPI for All Urban Consumers (CPI-U)

So "CUSR0000SEHA" = CPI-U, seasonally adjusted, monthly, U.S. average, Rent of primary residence.

The item codes below are a starting set picked to cover a wide range of price
behavior: fast-moving items (energy, airfares, used cars, produce) and slow-moving
items (rent, medical services, insurance, tuition). Run fetch_bls_series(..., catalog=True)
and check the returned titles: any code that doesn't exist or isn't seasonally
adjusted will show up in the warnings, and you can swap it out or use the "U" version.
"""

# Category name -> BLS item code
CPI_ITEMS = {
    # --- Aggregates (for context / benchmarks, NOT for clustering) ---
    "All items": "SA0",
    "Core (less food & energy)": "SA0L1E",

    # --- Food ---
    "Food at home": "SAF11",
    "Cereals and bakery products": "SAF111",
    "Meats, poultry, fish, and eggs": "SAF112",
    "Fruits and vegetables": "SAF113",
    "Nonalcoholic beverages": "SAF114",
    "Food away from home": "SEFV",

    # --- Energy ---
    "Gasoline (all types)": "SETB01",
    "Electricity": "SEHF01",
    "Utility (piped) gas service": "SEHF02",

    # --- Shelter & household ---
    "Rent of primary residence": "SEHA",
    "Owners' equivalent rent of residences": "SEHC",
    "Lodging away from home": "SEHB",
    "Household furnishings and operations": "SAH3",

    # --- Apparel ---
    "Apparel": "SAA",

    # --- Transportation ---
    "New vehicles": "SETA01",
    "Used cars and trucks": "SETA02",
    "Motor vehicle maintenance and repair": "SETD",
    "Motor vehicle insurance": "SETE",
    "Airline fares": "SETG01",

    # --- Medical ---
    "Medical care commodities": "SAM1",
    "Physicians' services": "SEMC01",
    "Hospital services": "SEMD01",

    # --- Recreation, education, communication ---
    "Recreation": "SAR",
    "Tuition, other school fees, and childcare": "SEEB",
    "Telephone services": "SEED",

    # --- Other ---
    "Tobacco and smoking products": "SEGA",
}

AGGREGATES = {"All items", "Core (less food & energy)"}


def build_series_ids(items=CPI_ITEMS, seasonally_adjusted=True, area="0000"):
    """Return {series_id: category_name} for the given item codes."""
    sa_flag = "S" if seasonally_adjusted else "U"
    return {f"CU{sa_flag}R{area}{code}": name for name, code in items.items()}


# Monthly FRED series for H2's "outside economic data" features.
# (Pulled separately with the fredapi package; free key at fred.stlouisfed.org.)
FRED_SERIES = {
    "MCOILWTICO": "WTI crude oil price (monthly avg)",
    "UNRATE": "Unemployment rate",
    "FEDFUNDS": "Effective federal funds rate",
    "PPIACO": "Producer Price Index: all commodities",
}