"""Washington OZ 2.0 nomination narratives -> data/pipeline/wa_oz2_narratives.csv

WA Commerce's public "Summary OZ Dashboard" (ArcGIS item 8646d648e13347d48bd0792026cb9582)
draws on the hosted layer WA_OZ_2026. Each tract row carries `narr_summary`, the narrative
summary from the local application, and `Nominated` (Yes/No). This pulls every tract with a
non-empty narrative and joins Treasury's certified designation flag.

Re-runnable. Needs services.arcgis.com on the network allowlist.
"""
from pathlib import Path
import datetime as dt

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
LAYER = ("https://services.arcgis.com/OFLoAuBVGIvEnc5O/arcgis/rest/services/"
         "OZ_hubsite_map/FeatureServer/0/query")
DASHBOARD = ("https://commercehub.maps.arcgis.com/apps/dashboards/"
             "8646d648e13347d48bd0792026cb9582")
FIELDS = ["GEOID", "NAMELSADC", "r_stt_s", "TribalName_n", "Nominated", "narr_summary"]
OUT = ROOT / "data" / "pipeline" / "wa_oz2_narratives.csv"


def fetch() -> pd.DataFrame:
    rows, offset = [], 0
    while True:
        r = requests.get(LAYER, params={
            "where": "narr_summary IS NOT NULL", "outFields": ",".join(FIELDS),
            "returnGeometry": "false", "orderByFields": "GEOID",
            "resultOffset": offset, "resultRecordCount": 1000, "f": "json"}, timeout=60)
        r.raise_for_status()
        d = r.json()
        if "error" in d:
            raise RuntimeError(d["error"])
        rows += [f["attributes"] for f in d["features"]]
        if not d.get("exceededTransferLimit"):
            break
        offset += len(d["features"])
    return pd.DataFrame(rows)


def main() -> None:
    df = fetch()
    df["narr_summary"] = df["narr_summary"].fillna("").str.strip()
    df = df[df["narr_summary"].str.len() > 0].copy()
    df = df.rename(columns={"GEOID": "geoid", "NAMELSADC": "county", "r_stt_s": "rural_status",
                            "TribalName_n": "tribal_name", "Nominated": "wa_nominated",
                            "narr_summary": "narrative"})
    df["geoid"] = df["geoid"].astype(str).str.zfill(11)
    oz = pd.read_parquet(ROOT / "data" / "oz2_tracts.parquet", columns=["geoid", "is_designated"])
    df = df.merge(oz, on="geoid", how="left")
    df["narrative_chars"] = df["narrative"].str.len()
    df["source_url"] = DASHBOARD
    df["fetched"] = dt.date.today().isoformat()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.sort_values(["wa_nominated", "geoid"], ascending=[False, True]).to_csv(OUT, index=False)
    print(f"{len(df)} tracts with narratives -> {OUT.relative_to(ROOT)}")
    print(pd.crosstab(df["wa_nominated"], df["is_designated"], dropna=False))


if __name__ == "__main__":
    main()
