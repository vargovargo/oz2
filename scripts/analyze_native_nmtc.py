#!/usr/bin/env python3
"""
NMTC on Native land, Native-owned CDEs and Native CDFIs, against the 2027 designations.

    → data/native_nmtc.json   (shown at /native)

Inputs
------
  data/nmtc_projects.parquet, data/nmtc_notes.parquet   ingest_nmtc_projects.py
  data/oz2_tracts.parquet                               ingest_designated_tracts.py
  data/oz1_overlap.parquet                              ingest_oz1_tracts.py (former OZ 1.0 flag)
  data/native_lands.parquet                             ingest_native_lands.py (lens via native_rules.py)
  data/cdfis_certified.parquet                          ingest_native_cdfis.py
  data/native_investment_cases.yaml                     hand-curated cases, keyed to NMTC project IDs

Native-owned CDEs are listed by hand in native_rules.py (the NMTC file has no ownership flag). They are matched
at the financial-note level, so co-investments in deals led by another CDE count.
"""

import json
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"
sys.path.insert(0, str(Path(__file__).parent))
import native_rules as R  # noqa: E402

NATIVE_OWNED = R.NATIVE_OWNED_CDES
NATIVE_FOCUSED = R.NATIVE_FOCUSED_CDES


def r1(x) -> float:
    return round(float(x), 1)


