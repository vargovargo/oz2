#!/usr/bin/env python3
"""
CDFI Fund NMTC Public Data Release (FY 2025 release, investments 2001-2023), full national file.

    → data/nmtc_projects.parquet   one row per project
    → data/nmtc_notes.parquet      one row per financial note (QLICI)

Why this exists alongside ingest_cdfi_counts.py
-----------------------------------------------
`data/cdfi_nmtc.parquet` (ingest_cdfi_counts.py) keeps only projects in April-eligible tracts and
only the project sheet's single CDE name. For multi-CDE projects (1,812 of 8,439) that sheet names
one allocatee and drops the rest, so a Native CDE that co-invested in a deal led by someone else is
invisible there. This ingest keeps every project nationally and rebuilds each project's full CDE
list and investment purposes from the financial-notes sheet.

Source
------
CDFI Fund, "FY 2025 NMTC Public Data Release: 2003-2023 Data File", linked from
https://www.cdfifund.gov/research-data. Sheets:
  "Financial Notes 1 - Data Set PU"   Project ID, Transaction ID, 2020 Census Tract, Origination Year,
                                       CDE Name, QLICI Amount, City, State, Zip Code,
                                       Purpose of Investment, QALICB Type, Multi-Tract QLICI
  "Projects 2 - Data Set PUBLISH.P"   Project ID, 2020 Census Tract, Metro/Non-Metro, Origination Year,
                                       CDE Name, Project QLICI Amount, Estimated Total Project Cost,
                                       City, State, Zip Code, QALICB Type, Multi-CDE, Multi-Tract Project
Tracts are 2020 geography (CDFI Fund geocodes the address the CDE reported; a multi-tract QLICI is
placed in the tract reported most often). CDE = the allocatee: leverage lenders, investors and
sub-lenders are not in the file.

Project columns
---------------
  project_id, geoid (11-digit 2020 tract), metro (bool), year (project sheet's origination year;
  first_note_year = earliest note),
  lead_cde (project sheet's CDE), cdes (all CDEs on the project's notes, '; '-joined), n_cdes,
  qlici (project QLICI $), total_cost (estimated, $), city, state, zip, qalicb_type
  (RE / NRE / SPE / CDE), purposes ('; '-joined distinct purposes), multi_cde, multi_tract, fetched_at
"""

from datetime import date
from pathlib import Path
import warnings

import pandas as pd
import requests

warnings.filterwarnings("ignore", category=UserWarning)  # openpyxl header/footer noise

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw" / "nmtc"
URL = ("https://www.cdfifund.gov/system/files/2026-08/"
       "NMTC_Public_Data_Release_includes_FY2003_FY_2023_Data_Final_08062026.xlsx")
CDE = "Community Development Entity (CDE) Name"


def download() -> Path:
    path = RAW / "nmtc_public_data_release_fy2025.xlsx"
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        r = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=180)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


def tract(s: pd.Series) -> pd.Series:
    return s.astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(11)


def main() -> None:
    path = download()
    xl = pd.ExcelFile(path)
    notes_sheet = next(s for s in xl.sheet_names if s.lower().startswith("financial notes"))
    proj_sheet = next(s for s in xl.sheet_names if s.lower().startswith("projects"))
    n = xl.parse(notes_sheet, dtype=str)
    p = xl.parse(proj_sheet, dtype=str)
    today = date.today().isoformat()

    notes = pd.DataFrame({
        "project_id": n["Project ID"],
        "transaction_id": n["Transaction ID"],
        "geoid": tract(n["2020 Census Tract"]),
        "year": pd.to_numeric(n["Origination Year"], errors="coerce").astype("Int64"),
        "cde": n[CDE].str.strip(),
        "qlici": pd.to_numeric(n["QLICI Amount"], errors="coerce"),
        "purpose": n["Purpose of Investment"].str.strip(),
        "qalicb_type": n["QALICB Type"],
        "state": n["State"],
    })

    agg = notes.groupby("project_id").agg(
        cdes=("cde", lambda s: "; ".join(sorted(s.dropna().unique()))),
        n_cdes=("cde", "nunique"),
        purposes=("purpose", lambda s: "; ".join(sorted(s.dropna().unique()))),
        first_year=("year", "min"),
    ).reset_index()

    proj = pd.DataFrame({
        "project_id": p["Project ID"],
        "geoid": tract(p["2020 Census Tract"]),
        "metro": p["Metro/Non-Metro, 2020 Census"].str.strip().eq("Metro"),
        "lead_cde": p[CDE].str.strip(),
        "qlici": pd.to_numeric(p["Project QLICI Amount"], errors="coerce"),
        "total_cost": pd.to_numeric(p["Estimated Total Project Cost"], errors="coerce"),
        "city": p["City"].str.strip(),
        "state": p["State"],
        "zip": p["Zip Code"],
        "qalicb_type": p["QALICB Type"],
        "multi_cde": p["Multi-CDE"].eq("YES"),
        "multi_tract": p["Multi-Tract Project"].eq("YES"),
        "proj_year": pd.to_numeric(p["Origination Year"], errors="coerce").astype("Int64"),
    }).merge(agg, on="project_id", how="left")
    proj["year"] = proj["proj_year"].fillna(proj["first_year"]).astype("Int64")
    proj["first_note_year"] = proj["first_year"].astype("Int64")
    proj = proj.drop(columns=["first_year", "proj_year"])
    proj["cdes"] = proj["cdes"].fillna(proj["lead_cde"])
    proj["n_cdes"] = proj["n_cdes"].fillna(1).astype(int)
    proj["fetched_at"] = today
    notes["fetched_at"] = today

    assert proj.project_id.is_unique
    proj.to_parquet(DATA / "nmtc_projects.parquet", index=False)
    notes.to_parquet(DATA / "nmtc_notes.parquet", index=False)
    print(f"nmtc_projects.parquet: {len(proj):,} projects, ${proj.qlici.sum() / 1e9:.1f}B QLICI, "
          f"{proj.year.min()}-{proj.year.max()}; {proj.multi_cde.sum():,} multi-CDE")
    print(f"nmtc_notes.parquet: {len(notes):,} notes, {notes.cde.nunique()} CDEs")


if __name__ == "__main__":
    main()
