"""Build web/public/map.json: the real geography behind the 3D map.

Counties, roads, cities and lakes come from the U.S. Census Bureau. Well fields, pipelines and Lake 7
were traced by hand from maps in the 2026 regional water plan, so they are accurate to about a mile.
Positions are in miles east (x) and north (y) of downtown Lubbock.
"""
import json
import math
from pathlib import Path

import shapefile
from shapely.geometry import LineString, box, shape
from shapely import transform as reshape
from shapely.ops import linemerge, unary_union

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "census" / "map"
CENTER = (-101.8552, 33.5779)  # longitude, latitude
BOUNDS = box(-103.1, 32.92, -100.48, 36.07)
CITIES = ["Lubbock", "Amarillo", "Plainview", "Canyon", "Borger", "Pampa", "Muleshoe", "Littlefield",
          "Levelland", "Post", "Slaton", "Brownfield", "Tulia", "Abernathy", "Hereford", "Dimmitt",
          "Wolfforth", "Floydada"]


def project(lon, lat):
    """Simple local projection: fine for a map about 200 miles across."""
    k = 69.17
    return ((lon - CENTER[0]) * k * math.cos(math.radians(34.4)), (lat - CENTER[1]) * k * 0.9975)


def transform(function, geometry):
    return reshape(geometry, lambda xy: [function(*p) for p in xy])


def records(name):
    for s in shapefile.Reader(str(RAW / name)).iterShapeRecords():
        yield s.record.as_dict(), shape(s.shape.__geo_interface__)


def rounded(coords, digits=2):
    return [[round(x, digits), round(y, digits)] for x, y in coords]


def rings(geometry, tolerance, digits=2):
    """Outer rings of a polygon or multipolygon, in miles."""
    flat = transform(project, geometry).simplify(tolerance)
    parts = getattr(flat, "geoms", [flat])
    return [rounded(p.exterior.coords, digits) for p in parts if p.area > 0.02]


class Figure:
    """Converts pixels on a map in the plan to miles, from one known point and the scale bar."""

    def __init__(self, pixel, lonlat, miles_per_pixel):
        self.pixel, self.origin, self.scale = pixel, project(*lonlat), miles_per_pixel

    def __call__(self, *pixels):
        return rounded([(self.origin[0] + (x - self.pixel[0]) * self.scale,
                         self.origin[1] - (y - self.pixel[1]) * self.scale) for x, y in pixels])


def plan_features():
    north = Figure((447, 356), (-101.397, 35.668), 9 / 85)  # Fig 5-8, anchored on Borger
    west = Figure((678, 713), (-102.724, 34.226), 3 / 82)  # Fig 5-4, anchored on Muleshoe
    south = Figure((200, 264), (-101.378, 33.191), 2 / 67)  # Fig 5-22, anchored on Post
    city = Figure((340, 765), (-101.8100, 33.5722), 1 / 95)  # Fig 5-18, anchored on Canyon Lake 6
    plant = city((400, 240))[0]  # North Water Treatment Plant
    aqueduct = north((340, 409), (291, 534), (241, 626), (228, 682), (226, 740))
    return {
        "plant": plant,
        "well_fields": {
            "bailey": [west((185, 690), (245, 665), (245, 712), (390, 735), (392, 790), (575, 790),
                            (600, 752), (655, 768), (690, 795), (945, 818), (945, 900), (740, 895),
                            (590, 888), (440, 868), (185, 858))],
            "roberts": [north((600, 200), (650, 190), (655, 240), (705, 240), (765, 165), (875, 165),
                              (890, 230), (890, 330), (930, 360), (900, 400), (800, 400),
                              (710, 410), (655, 385), (600, 390), (590, 330))]},
        "lake7": [city((462, 880), (482, 925), (500, 955), (525, 962), (545, 990), (568, 1003),
                       (557, 1017), (590, 1008), (640, 1010), (680, 996), (705, 985), (718, 970),
                       (730, 985), (755, 990), (770, 1005), (745, 1032), (715, 1015), (685, 1038),
                       (682, 1068), (660, 1078), (610, 1066), (560, 1050), (515, 1055), (508, 1022),
                       (542, 1018), (512, 985), (482, 962), (470, 925))],
        # "simple" marks stretches the plan doesn't map: drawn as a straight line.
        "pipes": {
            "meredith": {"path": north((371, 322), (340, 409))},
            "roberts": {"path": north((651, 295), (540, 343), (520, 352), (422, 380), (340, 409))},
            "aqueduct": {"path": aqueduct + [plant], "simple_from": len(aqueduct) - 1},
            "bailey": {"path": west((841, 883), (982, 1025)) + [[-2.9, 1.6]], "simple_from": 1},
            "alan_henry": {"path": south((848, 575), (655, 455), (540, 380), (470, 345), (244, 195),
                                         (150, 141)) + [[2.0, -2.7]], "simple_from": 5},
            "lake7": {"path": city((765, 1010), (775, 990), (775, 926), (508, 916), (388, 804),
                                   (400, 240))},
            "crmwa_expansion": {"path": north((759, 304), (657, 376), (611, 436), (568, 470),
                                              (455, 497), (424, 515), (349, 515), (312, 561),
                                              (241, 626))},
            "potable_reuse": {"path": city((385, 800), (397, 240))}},
    }


