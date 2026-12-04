"""Retrieve three licensed, national annual economic series for Greece only."""
import argparse, hashlib, json, math, pathlib, urllib.request

SERIES = {
    "NE.GDI.TOTL.CD": ("Gross capital formation", "current USD", "Country official statistics, OECD national accounts, World Bank staff estimates"),
    "NV.IND.MANF.ZS": ("Manufacturing value added", "% GDP", "Country official statistics, central banks, World Bank staff estimates"),
    "FS.AST.PRVT.GD.ZS": ("Domestic credit to private sector", "% GDP", "IMF International Financial Statistics, World Development Indicators, OECD national accounts"),
}
TERMS = "https://www.worldbank.org/ext/en/legal/terms-conditions/datasets"
MAX_BYTES = 2 * 1024 * 1024

def parse(payload, code):
    if code not in SERIES or not isinstance(payload, list) or len(payload) != 2:
        raise ValueError("unexpected response")
    meta, records = payload
    if not isinstance(meta, dict) or int(meta.get("pages", 0)) != 1 or int(meta.get("page", 0)) != 1:
        raise ValueError("incomplete page")
    if not isinstance(records, list) or int(meta.get("total", -1)) != len(records):
        raise ValueError("incomplete records")
    seen, values, missing = set(), [], []
    for r in records:
        if r.get("countryiso3code") != "GRC" or r.get("indicator", {}).get("id") != code:
            raise ValueError("unexpected country or indicator")
        y = int(r["date"])
        if not 1960 <= y <= 2026 or y in seen:
            raise ValueError("unexpected or repeated year")
        seen.add(y)
        v = r["value"]
        if v is None:
            missing.append(y)
            continue
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError("non-numeric observation")
        values.append({"year": y, "value": v})
    if not values:
        raise ValueError("no observations")
    label, unit, providers = SERIES[code]
    return {"indicator": code, "label": label, "unit": unit,
            "attribution": "The World Bank: World Development Indicators: " + providers,
            "source": "https://data.worldbank.org/indicator/" + code + "?locations=GR",
            "license": "CC BY 4.0", "terms": TERMS,
            "lastupdated": meta.get("lastupdated"),
            "observations": sorted(values, key=lambda x: x["year"]),
            "missing_years": sorted(missing),
            "unreturned_years": sorted(set(range(1960, 2027)) - seen)}

def collect(code):
    url = "https://api.worldbank.org/v2/country/GRC/indicator/" + code + "?date=1960:2026&format=json&per_page=100&source=2"
    req = urllib.request.Request(url, headers={"User-Agent": "Atlas-of-Power/1.0"})
    with urllib.request.urlopen(req, timeout=40) as response:
        if not response.geturl().startswith("https://api.worldbank.org/"):
            raise ValueError("unexpected response host")
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("response exceeds limit")
    result = parse(json.loads(raw), code)
    result["response_sha256"] = hashlib.sha256(raw).hexdigest()
    result["api"] = url
    return result

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="docs/wdi-data.json")
    args = p.parse_args()
    series = [collect(code) for code in SERIES]
    output = {"schema": 1, "country": "GRC", "scope": "national annual aggregates, not individual wealth or influence",
              "transformations": "Greece only; annual observations; null values separated; sorted by year",
              "series": series}
    target = pathlib.Path(args.out)
    temp = target.with_suffix(".tmp")
    temp.write_text(json.dumps(output, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temp.replace(target)
    print(json.dumps({s["indicator"]: {"observations":len(s["observations"]), "first":s["observations"][0]["year"], "last":s["observations"][-1]["year"], "sha256":s["response_sha256"]} for s in series}, indent=2))
if __name__ == "__main__":
    main()
