"""Sentinel-2 L2A built-up change at a point, via Microsoft Planetary Computer (STAC search + crop API).
Per year: up to 3 least-cloudy scenes, May-September, cloud < 20%. Indices per pixel:
NDBI = (B11 - B08) / (B11 + B08) (Zha et al. 2003), NDVI = (B08 - B04) / (B08 + B04).
Built score = (NDBI - NDVI) / 2. Change = [median score in a 40 m disc, after - before]
minus [the same in a 60-200 m ring], so scene-wide differences (season, sensor) cancel."""
import io, math, requests, numpy as np, rasterio, functools, time
S = requests.Session()
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
CROP = "https://planetarycomputer.microsoft.com/api/data/v1/item/crop/{bbox}.tif"
def _get(u, **kw):
    for a in range(4):
        try:
            r = S.request(kw.pop("method", "GET") if False else ("POST" if "json" in kw else "GET"), u, timeout=90, **kw)
            if r.status_code == 200: return r
            if r.status_code in (429, 500, 502, 503, 504): time.sleep(4 * (a + 1)); continue
            return None
        except Exception: time.sleep(4 * (a + 1))
    return None
@functools.lru_cache(maxsize=4096)
def scenes(lat, lon, year, n=3):
    year = max(2017, min(year, 2025))
    r = _get(STAC, json={"collections": ["sentinel-2-l2a"], "intersects": {"type": "Point", "coordinates": [lon, lat]},
        "datetime": f"{year}-05-01/{year}-09-30", "query": {"eo:cloud_cover": {"lt": 20}}, "limit": 50})
    if not r: return ()
    f = sorted(r.json().get("features", []), key=lambda x: x["properties"].get("eo:cloud_cover", 99))
    return tuple((x["id"], x["properties"]["datetime"][:10]) for x in f[:n])
def bbox(lat, lon, half_m=220):
    dlat = half_m / 111320; dlon = half_m / (111320 * math.cos(math.radians(lat)))
    return f"{lon-dlon:.6f},{lat-dlat:.6f},{lon+dlon:.6f},{lat+dlat:.6f}"
def score_map(item, lat, lon):
    r = _get(CROP.format(bbox=bbox(lat, lon)), params={"collection": "sentinel-2-l2a", "item": item, "assets": ["B04", "B08", "B11", "SCL"], "max_size": 64})
    if not r: return None
    with rasterio.MemoryFile(r.content) as m, m.open() as d:
        a = d.read().astype("float32")
    b4, b8, b11, scl = a[0], a[1], a[2], a[3]
    ok = ~np.isin(scl, [0, 1, 3, 8, 9, 10, 11])  # drop no-data, saturated, cloud shadow, clouds, cirrus, snow
    ndbi = (b11 - b8) / np.maximum(b11 + b8, 1); ndvi = (b8 - b4) / np.maximum(b8 + b4, 1)
    s = (ndbi - ndvi) / 2; s[~ok] = np.nan
    return s
def masks(shape, half_m=220):
    h, w = shape; yy, xx = np.mgrid[0:h, 0:w]
    px = 2 * half_m / w; d = np.hypot((xx - (w - 1) / 2) * px, (yy - (h - 1) / 2) * px)
    return d <= 40, (d >= 60) & (d <= 200)
def year_score(lat, lon, year):
    maps = [m for m in (score_map(i, lat, lon) for i, _ in scenes(round(lat, 5), round(lon, 5), year)) if m is not None]
    if not maps: return None
    shp = min(m.shape for m in maps); maps = [m[:shp[0], :shp[1]] for m in maps]
    med = np.nanmedian(np.stack(maps), axis=0); disc, ring = masks(med.shape)
    return float(np.nanmedian(med[disc])), float(np.nanmedian(med[ring])), len(maps)
def change(lat, lon, y0, y1):
    a, b = year_score(lat, lon, y0), year_score(lat, lon, y1)
    if not a or not b or any(np.isnan(v) for v in a[:2] + b[:2]): return None
    return {"disc0": a[0], "ring0": a[1], "disc1": b[0], "ring1": b[1], "n0": a[2], "n1": b[2],
            "delta_local": (b[0] - a[0]) - (b[1] - a[1]), "delta_disc": b[0] - a[0]}
