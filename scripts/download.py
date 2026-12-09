"""Download every raw source and record URL, date and SHA-256 in data/raw/manifest.csv.

    python scripts/download.py            # fetch only what is missing
    python scripts/download.py --force    # re-fetch everything

Uses the system `curl` rather than Python's HTTP client: the TWDB server's
certificate chain does not verify with Python's bundle here, but does with
curl's. Certificate checking is never disabled.
"""
import argparse
import csv
import datetime as dt
import hashlib
import html
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlencode, urljoin

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
MANIFEST = RAW / "manifest.csv"

TWDB = "https://www3.twdb.texas.gov/apps/reports/"
TWDB_VIEWER = TWDB + "Views/Report/ViewReport.aspx"
CLIMDIV = "https://www.ncei.noaa.gov/pub/data/cirs/climdiv/"
CENSUS = "https://www2.census.gov/programs-surveys/popest/"
TIGER = "https://www2.census.gov/geo/tiger/"
# Counties, main roads, cities, and lakes in Garza, Kent, Lubbock, Hutchinson, Moore and Potter
MAP_FILES = ["GENZ2024/shp/cb_2024_us_county_500k.zip",
             "TIGER2024/PRISECROADS/tl_2024_48_prisecroads.zip",
             "TIGER2024/PLACE/tl_2024_48_place.zip",
             *(f"TIGER2024/AREAWATER/tl_2024_48{c}_areawater.zip"
               for c in ("169", "263", "303", "233", "341", "375"))]
REPORT_YEARS = range(2016, 2025)  # years offered by TWDB's GPCD and connection reports


def curl(url, *extra, data=None):
    cmd = ["curl", "-sS", "--fail", "--retry", "2", "-m", "400", url, *extra]
    if data is not None:
        cmd += ["--data-binary", "@-"]
    done = subprocess.run(cmd, input=data, capture_output=True)
    if done.returncode:
        raise RuntimeError(f"{url}: {done.stderr.decode().strip()}")
    return done.stdout


class TwdbReport:
    """Drives TWDB's web report viewer: open report, pick parameters, export CSV."""

    PARAM = "rptViewer$ctl08$ctl{:02d}$ddValue"  # dropdowns are numbered 3, 5, 7...

    def __init__(self, report):
        self.cookies = {}
        self._request(TWDB + report)  # the server keeps the chosen report in the session
        self.page = self._request(TWDB_VIEWER).decode("utf-8", "replace")

    def _request(self, url, data=None):
        cookie = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
        raw = curl(url, "-i", "-H", f"Cookie: {cookie}", data=data)
        head, _, body = raw.partition(b"\r\n\r\n")
        for k, v in re.findall(rb"(?im)^set-cookie: ([^=]+)=([^;\r]*)", head):
            self.cookies[k.decode()] = v.decode()
        return body

    def _post(self, **fields):
        form = {}
        for tag in re.findall(r"<input[^>]*>", self.page):
            name, value = re.search(r'name="([^"]+)"', tag), re.search(r'value="([^"]*)"', tag)
            if name and 'type="hidden"' in tag:
                form[html.unescape(name[1])] = html.unescape(value[1]) if value else ""
        form.update(self.chosen, **fields)
        self.page = self._request(TWDB_VIEWER, urlencode(form).encode()).decode("utf-8", "replace")

    def csv(self, *labels):
        """Select each dropdown by its visible label, in order, then export."""
        self.chosen = {}
        for i, label in enumerate(labels):
            name = self.PARAM.format(3 + 2 * i)
            select = re.search(
                rf'<select name="{re.escape(name)}".*?</select>', self.page, re.S)
            options = {html.unescape(t).strip(): v for v, t in
                       re.findall(r'<option[^>]*value="([^"]*)">([^<]*)', select[0])}
            self.chosen[name] = options[label]
            if i < len(labels) - 1:  # later dropdowns fill in after this one is set
                self._post(__EVENTTARGET=name)
        if labels:
            self._post(**{"rptViewer$ctl08$ctl00": "View Report"})
        export = re.search(r'"ExportUrlBase":"([^"]+)"', self.page)
        if not export:
            raise RuntimeError("TWDB viewer returned no export link")
        path = export[1].encode().decode("unicode_escape")
        return self._request(urljoin(TWDB_VIEWER, path) + "CSV")


