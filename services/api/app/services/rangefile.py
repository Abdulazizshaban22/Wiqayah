from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, Tuple
import os

@dataclass
class RangeResult:
    status: int
    headers: dict
    body: bytes

def parse_range(range_header: str, size: int) -> Optional[Tuple[int,int]]:
    if not range_header or not range_header.startswith("bytes="):
        return None
    spec = range_header.replace("bytes=", "", 1).strip()
    if "," in spec:
        spec = spec.split(",",1)[0].strip()
    if "-" not in spec:
        return None
    start_s, end_s = spec.split("-",1)
    start_s = start_s.strip()
    end_s = end_s.strip()

    if start_s == "":
        try:
            suffix = int(end_s)
        except:
            return None
        suffix = max(0, suffix)
        if suffix == 0:
            return None
        start = max(0, size - suffix)
        end = size - 1
        return (start, end)

    try:
        start = int(start_s)
    except:
        return None

    if end_s == "":
        end = size - 1
    else:
        try:
            end = int(end_s)
        except:
            return None

    start = max(0, min(start, size-1))
    end = max(start, min(end, size-1))
    return (start, end)

def read_range(path: str, range_header: Optional[str]) -> RangeResult:
    size = os.stat(path).st_size
    r = parse_range(range_header or "", size)
    headers = {"Accept-Ranges":"bytes"}
    if not r:
        with open(path, "rb") as f:
            data = f.read()
        headers["Content-Length"] = str(len(data))
        return RangeResult(status=200, headers=headers, body=data)

    start, end = r
    length = end - start + 1
    with open(path, "rb") as f:
        f.seek(start)
        data = f.read(length)
    headers.update({
        "Content-Range": f"bytes {start}-{end}/{size}",
        "Content-Length": str(len(data))
    })
    return RangeResult(status=206, headers=headers, body=data)
