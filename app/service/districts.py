"""Rwanda's 30 districts and the points (lat, lon) used for their hazard data.

DISTRICTS (rain, drought): area-weighted centroids of the district boundaries
from geoBoundaries (RWA ADM2, source: Open Data Rwanda, CC BY 4.0); each one
was checked to fall inside its district. One point stands for a whole
district, so for large districts with varied terrain it is a rough average.

RIVER_POINTS (flood): see the comment above that table.
"""

PROVINCES: dict[str, list[str]] = {
    "Kigali": ["gasabo", "kicukiro", "nyarugenge"],
    "North": ["burera", "gakenke", "gicumbi", "musanze", "rulindo"],
    "South": [
        "gisagara",
        "huye",
        "kamonyi",
        "muhanga",
        "nyamagabe",
        "nyanza",
        "nyaruguru",
        "ruhango",
    ],
    "East": [
        "bugesera",
        "gatsibo",
        "kayonza",
        "kirehe",
        "ngoma",
        "nyagatare",
        "rwamagana",
    ],
    "West": [
        "karongi",
        "ngororero",
        "nyabihu",
        "nyamasheke",
        "rubavu",
        "rusizi",
        "rutsiro",
    ],
}

DISTRICTS: dict[str, tuple[float, float]] = {
    # Kigali
    "gasabo": (-1.8914, 30.1422),
    "kicukiro": (-2.0089, 30.1437),
    "nyarugenge": (-1.9920, 30.0289),
    # North
    "burera": (-1.4662, 29.8265),
    "gakenke": (-1.6985, 29.7842),
    "gicumbi": (-1.6216, 30.1139),
    "musanze": (-1.4985, 29.6066),
    "rulindo": (-1.7393, 29.9872),
    # South
    "gisagara": (-2.6181, 29.8436),
    "huye": (-2.5246, 29.7088),
    "kamonyi": (-2.0094, 29.9024),
    "muhanga": (-1.9549, 29.7227),
    "nyamagabe": (-2.4114, 29.4699),
    "nyanza": (-2.3359, 29.7935),
    "nyaruguru": (-2.6948, 29.5169),
    "ruhango": (-2.1936, 29.7718),
    # East
    "bugesera": (-2.2398, 30.1502),
    "gatsibo": (-1.6191, 30.4454),
    "kayonza": (-1.8451, 30.6420),
    "kirehe": (-2.2344, 30.7103),
    "ngoma": (-2.1830, 30.4572),
    "nyagatare": (-1.3382, 30.3799),
    "rwamagana": (-1.9755, 30.3547),
    # West
    "karongi": (-2.1409, 29.3940),
    "ngororero": (-1.8778, 29.5695),
    "nyabihu": (-1.6474, 29.5105),
    "nyamasheke": (-2.3538, 29.1560),
    "rubavu": (-1.6652, 29.3303),
    "rusizi": (-2.5589, 29.0797),
    "rutsiro": (-1.9089, 29.3246),
}

# River points for flood data: the GloFAS cell (0.05 deg, ~5 km) with the
# highest mean discharge inside each district, ranked on 20 Apr - 3 May 2024
# (long rains) from Open-Meteo's flood API. Lake Kivu cells (elevation
# 1455-1470 m) are excluded: district boundaries extend into the lake and
# lake cells are not rivers. Nyarugenge holds no river cell, so it uses the
# Nyabarongo cell just south of it. GloFAS models large rivers; districts
# whose point carries under ~10 m3/s (e.g. Gakenke, Huye, Rwamagana,
# Rutsiro) have no large river, so flash floods there are not covered.
RIVER_POINTS: dict[str, tuple[float, float]] = {
    # Kigali
    "gasabo": (-1.925, 30.025),  # ~25 m3/s
    "kicukiro": (-2.025, 30.125),  # ~459 m3/s
    "nyarugenge": (-2.075, 30.075),  # ~456 m3/s
    # North
    "burera": (-1.475, 29.725),  # ~21 m3/s
    "gakenke": (-1.725, 29.725),  # ~5 m3/s
    "gicumbi": (-1.825, 30.225),  # ~8 m3/s
    "musanze": (-1.575, 29.625),  # ~96 m3/s
    "rulindo": (-1.825, 30.025),  # ~20 m3/s
    # South
    "gisagara": (-2.475, 29.925),  # ~109 m3/s
    "huye": (-2.425, 29.675),  # ~5 m3/s
    "kamonyi": (-2.075, 29.975),  # ~452 m3/s
    "muhanga": (-1.875, 29.775),  # ~277 m3/s
    "nyamagabe": (-2.225, 29.525),  # ~87 m3/s
    "nyanza": (-2.275, 29.925),  # ~134 m3/s
    "nyaruguru": (-2.775, 29.625),  # ~50 m3/s
    "ruhango": (-2.175, 29.925),  # ~142 m3/s
    # East
    "bugesera": (-2.325, 30.325),  # ~480 m3/s
    "gatsibo": (-1.475, 30.675),  # ~855 m3/s
    "kayonza": (-1.975, 30.775),  # ~856 m3/s
    "kirehe": (-2.075, 30.825),  # ~855 m3/s
    "ngoma": (-2.325, 30.425),  # ~486 m3/s
    "nyagatare": (-1.075, 30.425),  # ~875 m3/s
    "rwamagana": (-1.875, 30.275),  # ~5 m3/s
    # West
    "karongi": (-2.075, 29.575),  # ~94 m3/s
    "ngororero": (-1.775, 29.625),  # ~132 m3/s
    "nyabihu": (-1.725, 29.625),  # ~268 m3/s
    "nyamasheke": (-2.375, 29.125),  # ~73 m3/s
    "rubavu": (-1.725, 29.275),  # ~31 m3/s
    "rusizi": (-2.675, 28.925),  # ~444 m3/s
    "rutsiro": (-1.925, 29.325),  # ~8 m3/s
}