def climdiv(index):
    """NOAA renames these files with each monthly update, so look up the current one."""
    listing = curl(CLIMDIV, "-L").decode()
    name = max(re.findall(rf"climdiv-{index}dv-v[\d.]+-\d{{8}}", listing))
    return CLIMDIV + name, curl(CLIMDIV + name, "-L")


def direct(url):
    return lambda: (url, curl(url, "-L"))


def twdb(report, *labels):
    def fetch():
        shown = f"{TWDB}{report}" + (f" [{' / '.join(labels)}]" if labels else "")
        return shown, TwdbReport(report).csv(*labels)
    return fetch


def sources():
    yield "twdb/intake_region_o.csv", b"Total_Intake", twdb("WU_REP/HistoricalMunicipal", "O")
    yield "twdb/survey_status.csv", b"PWSCode", twdb("WU_REP/SurveyStatus_PriorThreeYears")
    for y in REPORT_YEARS:
        yield (f"twdb/gpcd_lubbock_{y}.csv", b"GPCD",
               twdb("WU_REP/SumFinal_WUG_Entity_Detail_2016_and_current", "Lubbock", str(y)))
        yield (f"twdb/connections_{y}.csv", b"Single_Family_Connections",
               twdb("WU_REP/PWS_Categorical_Connections_and_Volumes", str(y)))
    end = dt.date.today().isoformat()
    yield "noaa/lubbock_monthly.csv", b"USW00023042", direct(
        "https://www.ncei.noaa.gov/access/services/data/v1?dataset=global-summary-of-the-month"
        f"&stations=USW00023042&startDate=1950-01-01&endDate={end}"
        "&dataTypes=TAVG,TMAX,TMIN,PRCP&units=standard&format=csv")
    for index in ("pdsi", "phdi", "sp12"):
        yield f"noaa/climdiv_{index}.txt", b"4101", lambda index=index: climdiv(index)
    yield "census/sub-est1990s_tx.txt", b"Lubbock", direct(
        CENSUS + "tables/1990-2000/2000-subcounties-evaluation-estimates/sc2000f_tx.txt")
    yield "census/sub-est00int.csv", b"Lubbock city", direct(
        CENSUS + "datasets/2000-2010/intercensal/cities/sub-est00int.csv")
    yield "census/sub-est2020int.csv", b"Lubbock city", direct(
        CENSUS + "datasets/2010-2020/intercensal/cities/sub-est2020int.csv")
    yield "census/sub-est2025.csv", b"Lubbock city", direct(
        CENSUS + "datasets/2020-2025/cities/totals/sub-est2025.csv")
    for path in MAP_FILES:
        yield f"census/map/{path.split('/')[-1]}", b"PK", direct(TIGER + path)
    yield "plan/RegionO_2026_RWP.pdf", b"%PDF", direct(
        "https://www.twdb.texas.gov/waterplanning/rwp/plans/2026/O/RegionO_2026_RWP.pdf")
    yield "plan/lubbock_2026_bond_pos.pdf", b"%PDF", direct(
        "https://www.stephens.com/uploads/shared/transactions-pdf/"
        "Lubbock-W-WW-Syst-Rev-Impr-Ref-Bds-Ser-2026-POS-Final-for-posting.pdf")


def read_manifest():
    if not MANIFEST.exists():
        return {}
    with MANIFEST.open(newline="") as f:
        return {row["file"]: row for row in csv.DictReader(f)}


def write_manifest(rows):
    with MANIFEST.open("w", newline="") as f:
        out = csv.DictWriter(f, ["file", "url", "downloaded_utc", "bytes", "sha256"])
        out.writeheader()
        out.writerows(rows[k] for k in sorted(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="re-download existing files")
    force = parser.parse_args().force
    manifest, failed = read_manifest(), []
    for name, marker, fetch in sources():
        path = RAW / name
        if path.exists() and name in manifest and not force:
            continue
        try:
            url, body = fetch()
            # Some servers return an HTML error page with status 200.
            if marker not in body:
                raise RuntimeError(f"unexpected content (no {marker!r})")
        except (RuntimeError, KeyError, TypeError, ValueError) as err:
            failed.append(name)
            print(f"FAILED {name}: {err!r}", file=sys.stderr)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        manifest[name] = {
            "file": name, "url": url, "bytes": len(body),
            "downloaded_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "sha256": hashlib.sha256(body).hexdigest()}
        write_manifest(manifest)
        print(f"ok {name} ({len(body):,} bytes)")
    if failed:
        sys.exit(f"{len(failed)} download(s) failed")


if __name__ == "__main__":
    main()
