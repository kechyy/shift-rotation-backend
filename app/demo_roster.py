"""Night-shift roster from the handwritten rota sheet.

Staff/resident lists used by the seed script and by POST /shifts/generate
when staff_ids / resident_ids are omitted (demo: whole floor present).
"""

from datetime import date

DEMO_SHIFT_DATE = date(2026, 8, 17)

# 9 staff on the sheet; Nkechi = Floor Lead (Floor column + breaks, flexible cover)
STAFF_ROSTER: list[dict] = [
    {"id": "nkechi", "name": "Nkechi", "is_floor_lead": True},
    {"id": "afeez", "name": "Afeez", "is_floor_lead": False},
    {"id": "kazeem", "name": "Kazeem", "is_floor_lead": False},
    {"id": "azeezat", "name": "Azeezat", "is_floor_lead": False},
    {"id": "kolapo", "name": "Kolapo", "is_floor_lead": False},
    {"id": "bennie", "name": "Bennie", "is_floor_lead": False},
    {"id": "emma", "name": "Emma", "is_floor_lead": False},
    {"id": "elijah", "name": "Elijah", "is_floor_lead": False},
    {"id": "nicholas", "name": "Nicholas", "is_floor_lead": False},
]

# Main grid columns — each needs 1:1 every block (ONE_TO_ONE duty)
# MONITORED = sensor-backed, may drop off 1:1 under staff shortage (see SHORTAGE_POLICY.md)
RESIDENT_ROSTER: list[dict] = [
    {"id": "alan", "name": "Alan", "requires_one_to_one": True, "risk_tier": "HIGH"},
    {"id": "keith", "name": "Keith", "requires_one_to_one": True, "risk_tier": "MONITORED"},
    {"id": "ken", "name": "Ken", "requires_one_to_one": True, "risk_tier": "HIGH"},
    {"id": "michael", "name": "Michael", "requires_one_to_one": True, "risk_tier": "HIGH"},
    {"id": "robert", "name": "Robert", "requires_one_to_one": True, "risk_tier": "HIGH"},
    {"id": "stuart", "name": "Stuart", "requires_one_to_one": True, "risk_tier": "MONITORED"},
]

STAFF_IDS = [s["id"] for s in STAFF_ROSTER]
RESIDENT_IDS = [r["id"] for r in RESIDENT_ROSTER]
