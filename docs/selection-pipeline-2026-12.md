# Who put tracts forward, and what got them chosen (2026-12-03)

Shown on `/designations#pipeline`. Numbers below come from `data/pipeline/selection_analysis.json`
(`scripts/analyze_selection_pipeline.py`); the page reads that file directly.

## Data
- `scripts/ingest_arcgis_nominations.py` → `data/pipeline/nomination_records.parquet`: public ArcGIS
  layers for WI (WEDC applications), FL (public input), AL (ADECA submissions), SC (Commerce tracts with
  submissions and Commerce/Governor grades), AR (AEDC nominations), WA (Commerce dashboard narratives),
  an Illinois working map (owner unidentified; its 240 "Selected" tracts equal the certified list) and
  Illinois recommendation table, plus GA, Louisville, Pittsburgh, Dallas and Advantage Valley WV. Field
  allowlists only; no personal contact details. Alabama's "Name - Org" submitter cut to the organization.
- Narratives: 254 tracts (WA 123, WI 131) coded against `data/pipeline/coding/codebook.md` by four
  agents, blind to outcome, shuffled. Items: `coding/input_batch*.jsonl`; codes: `coded_batch*.jsonl`;
  key: `item_key.csv`. 20 items double-coded (batch 1 vs 4).

## Findings
1. **Put forward ≈ necessary.** In the six full-coverage states 88–100% of designated tracts had been put
   forward; not-put-forward tracts were designated 0–6%. Pseudo-R² 0.09 → 0.32 when added; AME ≈ +41 pp.
   Former OZ 1.0 (OR 2.42) and prior NMTC (1.72) predict being put forward.
2. **Local first choice.** Submitter's #1 designated AL 93%, SC 92%, AR 68%, WI 62% vs 30–45% for lower
   ranks. Among submitters who ranked 3+ tracts: AL #1 100% (30/30), #2 41%; AR 90 / 59 / 42 / 42 / 10%.
3. **Partners.** FL commercial co-submitter 68% vs 40% (OR 2.31 with controls); SC developer/fund
   co-listed 64% vs 40%; multiple submitters FL 58 vs 36%, SC 70 vs 36%.
4. **WI readiness.** TIF district 62% vs 8% (n = 13 without); readiness count OR 2.0, but it drops out once
   narrative specificity is in the model.
5. **Incumbency persists among applicants** (OZ 1.0 OR 2.14 pooled stage 2).
6. **SC:** all 111 Commerce "A" tracts designated; 2 of 113 designated came from outside that list.
   **IL:** Cook County-recommended tracts designated 11% vs 26%; Chicago 21% vs 25%.
7. **Narratives.** Specificity (1–5): WI 19% → 40% → 61% → 82%; OR 2.24/step with readiness and OZ 1.0
   controls (p = 0.001). Named project WI 64% vs 18% (OR 4.7). WA OR 1.84/step (p = 0.01); WA designated
   all 36 rural applicants. Dollar figure, stage, need framing, community-benefit language: no effect once
   specificity is in.

## Reliability and caveats
- Intercoder (n = 20): named_project 85%, stage 80%, developer/investor/site control/need 100%,
  public investment and plan 95%, specificity exact 70%, within one 90%.
- Coders split on whether named public infrastructure (transit, roads) is a "named project" (batches 1–2
  yes, 3 partly, 4 no). Treat named_project as noisier; specificity is the headline measure.
- Several WI cities (Milwaukee, Racine, St. Croix County) submitted identical text for several tracts;
  standard errors are clustered by county but the effective sample is smaller than 131.
- Six states are self-selected by publishing. Descriptive, not causal: a specific narrative may proxy for
  local capacity, which is what states may really have been choosing.
- Rural tracts did worse among ranked submissions in AL/SC/AR (OR 0.32, `stage2_model_ranked_states`); not
  yet explained.

## Quality-gate reviews (2026-12-03)

The three project skills (`skills/oz2-*/SKILL.md`) applied to `/designations#pipeline`.

**oz2-local-planner — Refine → Ship after fixes.** Works: the findings translate into
things a planner can act on: name a site, rank your own submissions, bring a co-sponsor, show
the TIF district. The specificity table uses a plain five-step scale, and every rate gives its n.
Gaps fixed: the section never said what the findings mean now that the map is set, so a closing
paragraph was added (what the application is good for in a designated tract, in one that applied
and was not chosen, and in the next cycle). Wisconsin's #1-rank row (n = 8) gets a small-sample note.
Example narratives added afterwards at Jason's request: "Two pairs, side by side". The pairs
are chosen to hold everything except specificity close.
- **Green Bay** (tract 9 vs 4.01): same applicant, same template, both at 5 of 5 readiness,
  neither OZ 1.0.
- **Spokane** (tract 20 vs 25.01): same city, neither OZ 1.0. The tract not chosen had twice the
  poverty rate.

All quotes were checked as verbatim against the harvested text. Wausau was the first candidate but
was dropped: its designated tract was a former OZ 1.0 zone, which would have confounded the
contrast.

**oz2-impact-investor — Refine → Ship after fixes.** Works: it separates raw eligibility from
pipeline more directly than anything else on the site, which is this reader's first priority, and
it finds a private-partner signal (FL commercial submitters, SC developer co-submitters).
Gaps fixed: the projects themselves were not available, so `public/data/oz2-application-projects-wa-wi.csv`
now lists them (254 tracts: designated or not, specificity, named projects, stage, stated dollars, jobs
and units, sectors), written by `analyze_selection_pipeline.py`. Honesty gap fixed: a named project is
a claim made to win designation, and nothing shows it is financed or will use OZ capital. The page
now says so and points to § 6039K reporting as the first source that could answer it. Not fixed:
the sector mix of applications is not compared with OZ 1.0 investment, and there is no market or
exit-liquidity read.

**oz2-community-matchmaker — Refine → Ship after fixes.** Works: it reports flatly that
commercial co-submitters helped. It describes Illinois's local recommendations as having
little pull. It does not frame designation as a win.
Gaps fixed:
- The section never said what the applications proposed, or how often they addressed
  residents. It now gives the sector shares: housing 87%, retail 65%, manufacturing 30%,
  child care 5%.
- It now says that 30 of 254 applications mentioned anti-displacement, local hiring or
  community benefits, and that those applications were chosen no more often.
- It now frames the application as a public record that residents can hold sponsors to.
- The coding note now discloses that the coders were AI agents. "Four coders" would have
  implied people.

Not fixed:
- No displacement or CBA tools in this section. Those stay on how-to-advocate.
- The submitter data cannot show whether community organizations, as opposed to governments
  and developers, put tracts forward. Only Florida records submitter type, and its categories
  do not separate out nonprofits.
