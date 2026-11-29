"""Rwanda's 30 districts and the point (lat, lon) used for each one's rain data.

Points are area-weighted centroids of the district boundaries from
geoBoundaries (RWA ADM2, source: Open Data Rwanda, CC BY 4.0); each one was
checked to fall inside its district. One point stands for a whole district,
so for large districts with varied terrain it is a rough average.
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
