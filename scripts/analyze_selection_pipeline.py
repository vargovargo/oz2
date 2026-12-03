#!/usr/bin/env python3
"""What led to selection, in the states whose nomination pipeline is public.

Inputs
    data/pipeline/nomination_records.parquet   ingest_arcgis_nominations.py (+ WA)
    data/pipeline/coding/coded_batch*.jsonl    narrative coding (WA, WI), optional
    data/pipeline/coding/item_key.csv
    analyze_designations.load()                tract covariates (ACS, OZ 1.0, NMTC, CRA, rural ...)

Two stages, kept separate because they are different decisions:
    1. Put forward: did any local applicant submit the tract? (full-coverage states only)
    2. Chosen: among tracts put forward, was it designated?

Full-coverage states (every application or submission is in the layer): WI, FL, AL, SC, AR, WA.
WA "put forward" = has a narrative on Commerce's dashboard (about 123 of 152 applications).
Illinois and SC also expose the state's own recommendation step and are reported separately.

Outputs
    data/pipeline/selection_analysis.json
    data/pipeline/selection_tracts.parquet   one row per eligible tract in the six states
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from analyze_designations import load  # noqa: E402

P = ROOT / "data" / "pipeline"
FULL = {"WI": "wi_wedc_applications", "FL": "fl_public_input", "AL": "al_adeca_submissions",
        "SC": "sc_commerce_tracts", "AR": "ar_aedc_nominations", "WA": "wa_commerce_dashboard"}
COVARS = ["poverty_rate", "mfi_ratio", "pop", "log_density", "unemp_rate", "pct_ba_plus",
          "pct_renter", "vacancy_rate", "median_home_value"]
FLAGS = ["is_oz1", "has_nmtc", "is_rural", "ui_tier1"]
WI_READY = {
    "Tax_Incremental_Financing_district_or_equivalent_redevelopment_district": "wi_tif",
    "Comprehensive_plan_adopted_or_updated_within_the_last_10_years": "wi_comp_plan",
    "Current_housing_study__market_study__or_corridor_plan": "wi_housing_study",
    "Housing_development_incentives__local_housing_trust_support__or_density___zoning_tools": "wi_housing_tools",
    "Local_or_regional_economic_development_organization_actively_supporting_the_tract": "wi_edo_support",
}


def r(x, n=2):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), n)


def ranks_in(s: str | None) -> list[int]:
    return [int(m) for m in re.findall(r"#\s*(\d+)", s or "")]


def yes(v) -> bool:
    return isinstance(v, str) and v.strip().lower().startswith("y")


def tract_features(rec: pd.DataFrame) -> pd.DataFrame:
    """One row per (state, geoid) that was put forward, with submitter-side features."""
    rows = []
    for st, src in FULL.items():
        x = rec[(rec.source == src) & (rec.applied == True)].copy()  # noqa: E712
        x["ex"] = x.extra.map(lambda e: json.loads(e) if isinstance(e, str) else {})
        for g, grp in x.groupby("geoid"):
            f = {"state": st, "geoid": g, "put_forward": True, "n_records": len(grp)}
            exs = list(grp.ex)
            if st == "FL":
                types = [e.get("Contact_Type__c") for e in exs]
                f["n_submitters"] = len({e.get("Organization_Name__c") for e in exs})
                f["fl_commercial"] = any(t in ("Commercial Entity", "Qualified Business") for t in types)
                f["fl_government"] = any(t in ("County Government", "Municipal Government") for t in types)
                f["fl_regional_edo"] = any(t == "Regional Economic Development Entity" for t in types)
            elif st == "SC":
                notes = " ".join(e.get("SubmissionNotes") or "" for e in exs)
                parts = [p for p in re.split(r",", notes) if p.strip()]
                f["n_submitters"] = max(1, len(parts))
                rk = ranks_in(notes)
                f["top_rank"] = min(rk) if rk else None
                f["sc_private_cosubmitter"] = bool(re.search(r"developer|realty|real estate|owner|fund|construction|group", notes, re.I))
                f["sc_commerce_rec"] = next((e.get("SCDOC_Recommendation") for e in exs if e.get("SCDOC_Recommendation")), None)
                f["sc_gov_rec"] = next((e.get("GOV_Recommendation") for e in exs if e.get("GOV_Recommendation")), None)
            elif st == "AR":
                noms = [e.get(k) for e in exs for k in ("Nominated_by", "Nominated_by_1", "Nominated_by_12", "Nominated_by_12_13") if e.get(k)]
                pri = [e.get(k) for e in exs for k in ("Priority", "Priority_1", "Priority_12", "Priority_12_13")]
                pri = [int(p) for p in pri if p not in (None, "") and str(p).isdigit()]
                f["n_submitters"] = max(1, len(set(noms)))
                f["top_rank"] = min(pri) if pri else None
            elif st == "AL":
                f["n_submitters"] = grp.submitter.nunique() or 1
                f["top_rank"] = grp["rank"].min()
                f["al_support_letters"] = grp.text.notna().any()
            elif st == "WI":
                f["n_submitters"] = grp.submitter.nunique() or 1
                rk = ranks_in(" ".join(grp.text.fillna("")))
                f["top_rank"] = min(rk) if rk else None
                for k, short in WI_READY.items():
                    f[short] = any(yes(e.get(k)) for e in exs)
                f["wi_readiness_count"] = sum(f[s] for s in WI_READY.values())
                f["wi_n_docs"] = sum(len([u for u in (e.get("Supporting_documents_") or "").split(",") if u.strip()]) for e in exs)
            elif st == "WA":
                f["n_submitters"] = 1
            rows.append(f)
    return pd.DataFrame(rows)


def narrative_features() -> pd.DataFrame:
    files = sorted((P / "coding").glob("coded_batch*.jsonl"))
    if not files:
        return pd.DataFrame()
    recs = []
    for f in files:
        for line in f.read_text().splitlines():
            if line.strip():
                recs.append(json.loads(line))
    c = pd.DataFrame(recs).drop_duplicates("item_id", keep="first")  # batch 4 overlap: keep first coder
    key = pd.read_csv(P / "coding" / "item_key.csv", dtype={"geoid": str})
    c = key.merge(c, on="item_id", how="inner")
    c["has_dollars"] = c.dollar_amount_usd.notna()
    c["stage_advanced"] = c.stage.isin(["entitled", "financing", "construction"])
    c["log_dollars"] = np.log10(c.dollar_amount_usd.where(c.dollar_amount_usd > 0))
    agg = c.groupby(["state", "geoid"]).agg(
        nar_named_project=("named_project", "max"), nar_project_count=("project_count", "max"),
        nar_specificity=("specificity", "max"), nar_stage_advanced=("stage_advanced", "max"),
        nar_has_dollars=("has_dollars", "max"), nar_log_dollars=("log_dollars", "max"),
        nar_developer_named=("developer_or_investor_named", "max"),
        nar_investor_interest=("investor_interest_stated", "max"),
        nar_public_investment=("public_investment_cited", "max"), nar_plan=("plan_cited", "max"),
        nar_site_control=("site_control", "max"), nar_need=("need_framing", "max"),
        nar_rural=("rural_framing", "max"), nar_community=("community_benefit_language", "max"),
        nar_jobs=("jobs_stated", "max"), nar_units=("housing_units_stated", "max"),
    ).reset_index()
    return agg


def coded_items() -> pd.DataFrame:
    """Item-level codes (first coder where double-coded), joined to tract keys."""
    recs = [json.loads(l) for f in sorted((P / "coding").glob("coded_batch*.jsonl"))
            for l in f.read_text().splitlines() if l.strip()]
    c = pd.DataFrame(recs).drop_duplicates("item_id", keep="first")
    key = pd.read_csv(P / "coding" / "item_key.csv", dtype={"geoid": str})
    return key.merge(c, on="item_id", how="inner")


SECTORS = ["housing", "affordable_housing", "commercial_retail", "mixed_use", "industrial_manufacturing",
           "hospitality_tourism", "infrastructure", "healthcare", "energy", "childcare",
           "education_workforce", "agriculture_food"]


def narrative_profile(n: pd.DataFrame) -> dict:
    """What the analysed applications contained: sector shares and community-benefit language."""
    c = coded_items()
    c = c[c.geoid.isin(set(n.geoid))]
    per_tract = c.groupby(["state", "geoid"]).sectors.agg(lambda s: set(x for l in s for x in l)).reset_index()
    total = len(per_tract)
    prof = {"n": total,
            "sector_share": {s: r(per_tract.sectors.map(lambda x: s in x).mean(), 2) for s in SECTORS},
            "community_benefit": {st: {"n": int(len(g)), "with": int(g.nar_community.astype(bool).sum())}
                                  for st, g in n.groupby("state")}}
    prof["community_benefit_total"] = sum(v["with"] for v in prof["community_benefit"].values())
    return prof


def export_application_projects(pf: pd.DataFrame) -> None:
    """Public CSV: per tract, the projects WA and WI applicants named, as coded. Claims, not verified."""
    c = coded_items()
    c = c[c.geoid.isin(set(pf.geoid))]
    status = pf.set_index("geoid")[["y"]].rename(columns={"y": "designated"})
    names = pd.read_parquet(ROOT / "data" / "oz2_tracts.parquet", columns=["geoid", "county_name"]).set_index("geoid")
    g = c.groupby(["state", "geoid"])
    df = pd.DataFrame({
        "specificity_1_5": g.specificity.max(),
        "named_projects": g.project_names.agg(lambda s: "; ".join(dict.fromkeys(x for l in s for x in l))),
        "most_advanced_stage": g.stage.agg(lambda s: max(s, key=["none", "concept", "planning", "entitled",
                                                                  "financing", "construction"].index)),
        "investment_stated_usd": g.dollar_amount_usd.max(),
        "jobs_stated": g.jobs_stated.max(),
        "housing_units_stated": g.housing_units_stated.max(),
        "sectors": g.sectors.agg(lambda s: "; ".join(sorted(set(x for l in s for x in l)))),
        "developer_or_investor_named": g.developer_or_investor_named.max(),
    }).reset_index()
    df = df.join(names, on="geoid").join(status, on="geoid")
    df["designated"] = df.designated.astype(bool)
    df = df[["state", "county_name", "geoid", "designated", "specificity_1_5", "named_projects", "most_advanced_stage",
             "investment_stated_usd", "jobs_stated", "housing_units_stated", "sectors", "developer_or_investor_named"]]
    df.sort_values(["state", "county_name", "geoid"]).to_csv(
        ROOT / "public" / "data" / "oz2-application-projects-wa-wi.csv", index=False)


def intercoder() -> dict:
    """Agreement on the 20 items coded twice (batch 1 vs batch 4)."""
    f1, f4 = P / "coding" / "coded_batch1.jsonl", P / "coding" / "coded_batch4.jsonl"
    if not (f1.exists() and f4.exists()):
        return {}
    a = {j["item_id"]: j for j in map(json.loads, filter(str.strip, f1.read_text().splitlines()))}
    b = {j["item_id"]: j for j in map(json.loads, filter(str.strip, f4.read_text().splitlines()))}
    both = sorted(set(a) & set(b))
    out = {"n": len(both)}
    for k in ["named_project", "developer_or_investor_named", "investor_interest_stated", "public_investment_cited",
              "plan_cited", "site_control", "need_framing", "stage"]:
        out[k] = r(np.mean([a[i][k] == b[i][k] for i in both]), 2) if both else None
    out["specificity_within_1"] = r(np.mean([abs(a[i]["specificity"] - b[i]["specificity"]) <= 1 for i in both]), 2) if both else None
    out["specificity_exact"] = r(np.mean([a[i]["specificity"] == b[i]["specificity"] for i in both]), 2) if both else None
    return out


def logit(df: pd.DataFrame, y: str, terms: list[str], fe: bool = True) -> dict:
    import statsmodels.formula.api as smf
    m = df.dropna(subset=[y] + terms).copy()
    for t in terms:
        if m[t].dtype == bool or m[t].dtype == object or str(m[t].dtype) == "boolean":
            m[t] = m[t].astype(float)
    rhs = " + ".join(terms) + (" + C(state)" if fe and m.state.nunique() > 1 else "")
    try:
        res = smf.logit(f"{y} ~ {rhs}", data=m).fit(
            disp=0, maxiter=300, cov_type="cluster", cov_kwds={"groups": m.county_fips.astype("category").cat.codes})
    except Exception as e:  # separation, singular matrix
        return {"error": str(e)[:200], "n": len(m)}
    ame = res.get_margeff(at="overall").summary_frame()
    return {"n": int(res.nobs), "pseudo_r2": r(res.prsquared, 3), "terms": [
        {"term": t, "odds_ratio": r(math.exp(res.params[t])), "ame_pp": r(ame.loc[t, "dy/dx"] * 100, 1),
         "p": float(f"{res.pvalues[t]:.2g}")} for t in terms]}


def rate_by(df: pd.DataFrame, col: str) -> list:
    g = df.groupby(col, dropna=False).agg(n=("y", "size"), designated=("y", "sum"))
    g["rate"] = g.designated / g.n
    return [{"value": (None if pd.isna(k) else (k if isinstance(k, str) else (bool(k) if isinstance(k, (bool, np.bool_)) else float(k)))),
             "n": int(v.n), "designated": int(v.designated), "rate": r(v.rate)} for k, v in g.iterrows()]


def main() -> None:
    rec = pd.read_parquet(P / "nomination_records.parquet")
    base = load()
    base["log_density"] = np.log1p(base.pop_density)
    base = base[base.state_abbr.isin(FULL)].rename(columns={"state_abbr": "state"})
    for c in COVARS:
        base[c + "_z"] = (base[c] - base[c].mean()) / base[c].std()

    tf = tract_features(rec)
    df = base.merge(tf, on=["state", "geoid"], how="left")
    df["put_forward"] = df.put_forward.fillna(False).astype(bool)
    nar = narrative_features()
    if not nar.empty:
        df = df.merge(nar, on=["state", "geoid"], how="left")
    df.to_parquet(P / "selection_tracts.parquet", index=False)

    cov_terms = [c + "_z" for c in COVARS] + FLAGS
    out: dict = {"states": list(FULL), "generated_from": "scripts/analyze_selection_pipeline.py"}

    # Funnel
    fun = []
    for st, g in df.groupby("state"):
        pf = g[g.put_forward]
        fun.append({"state": st, "eligible": len(g), "designated": int(g.y.sum()), "put_forward": len(pf),
                    "designated_among_put_forward": r(pf.y.mean()),
                    "share_of_designated_put_forward": r(g[g.y == 1].put_forward.mean()),
                    "designated_rate_not_put_forward": r(g[~g.put_forward].y.mean(), 3)})
    out["funnel"] = fun

    # How much "put forward" explains, against tract data
    df["put_forward_i"] = df.put_forward.astype(int)
    out["model_tract_only"] = logit(df, "y", cov_terms)
    out["model_with_put_forward"] = logit(df, "y", cov_terms + ["put_forward_i"])
    # Stage 1: who gets put forward
    out["stage1_put_forward"] = logit(df, "put_forward_i", cov_terms)

    # Stage 2: among tracts put forward
    pf = df[df.put_forward].copy()
    pf["multi_submitter"] = pf.n_submitters.fillna(1) > 1
    pf["ranked_first"] = pf.top_rank.eq(1)
    pf["ranked_top3"] = pf.top_rank.le(3)
    out["stage2_rates"] = {
        "multi_submitter": {st: rate_by(g, "multi_submitter") for st, g in pf.groupby("state") if g.multi_submitter.nunique() > 1},
        "ranked_first_by_submitter": {st: rate_by(g[g.top_rank.notna()], "ranked_first") for st, g in pf.groupby("state") if g.top_rank.notna().any()},
        "former_oz1": {st: rate_by(g, "is_oz1") for st, g in pf.groupby("state")},
        "rural": {st: rate_by(g, "is_rural") for st, g in pf.groupby("state")},
    }
    out["stage2_model_pooled"] = logit(pf, "y", ["multi_submitter", "is_oz1", "has_nmtc", "is_rural",
                                                "poverty_rate_z", "log_density_z", "median_home_value_z"])
    ranked = pf[pf.top_rank.notna()]
    out["stage2_model_ranked_states"] = logit(ranked, "y", ["ranked_first", "multi_submitter", "is_oz1", "is_rural", "poverty_rate_z"])

    # Rank position among submitters who ranked 3+ tracts (a lone tract is #1 by default)
    gradient = {}
    al = rec[rec.source == "al_adeca_submissions"].copy()
    al["y"] = al.is_designated.astype(int)
    al["n_by"] = al.groupby("submitter").geoid.transform("size")
    al = al[(al.n_by >= 3) & al.submitter.notna()]
    ar = rec[(rec.source == "ar_aedc_nominations") & (rec.applied == True)].copy()  # noqa: E712
    ar["ex"] = ar.extra.map(json.loads)
    ar["submitter1"] = ar.ex.map(lambda e: e.get("Nominated_by"))
    ar["rank"] = pd.to_numeric(ar.ex.map(lambda e: e.get("Priority")), errors="coerce")
    ar["y"] = ar.is_designated.astype(int)
    ar["n_by"] = ar.groupby("submitter1").geoid.transform("size")
    ar = ar[ar.n_by >= 3]
    for st, x, who in [("AL", al, "submitter"), ("AR", ar, "submitter1")]:
        x = x[x["rank"].notna()].copy()
        x["pos"] = x["rank"].clip(upper=5).astype(int).map(lambda v: "5+" if v >= 5 else str(v))
        gradient[st] = {"submitters": int(x[who].nunique()),
                        "tracts": len(x),
                        "by_position": [{"position": p, "n": int(len(g)), "rate": r(g.y.mean())}
                                        for p, g in x.groupby("pos")]}
    out["rank_gradient_multi_tract"] = gradient

    # State-specific
    fl = pf[pf.state == "FL"]
    out["fl_submitter_type"] = {c: rate_by(fl, c) for c in ["fl_commercial", "fl_government", "fl_regional_edo"]}
    out["fl_model"] = logit(fl, "y", ["fl_commercial", "fl_government", "fl_regional_edo", "multi_submitter",
                                      "is_oz1", "is_rural", "poverty_rate_z"], fe=False)
    wi = pf[pf.state == "WI"]
    out["wi_readiness"] = {s: rate_by(wi, s) for s in WI_READY.values()}
    out["wi_readiness_count"] = rate_by(wi, "wi_readiness_count")
    out["wi_model"] = logit(wi, "y", ["wi_readiness_count", "ranked_first", "is_oz1", "is_rural", "poverty_rate_z"], fe=False)
    sc = pf[pf.state == "SC"].copy()
    sc["sc_commerce_A"] = sc.sc_commerce_rec.eq("A")
    out["sc_commerce_rec"] = rate_by(sc, "sc_commerce_rec")
    out["sc_gov_rec"] = rate_by(sc, "sc_gov_rec")
    out["sc_private_cosubmitter"] = rate_by(sc, "sc_private_cosubmitter")

    # Narratives (WA, WI)
    if not nar.empty:
        n = pf[pf.nar_specificity.notna()].copy()
        out["narrative_n"] = {st: int(len(g)) for st, g in n.groupby("state")}
        out["narrative_rates"] = {c: {st: rate_by(g, c) for st, g in n.groupby("state")}
                                  for c in ["nar_named_project", "nar_stage_advanced", "nar_has_dollars", "nar_developer_named",
                                            "nar_investor_interest", "nar_public_investment", "nar_plan", "nar_site_control",
                                            "nar_need", "nar_community", "nar_specificity"]}
        for c in [c for c in n.columns if c.startswith("nar_") and n[c].dtype == object]:
            n[c] = n[c].astype(float)
        out["narrative_model"] = logit(n, "y", ["nar_specificity", "nar_investor_interest", "nar_public_investment",
                                                "nar_need", "is_oz1", "is_rural", "poverty_rate_z"])
        out["narrative_model_alt"] = logit(n, "y", ["nar_named_project", "nar_has_dollars", "nar_developer_named",
                                                    "nar_stage_advanced", "is_oz1", "is_rural", "poverty_rate_z"])
        out["intercoder"] = intercoder()
        wi_n, wa_n = n[n.state == "WI"], n[n.state == "WA"]
        out["narrative_model_wi"] = logit(wi_n, "y", ["nar_specificity", "wi_readiness_count", "is_oz1"], fe=False)
        out["narrative_model_wi_named"] = logit(wi_n, "y", ["nar_named_project", "wi_readiness_count", "is_oz1"], fe=False)
        # WA designated every rural applicant (perfect separation), so is_rural is left out here.
        out["narrative_model_wa"] = logit(wa_n, "y", ["nar_specificity", "is_oz1"], fe=False)
        out["wa_rural_applicants"] = rate_by(pf[pf.state == "WA"], "is_rural")
        out["narrative_profile"] = narrative_profile(n)
        export_application_projects(pf)

    # Illinois: who recommended, and the state's stated reasons
    il = rec[rec.source == "il_rec_survey"].copy()
    il["ex"] = il.extra.map(lambda e: json.loads(e) if isinstance(e, str) else {})
    il = il[il.in_eligible_list]
    il["y"] = il.is_designated.astype(int)
    for k in ["Illinois_EDC_Recommended", "Cook_County_Recommended", "City_of_Chicago_Recommended"]:
        il[k] = il.ex.map(lambda e: e.get(k) == "Yes")
    il["any_rec"] = il[["Illinois_EDC_Recommended", "Cook_County_Recommended", "City_of_Chicago_Recommended"]].any(axis=1)
    il["public_recs"] = il.ex.map(lambda e: e.get("TOTAL_Public_Recs") or 0)
    il["any_public_rec"] = il.public_recs > 0
    out["il_recommenders"] = {k: rate_by(il, k) for k in ["Illinois_EDC_Recommended", "Cook_County_Recommended",
                                                          "City_of_Chicago_Recommended", "any_rec", "any_public_rec"]}
    om = rec[(rec.source == "il_omnibus") & rec.is_designated.fillna(False)]
    out["il_reason_among_designated"] = om.state_status.str.split("; ").str[-1].value_counts().to_dict()

    (P / "selection_analysis.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: out[k] for k in ["funnel", "model_tract_only", "model_with_put_forward"]}, indent=1, default=str)[:4000])


if __name__ == "__main__":
    main()
