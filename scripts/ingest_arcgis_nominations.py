"""State and local OZ 2.0 nomination layers on ArcGIS Online -> data/pipeline/nomination_records.{parquet,csv}

Found by the 2026-12-02 ArcGIS sweep (data/pipeline/arcgis/{discovery,leads}.yaml). Each source
below is a public, anonymously queryable FeatureServer layer. Only the fields listed in `keep`
are read, so contact names, emails and phones in these layers never reach disk. Where a
submitter field mixes a person's name with an organization (Alabama), only the organization
part is kept.

One row per (source, tract record). Columns:
  source, state, geoid, applied (bool: the tract was put forward by someone), state_status
  (the state's or locality's own label: selected, recommended, tier, reason), submitter,
  rank, text (labeled narrative fields joined), extra (other kept fields as JSON),
  is_designated (Treasury), layer_url, fetched.

Washington is ingested separately (scripts/ingest_wa_oz_narratives.py) and appended here.
Re-runnable. Needs services*.arcgis.com on the network allowlist.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "pipeline" / "nomination_records"
AG = "https://services{n}.arcgis.com/{org}/arcgis/rest/services/{svc}/FeatureServer/{lyr}"

ORG_WORDS = re.compile(
    r"\b(city|town|village|county|co\b|dev|econ|eda|ida|auth|authority|alliance|chamber|"
    r"university|college|main street|commission|council|corp|partnership|foundation|"
    r"group|bank|fund|senator|representative|mayor|office|department|dept|planning)\b", re.I)


def org_only(s: str | None) -> str | None:
    """'Jane Doe - Exec Dir Marengo Co EDA' -> 'Exec Dir Marengo Co EDA'. Drops the name segment."""
    if not s:
        return None
    parts = [p.strip() for p in re.split(r"\s+-\s*|\s*-\s+|-(?=[A-Z])", s) if p.strip()]
    orgs = [p for p in parts if ORG_WORDS.search(p)]
    return " / ".join(orgs) if orgs else None


SOURCES = [
    dict(source="wi_wedc_applications", state="WI",
         url=AG.format(n=2, org="xkpZtaTA2F05Vq7i", svc="OZ_2.0_Community_Application_Data_August_2026", lyr=0),
         keep=["GEOID", "Proposed_eligible_census_tract_number___GEOID", "Applicant_government_entity",
               "Provide_a_narrative", "Summary", "Prioritization", "Supporting_comments_", "Supporting_documents_",
               "Tax_Incremental_Financing_district_or_equivalent_redevelopment_district",
               "Comprehensive_plan_adopted_or_updated_within_the_last_10_years",
               "Current_housing_study__market_study__or_corridor_plan",
               "Housing_development_incentives__local_housing_trust_support__or_density___zoning_tools",
               "Local_or_regional_economic_development_organization_actively_supporting_the_tract"],
         geoid="GEOID", applied=lambda r: True, submitter="Applicant_government_entity",
         text=["Provide_a_narrative", "Summary", "Prioritization", "Supporting_comments_"]),
    dict(source="il_omnibus", state="IL",
         url=AG.format(n="", org="1WEb7NX52tXTFhn7", svc="OZmapOmnibus", lyr=0),
         keep=["Census_Tract_GEOID", "Selected", "Reason", "Top_100_Selection", "ReasonTop100",
               "Nomination_Notes", "Data_Notes", "EDR"],
         geoid="Census_Tract_GEOID", applied=lambda r: None,
         status=lambda r: "; ".join(x for x in [r.get("Selected") and f"Selected={r['Selected']}", r.get("Reason")] if x),
         text=["Nomination_Notes", "ReasonTop100", "Data_Notes"]),
    dict(source="il_rec_survey", state="IL",
         url=AG.format(n="", org="1WEb7NX52tXTFhn7", svc="OpportunityZoneRecSurveyResultsByTract", lyr=0),
         keep=None, keep_regex=r"(?i)^(GEOID|.*Recommended.*|.*Priority.*|Top_Score_Sub_Category|F__of_Recs|TOTAL_Public_Recs|Total_Bulk)$",
         geoid="GEOID", applied=None, text=[]),
    dict(source="fl_public_input", state="FL",
         url=AG.format(n=1, org="HpJC1O7FLVQlHgaG", svc="ozrecommendation15", lyr=0),
         keep=["CensusTractNumber", "OZ_submission", "Submission_date", "Organization_Name__c", "Contact_Type__c",
               "Municipality_Name__c", "Indicators_of_Economic_Distress", "Area_Boundary_Description__c", "designation"],
         geoid="CensusTractNumber", applied=lambda r: True,
         submitter=lambda r: r.get("Organization_Name__c") if r.get("Contact_Type__c") not in (None, "Other") else r.get("Contact_Type__c"),
         status="designation", text=["Area_Boundary_Description__c", "Indicators_of_Economic_Distress"]),
    dict(source="al_adeca_submissions", state="AL",
         url=AG.format(n=7, org="ecupH7bxameyeamw", svc="OZone_Nominations", lyr=1),
         where="Submitted_By IS NOT NULL",
         keep=["Tract_Number", "Rank", "City", "Submitted_By", "Support_Letters"],
         geoid="Tract_Number", applied=lambda r: True, submitter=lambda r: org_only(r.get("Submitted_By")),
         rank="Rank", text=["Support_Letters"], drop=["Submitted_By"]),
    dict(source="sc_commerce_tracts", state="SC",
         url=AG.format(n=7, org="OXA0l385Gi2w8DTl", svc="tracts", lyr=0),
         keep=["GEOID", "Submission", "SubmissionNotes", "SCDOC_Recommendation", "GOV_Recommendation",
               "SCDOC_Reviewed_Status", "GOV_Reviewed_Status"],
         geoid="GEOID", applied=lambda r: bool(r.get("Submission")),
         status=lambda r: "; ".join(f"{k}={r[k]}" for k in ["SCDOC_Recommendation", "GOV_Recommendation"] if r.get(k)),
         submitter="SubmissionNotes", text=[]),
    dict(source="ar_aedc_nominations", state="AR",
         url=AG.format(n="", org="PwY9ZuZRDiI5nXUB", svc="2026_AR_OZ_nominations", lyr=0),
         keep=["geoid20", "Nominated", "Nominated_by", "Priority", "Nominated_by_1", "Priority_1",
               "Nominated_by_12", "Priority_12", "Nominated_by_12_13", "Priority_12_13"],
         geoid="geoid20", applied=lambda r: r.get("Nominated") == "Yes" if r.get("Nominated") else None,
         submitter=lambda r: " / ".join(x for x in [r.get("Nominated_by"), r.get("Nominated_by_1"),
                                                   r.get("Nominated_by_12"), r.get("Nominated_by_12_13")] if x) or None,
         rank="Priority", status="Nominated", text=[]),
    dict(source="ky_louisville_finalists", state="KY",
         url=AG.format(n=1, org="79kfd2K6fskCAkyg", svc="Jefferson%20County%20OZ%202026%20Finalists", lyr=0),
         keep=["GEOID", "Neighborhood", "Recommend_", "Justification_s_"],
         geoid="GEOID", applied=lambda r: True, status="Recommend_", text=["Justification_s_"]),
    dict(source="pa_pittsburgh_ranking", state="PA",
         url=AG.format(n=1, org="0DMNBNaacQNEfN4H", svc="Opportunity_Zone_Ranking_WFL1", lyr=14),
         keep=["GEOID", "Neighborhood", "Reasoning", "AreaDescription", "PriorityTier", "High_Medium"],
         geoid="GEOID", applied=lambda r: True, status="PriorityTier", text=["Reasoning", "AreaDescription"]),
    dict(source="ga_justification", state="GA",
         url=AG.format(n=2, org="Gqyymy5JISeLzyNM", svc="GA_OZ_2.0_Census_Tracts", lyr=0),
         keep=["GEOID", "Justificat"], geoid="GEOID", applied=lambda r: True, status="Justificat", text=[]),
    dict(source="tx_dallas_proposed", state="TX",
         url=AG.format(n=2, org="rwnOSbfKSwyTBcwN", svc="Proposed_OZ_2_0_Map", lyr=2),
         keep=["GEOID", "ReccTracts", "Feedback", "TargetArea", "TIFs", "NMTC"],
         geoid="GEOID", applied=lambda r: True, status=lambda r: f"ReccTracts={r.get('ReccTracts')}", text=[]),
    dict(source="wv_advantage_valley", state="WV",
         url=AG.format(n=9, org="fVcw4GvGXZ2a5g3r", svc="Map_OZ", lyr=0),
         keep=["GEOID", "Status", "Notes"], geoid="GEOID", applied=None, status="Status", text=["Notes"]),
]


def query(url: str, fields: list[str] | str, where: str = "1=1") -> list[dict]:
    rows, offset = [], 0
    while True:
        r = requests.get(f"{url}/query", params={
            "where": where, "outFields": fields if isinstance(fields, str) else ",".join(fields),
            "returnGeometry": "false", "resultOffset": offset, "resultRecordCount": 2000, "f": "json"},
            timeout=90)
        r.raise_for_status()
        d = r.json()
        if "error" in d:
            raise RuntimeError(f"{url}: {d['error']}")
        rows += [f["attributes"] for f in d["features"]]
        if not d.get("exceededTransferLimit") or not d["features"]:
            return rows
        offset += len(d["features"])


def field_names(url: str) -> list[str]:
    return [f["name"] for f in requests.get(url, params={"f": "json"}, timeout=60).json()["fields"]]


def pick(r, spec):
    if spec is None:
        return None
    return spec(r) if callable(spec) else r.get(spec)


def norm_geoid(v) -> str | None:
    if v is None or v == "":
        return None
    s = re.sub(r"\D", "", str(int(v)) if isinstance(v, float) else str(v))
    return s.zfill(11) if 10 <= len(s) <= 11 else None


def clean(v):
    if isinstance(v, str):
        v = v.strip()
        return v or None
    return v


def run_source(src: dict) -> pd.DataFrame:
    fields = src.get("keep")
    if fields is None:
        rx = re.compile(src["keep_regex"])
        fields = [f for f in field_names(src["url"]) if rx.match(f)]
    rows = query(src["url"], fields, src.get("where", "1=1"))
    fetched = dt.date.today().isoformat()
    out = []
    for raw in rows:
        r = {k: clean(v) for k, v in raw.items() if k in fields}
        geoid = norm_geoid(r.get(src["geoid"])) or norm_geoid(r.get("Proposed_eligible_census_tract_number___GEOID"))
        text = "\n\n".join(f"[{k}] {r[k]}" for k in src.get("text", []) if r.get(k))
        used = {src["geoid"], *src.get("text", []), *src.get("drop", [])}
        extra = {k: v for k, v in r.items() if k not in used and v is not None}
        out.append(dict(
            source=src["source"], state=src["state"], geoid=geoid,
            applied=pick(r, src.get("applied")),
            state_status=clean(pick(r, src.get("status"))),
            submitter=clean(pick(r, src.get("submitter"))),
            rank=pick(r, src.get("rank")),
            text=text or None, extra=json.dumps(extra, default=str) if extra else None,
            layer_url=src["url"], fetched=fetched))
    return pd.DataFrame(out)


def washington() -> pd.DataFrame:
    p = ROOT / "data" / "pipeline" / "wa_oz2_narratives.csv"
    if not p.exists():
        return pd.DataFrame()
    w = pd.read_csv(p, dtype={"geoid": str})
    w = w[w["narrative"].str.len() > 100]
    return pd.DataFrame(dict(
        source="wa_commerce_dashboard", state="WA", geoid=w["geoid"], applied=True,
        state_status="Nominated=" + w["wa_nominated"].fillna("blank"), submitter=None, rank=None,
        text=w["narrative"], extra=None, layer_url=w["source_url"], fetched=w["fetched"]))


def main() -> None:
    frames = []
    for src in SOURCES:
        try:
            df = run_source(src)
            print(f"{src['source']:28s} {len(df):5d} rows  {df['geoid'].notna().sum():5d} with GEOID")
            frames.append(df)
        except Exception as e:  # keep going; report at the end
            print(f"{src['source']:28s} FAILED: {e}")
    frames.append(washington())
    df = pd.concat(frames, ignore_index=True)
    oz = pd.read_parquet(ROOT / "data" / "oz2_tracts.parquet", columns=["geoid", "is_designated"])
    df = df.merge(oz, on="geoid", how="left")
    df["in_eligible_list"] = df["is_designated"].notna()
    df["applied"] = df["applied"].astype("boolean")
    df["rank"] = pd.to_numeric(df["rank"], errors="coerce")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT.with_suffix(".parquet"), index=False)
    df.to_csv(OUT.with_suffix(".csv"), index=False)
    print(f"\n{len(df)} rows -> {OUT.relative_to(ROOT)}.parquet/.csv")


if __name__ == "__main__":
    main()
