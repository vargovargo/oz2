# Plan: the project-pipeline layer (2026-12-02)

## The problem

The designation logit explains little (pseudo-R² 0.09, `docs/designation-postmortem-2026-11.md`).
Tract data describes need and prior program history. What governors' offices said they weighed was
different: Washington's final picks were based on "investment readiness, community alignment and
policy alignment" (WA Commerce). Investment readiness means *known projects*, which no census file
has. This plan builds that layer: what projects were proposed or are in motion in eligible tracts,
designated or not.

## What we know about disclosure (to verify first)

- **Washington.** 99 tracts nominated, all certified. Commerce ran a Request for Applications
  (local governments, state agencies, tribes; due May 28) and has an OZ map/dashboard. A
  2026-12-02 search did not surface a published project list; the reported project list is
  probably in the dashboard or the application materials. **Not yet confirmed**:
  `www.commerce.wa.gov` is not reachable from this cloud environment, so the page could not be read.
- Several other states ran applications that asked for projects: Maryland (county packets via
  DocuSign), New Mexico (COG submissions), Kansas (scoring rubric), Georgia (portal), Idaho
  (cities/counties/tribes), Ohio, Alabama, Wisconsin. Most did not publish what they received.
- Applications sent to a state agency are public records in nearly every state, so a
  public-records request is the way to get them where nothing was published.

Expect a handful of states to publish anything at the project level. The rest need indirect sources.

## Sources, ranked by yield per hour

| Tier | Source | Coverage | Tract match | Notes |
|---|---|---|---|---|
| A | State-published project lists, dashboards, nomination memos | A few states | Usually exact | WA first |
| A | Governor press releases and nomination letters naming projects | Many states, few projects each | Address or place | Cheap to sweep |
| B | Public-records requests for the applications states received | Any state with an application | Exact (applications cite GEOIDs) | Slow (weeks); highest value. Drafted here; Jason sends |
| B | City council / county commission / COG agendas: OZ support resolutions, letters of support | Local, uneven | Often exact | Many states required a local letter with a project description |
| B | CEDS project lists (EDDs/COGs) | Rural, broad | Place or county | The rural pipeline in writing |
| C | Structured proxies: state LIHTC application/award lists (QAP rounds 2025–26), EDA and USDA RD awards, EPA brownfields grants, NMTC QLICI (already ingested) | National | Geocode address → tract | Not "the project the governor heard about", but unbiased and complete |
| C | QOF fund announcements and OZ trade press naming OZ 2.0 targets | National, urban-skewed | Address | Mostly post-designation |
| D | § 6039K returns | All QOF investments | Exact | Arrives 2028+; the eventual ground truth |

## Agents

All agents report findings to a staging file; none edit site files. Every record carries a source
URL, a short quote, and a tract-match confidence. A record without a source is dropped.

1. **Disclosure scout** (1 agent, run first). For each of the 51 jurisdictions: did the nomination
   process ask for projects? Did the state publish applications, a project list, a dashboard, or a
   selection memo? Did the governor's announcement name projects? Output: a disclosure tier per
   state (published / partial / held but requestable / none) with URLs. Starts with WA.
2. **State harvesters** (1 per published or partial state). Extract every project into the schema
   below and match it to tracts.
3. **Records-request drafter** (1 agent). For "held but requestable" states, draft a request
   citing the state's public-records statute and naming the exact records (application forms,
   attachments, scoring sheets). Drafts only; Jason decides whether to send, under his own name.
4. **Local-document miners** (several, by state). Not a census of all counties. A stratified sample:
   - Designated tracts with the largest positive residuals from the logit (designated when the
     data said unlikely). These are where an unseen project most likely drove the choice.
   - A matched set of eligible tracts that were *not* designated, from the same counties and
     score deciles. Without it we only find projects where we look, and every project will look
     like it "caused" designation.
   - About 150 + 150 tracts across 10–12 states to start.
5. **Proxy builder** (a script, not an agent): `scripts/ingest_pipeline_proxies.py`. State LIHTC
   application lists first (most structured, addresses public, pre-dates designation), then EDA,
   USDA RD and brownfields. Geocode to 2020 tracts with the Census geocoder (already allowed).
6. **Verifier** (1 agent, last). Re-checks a random 20% of records and every record whose tract
   match is not exact; flags conflicts. Same quality-gate role the skills play for pages.

## Record schema (`data/project_pipeline.yaml` → `data/project_pipeline.parquet`)

`project_id, state, geoids[], tract_match (exact | geocoded | place | county), project_name,
sponsor, sector (reuse case-study tags), stage (concept | planning | financing | construction |
complete), est_cost_usd, first_public_date, source_type (state_publication | application |
records_request | local_agenda | ceds | press | proxy_dataset), source_url, quote, last_checked`

## What it feeds

- **Analysis:** add `pipeline_present` (and proxy counts) to the designation model, within state.
  The question is whether known projects explain what the census variables did not.
- **Site:** a "Projects proposed for {state}'s tracts" block on state pages where we have records,
  stated plainly as what was publicly proposed, not what will be built. A national note on
  `/designations` on which states disclosed and which did not.
- **Case studies:** the OZ 1.0 transition list (6,976 tracts not redesignated) overlaps with this;
  local-document miners should note OZ 1.0 projects they pass.

## Constraints

- **Network.** This environment blocks most state government hosts (WA Commerce failed DNS on
  2026-12-02). Two options: add hosts to the oz2 environment as the scout identifies them (each one
  needs approval), or run the harvesters and miners from a local Claude Code session. Searching
  works here; reading pages mostly does not.
- **Neutrality.** Naming a private sponsor's proposed project is fine when the source is a public
  record. No commentary on whether a project deserves capital.
- **Cost.** The scout plus WA harvester is one small session. Local mining is the expensive part;
  it is sampled so it stays bounded.

## Order

1. Scout (all states) + WA harvester → confirms the premise and sizes the rest.
2. Records-request drafts for the 5–8 states that ran applications but did not publish.
3. LIHTC proxy script (independent; can start any time).
4. Local mining on the stratified sample.
5. Verifier, then the model re-run and site sections.