def main() -> None:
    proj = pd.read_parquet(DATA / "nmtc_projects.parquet")
    notes = pd.read_parquet(DATA / "nmtc_notes.parquet")
    oz = pd.read_parquet(DATA / "oz2_tracts.parquet")[["geoid", "state_name", "county_name", "is_rural", "is_designated"]]
    oz1 = pd.read_parquet(DATA / "oz1_overlap.parquet")
    oz1_col = next(c for c in ["is_oz1", "oz1"] if c in oz1.columns)
    oz = oz.merge(oz1[["geoid", oz1_col]].rename(columns={oz1_col: "is_oz1"}), on="geoid", how="left")
    nl = R.add_flags(pd.read_parquet(DATA / "native_lands.parquet"))[
        ["geoid", "native_land", "native_pop", "federal_name", "native_area_name"]]
    t = oz.merge(nl, on="geoid", how="left")
    t["eligible"] = True
    for c in ["is_designated", "is_rural", "is_oz1", "native_land", "native_pop"]:
        t[c] = t[c].fillna(False).astype(bool)

    P = proj.merge(t, on="geoid", how="left")
    for c in ["eligible", "is_designated", "is_rural", "is_oz1", "native_land", "native_pop"]:
        P[c] = P[c].fillna(False).astype(bool)
    P["place"] = P.federal_name.fillna(P.native_area_name)
    P.loc[P.place.isna() & P.native_land & P.geoid.str.startswith("15"), "place"] = "Hawaiian Home Land (unnamed)"

    # ---- Native-owned and Native-focused CDEs (note level) ------------------------------
    N = notes.merge(P[["project_id", "eligible", "is_designated", "native_land", "native_pop", "place",
                       "city", "total_cost"]], on="project_id", how="left")
    cdes = []
    for name, note in {**NATIVE_OWNED, **NATIVE_FOCUSED}.items():
        s = N[N.cde == name]
        pids = s.project_id.unique()
        pp = P[P.project_id.isin(pids)]
        d = pp[pp.is_designated]
        cdes.append({
            "name": name, "note": note, "native_owned": name in NATIVE_OWNED,
            "projects": int(len(pp)), "usd": int(s.qlici.sum()),
            "years": [int(s.year.min()), int(s.year.max())],
            "led": int((pp.lead_cde == name).sum()),
            "states": sorted(pp.state.dropna().unique().tolist()),
            "projects_native_land": int(pp.native_land.sum()),
            "projects_designated": int(len(d)),
            "usd_designated": int(s[s.is_designated].qlici.sum()),
            "projects_designated_native": int((d.native_land | d.native_pop).sum()),
        })

    # ---- Every NMTC project on Native land -------------------------------------------
    land = P[P.native_land].copy()
    cols = ["project_id", "geoid", "place", "city", "state", "year", "cdes", "n_cdes", "qlici", "total_cost",
            "qalicb_type", "purposes", "is_designated", "is_rural", "is_oz1"]
    land_rows = (land.sort_values(["is_designated", "state", "place", "year"], ascending=[False, True, True, True])[cols]
                 .assign(qlici=lambda x: x.qlici.round(0).astype(int),
                         total_cost=lambda x: x.total_cost.fillna(0).round(0).astype(int),
                         year=lambda x: x.year.astype(int),
                         place=lambda x: x.place.fillna(""), purposes=lambda x: x.purposes.fillna("")))
    land_tracts = land.groupby("geoid").agg(d=("is_designated", "first"))
    by_res = (land.groupby("place").agg(projects=("project_id", "size"), usd=("qlici", "sum"),
                                        tracts=("geoid", "nunique"),
                                        designated_tracts=("geoid", lambda g: int(t.loc[t.geoid.isin(g) & t.is_designated, "geoid"].nunique())),
                                        states=("state", lambda s: sorted(s.unique())))
              .reset_index().sort_values("usd", ascending=False))
    pop_only = P[P.native_pop & ~P.native_land]

    # Land tracts in the eligible pool: designated with vs without any NMTC project
    lt = t[t.native_land]
    has = lt.geoid.isin(land.geoid)
    contrast = {
        "with_nmtc": {"eligible": int(has.sum()), "designated": int(lt[has].is_designated.sum())},
        "without_nmtc": {"eligible": int((~has).sum()), "designated": int(lt[~has].is_designated.sum())},
    }

    # Lead CDEs on designated Native land (who actually did these deals)
    dl = land[land.is_designated]
    leads = (N[N.project_id.isin(dl.project_id)].groupby("cde")
             .agg(projects=("project_id", "nunique"), usd=("qlici", "sum")).reset_index()
             .sort_values("usd", ascending=False))

    # ---- Native CDFIs ---------------------------------------------------------------
    c = pd.read_parquet(DATA / "cdfis_certified.parquet")
    c = c[c.native].merge(t[["geoid", "is_designated", "native_land"]], on="geoid", how="left")
    c["is_designated"] = c.is_designated.fillna(False).astype(bool)
    cdfi_names = set(c.name)
    cdfi_as_cde = sorted(cdfi_names & set(notes.cde))
    hq_desig = c[c.is_designated].sort_values(["state", "name"])

    # ---- Hand-curated cases ---------------------------------------------------------
    cases = yaml.safe_load((DATA / "native_investment_cases.yaml").read_text())
    pidx = P.set_index("project_id")
    for k in cases:
        k["tracts"] = []
        for pid in k.get("nmtc_project_ids") or []:
            if pid not in pidx.index:
                raise SystemExit(f"case {k['id']}: NMTC project {pid} not in data")
            r = pidx.loc[pid]
            k["tracts"].append({"project_id": pid, "geoid": r.geoid, "year": int(r.year), "qlici": int(r.qlici),
                                "total_cost": int(r.total_cost) if pd.notna(r.total_cost) else None,
                                "cdes": r.cdes, "designated": bool(r.is_designated), "rural": bool(r.is_rural),
                                "oz1": bool(r.is_oz1), "eligible": bool(r.eligible)})
        g = {x["geoid"] for x in k["tracts"]}
        # None when no project tract is on the eligible list (e.g. a CDFI Fund geocoding error)
        k["designated"] = bool(t.loc[t.geoid.isin(g), "is_designated"].any()) if t.geoid.isin(g).any() else None

    out = {
        "source": "CDFI Fund NMTC Public Data Release, FY 2025 (investments 2001-2023)",
        "years": [int(proj.year.min()), int(proj.year.max())],
        "national": {"projects": int(len(proj)), "usd": int(proj.qlici.sum()), "multi_cde": int(proj.multi_cde.sum())},
        "native_cdes": cdes,
        "native_cdfis_as_cde": cdfi_as_cde,
        "land": {
            "projects": int(len(land)), "usd": int(land.qlici.sum()), "tracts": int(land.geoid.nunique()),
            "tracts_designated": int(land_tracts.d.sum()),
            "projects_designated": int(land.is_designated.sum()), "usd_designated": int(land[land.is_designated].qlici.sum()),
            "projects_oz1_lost": int((land.is_oz1 & ~land.is_designated).sum()),
            "contrast": contrast,
            "rows": land_rows.to_dict(orient="records"),
            "by_reservation": [{**r, "usd": int(r["usd"])} for r in by_res.to_dict(orient="records")],
            "lead_cdes_designated": [{"cde": r.cde, "projects": int(r.projects), "usd": int(r.usd)} for r in leads.itertuples()],
        },
        "pop_only": {"projects": int(len(pop_only)), "usd": int(pop_only.qlici.sum()),
                     "projects_designated": int(pop_only.is_designated.sum()),
                     "usd_designated": int(pop_only[pop_only.is_designated].qlici.sum())},
        "cdfis": {
            "native": int(len(c)), "hq_designated": int(len(hq_desig)),
            "hq_designated_list": hq_desig[["name", "cdfi_type", "city", "state", "aiannh_name", "website"]]
            .rename(columns={"aiannh_name": "area"}).fillna("").to_dict(orient="records"),
        },
        "cases": cases,
    }
    (DATA / "native_nmtc.json").write_text(json.dumps(out, indent=1, default=str, allow_nan=False))
    L = out["land"]
    print(f"Native land: {L['projects']} projects ${L['usd']/1e6:.0f}M in {L['tracts']} tracts; "
          f"{L['tracts_designated']} tracts designated ({L['projects_designated']} projects, ${L['usd_designated']/1e6:.0f}M)")
    print("contrast", contrast)
    for x in cdes:
        print(f"  {x['name']}: {x['projects']} proj ${x['usd']/1e6:.0f}M led {x['led']}, native land {x['projects_native_land']}, "
              f"designated {x['projects_designated']} (${x['usd_designated']/1e6:.0f}M)")
    print("Native CDFIs that are NMTC allocatees:", cdfi_as_cde)
    print("pop-only:", out["pop_only"])
    for k in cases:
        print(" case", k["id"], k["designated"], [(x["project_id"], x["designated"]) for x in k["tracts"]])


if __name__ == "__main__":
    main()