def main():
    counties, areas = [], []
    for r, g in records("cb_2024_us_county_500k.zip"):
        if r["STATEFP"] == "48" and BOUNDS.contains(g.centroid):
            counties.append({"name": r["NAME"], "rings": rings(g, 0.15),
                             "label": rounded([project(*g.centroid.coords[0])])[0]})
            areas.append(g)
    region = unary_union(areas)

    roads = {"major": [], "minor": []}
    names = {}
    for r, g in records("tl_2024_48_prisecroads.zip"):
        if g.intersects(region):
            kind = "major" if r["RTTYP"] in ("I", "U") else "minor"
            names.setdefault((kind, r["FULLNAME"]), []).append(g)
    for (kind, _), parts in names.items():
        joined = unary_union(parts)
        lines = (linemerge(joined) if joined.geom_type != "LineString" else joined).intersection(region)
        for line in getattr(lines, "geoms", [lines]):
            if isinstance(line, LineString):
                flat = transform(project, line).simplify(0.12)
                if flat.length > 1:
                    roads[kind].append(rounded(flat.coords))

    cities, lubbock = [], []
    for r, g in records("tl_2024_48_place.zip"):
        if r["NAME"] in CITIES and BOUNDS.contains(g.centroid) and r["LSAD"] == "25":
            x, y = project(float(r["INTPTLON"]), float(r["INTPTLAT"]))
            cities.append({"name": r["NAME"], "at": [round(x, 2), round(y, 2)]})
            if r["NAME"] == "Lubbock":
                lubbock = rings(g, 0.06)

    water = {"meredith": [], "alan_henry": [], "lubbock": []}
    for code, key in {"233": "meredith", "341": "meredith", "375": "meredith", "169": "alan_henry",
                      "263": "alan_henry", "303": "lubbock"}.items():
        for r, g in records(f"tl_2024_48{code}_areawater.zip"):
            near_henry = key == "alan_henry" and g.distance(shape(
                {"type": "Point", "coordinates": (-101.058, 33.053)})) < 0.03 and r["AWATER"] > 2e5
            named = (r["FULLNAME"] or "") in ("Lk Meredith", "Buffalo Springs Lk", "Lake Ransom Cyn")
            if near_henry or named:
                water[key].append(g)
    lakes = {k: rings(unary_union(v), 0.03, 3) for k, v in water.items()}

    out = {"counties": counties, "region": rings(region, 0.15), "roads": roads, "cities": cities,
           "lubbock": lubbock, "lakes": lakes, **plan_features()}
    path = ROOT / "web" / "public" / "map.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, separators=(",", ":")))
    print(f"{path.stat().st_size / 1e3:.0f} KB, {len(counties)} counties, {len(cities)} cities, "
          f"{len(roads['major'])}+{len(roads['minor'])} roads, lakes "
          f"{ {k: len(v) for k, v in lakes.items()} }")


if __name__ == "__main__":
    main()
