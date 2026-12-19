"""Sample facility list for the demo.

Coordinates are APPROXIMATE and for illustration only. A real deployment must load a
maintained, verified registry (e.g. state 108/112 dispatch data or a government facility list).
"""
import math
from typing import Dict, List

HOSPITALS: List[Dict] = [
    {"name": "Govt. Royapettah Hospital", "lat": 13.0535, "lon": 80.2630, "emergency": True},
    {"name": "Rajiv Gandhi Govt. General Hospital", "lat": 13.0814, "lon": 80.2767, "emergency": True},
    {"name": "Stanley Medical College Hospital", "lat": 13.1048, "lon": 80.2866, "emergency": True},
    {"name": "Apollo Hospitals, Greams Road", "lat": 13.0603, "lon": 80.2518, "emergency": True},
]

EMERGENCY_NUMBERS = {"national": "112", "ambulance": "108"}


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def nearest(lat: float, lon: float, k: int = 3, facilities: List[Dict] = None) -> List[Dict]:
    facs = [f for f in (facilities or HOSPITALS) if f.get("emergency", True)]
    out = []
    for f in facs:
        d = haversine_km(lat, lon, f["lat"], f["lon"])
        out.append({**f, "distance_km": round(d, 2)})
    return sorted(out, key=lambda x: x["distance_km"])[:k]


def rough_eta_min(distance_km: float, avg_kmh: float = 30.0, road_factor: float = 1.35) -> int:
    """Very rough ETA from straight-line distance. Real routing would use a road-network API."""
    return max(1, round(distance_km * road_factor / avg_kmh * 60))
