from __future__ import annotations
import os, sqlite3
from functools import lru_cache
from typing import Optional, Tuple

# MBTiles: tiles(zoom_level, tile_column, tile_row, tile_data) where tile_row follows TMS (y flipped)
# See Mapbox MBTiles spec.

@lru_cache(maxsize=4)
def _open_db(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(path, check_same_thread=False)
    return con

def _tms_y(z: int, y: int) -> int:
    return (2**z - 1 - y)

def get_tile(path: str, z: int, x: int, y: int) -> Optional[bytes]:
    if not path or not os.path.exists(path):
        return None
    con = _open_db(path)
    ty = _tms_y(z, y)
    cur = con.cursor()
    cur.execute("SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=? LIMIT 1", (z, x, ty))
    row = cur.fetchone()
    if not row:
        return None
    return row[0]
