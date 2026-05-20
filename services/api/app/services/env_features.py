from __future__ import annotations
from typing import Dict, Any, List, Tuple
import json
from pathlib import Path

def _bbox_from_polygon(poly_coords: List[List[float]]) -> Tuple[float,float,float,float]:
    xs = [c[0] for c in poly_coords]
    ys = [c[1] for c in poly_coords]
    return (min(xs), min(ys), max(xs), max(ys))

def point_in_bbox(lon: float, lat: float, bbox: Tuple[float,float,float,float]) -> bool:
    minx, miny, maxx, maxy = bbox
    return (minx <= lon <= maxx) and (miny <= lat <= maxy)

def load_env_layers() -> List[Dict[str, Any]]:
    base = Path(__file__).resolve().parent.parent / "data" / "env_layers"
    layers = []
    if not base.exists():
        return layers
    for p in sorted(base.glob("*.geojson")):
        try:
            gj = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        layers.append({"id": p.stem, "geojson": gj})
    return layers

def compute_static_env_vector(lon: float, lat: float) -> Dict[str, float]:
    """Static env features for a point.
    v1: coastal_exposure derived from demo overlay bbox.
    Extend later: rainfall_index, wind_index, soil_salinity, sea_distance_km, etc.
    """
    feats = {"coastal_exposure": 0.0}
    for layer in load_env_layers():
        if "coastal" not in layer["id"]:
            continue
        gj = layer["geojson"]
        for f in gj.get("features", []):
            geom = f.get("geometry", {})
            if geom.get("type") != "Polygon":
                continue
            ring = geom.get("coordinates", [[]])[0]
            if not ring:
                continue
            bbox = _bbox_from_polygon(ring)
            if point_in_bbox(lon, lat, bbox):
                feats["coastal_exposure"] = 1.0
    return feats
