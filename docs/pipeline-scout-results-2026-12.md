# Disclosure scout results (2026-12-02)

Step 1 of `docs/project-pipeline-plan-2026-12.md`. Four agents covered all 51 jurisdictions
(WebSearch plus direct reads where the network allowed). Per-state detail, URLs and quotes:
`data/pipeline/scout/{west,midwest,south,northeast}.yaml`.

## Headline

**Only Washington published project-level information**, and the scouts missed it because ArcGIS
was blocked. Its dashboard layer carries the application narrative for every tract: all 99
nominated tracts (median ~1,340 characters, naming specific projects) plus 24 tracts that applied
and were not chosen. Pulled 2026-12-02 by `scripts/ingest_wa_oz_narratives.py` →
`data/pipeline/wa_oz2_narratives.csv`. Every other state is below. The project layer exists. It sits in application files that states
collected and kept, and in a few places in governors' releases and local documents.

| Tier | n | States |
|---|---|---|
| published | 1 | WA (found after the scout, once ArcGIS was allowed) |
| partial | 7 | DC, ID, MD, MA, OR, SD (low confidence, may be the 2018 round), WV |
| requestable | 33 | AL, AZ, AR, CA, CO, DE, FL, GA, IL, IN, IA, KS, KY, LA, ME, MI, MS, MO, MT, NE, NH, NJ, NM, NY, NC, OH, OK, PA, SC, TX, UT, VA, WA, WI |
| unknown | 8 | CT, HI, MN, NV, ND, RI, TN, VT |
| none | 2 | AK, WY (no real choice: the 25-tract floor covered most or all eligible tracts) |

At least 19 states' applications explicitly asked for projects, pipeline or readiness. Several
weighted them heavily: Maryland said its Planned Project Table would "carry the greatest weight".
Washington's rubric reportedly gives up to 104 of 185 points to market and investment readiness
(snippet, unverified). Kansas gave 15 points for a "proposed and scoped project" and 20 for
existing QOF deals.

## Best leads

**Harvest now (public material):**
- **Oregon.** Every application received (106 tracts, GEOID, nominating organization) and the
  58 picks. A ready applied-vs-chosen comparison. Project text is in the applications.
- **West Virginia.** The Governor's 2026-11-05 certification release names about 10 projects and sites
  by county. They need geocoding to tracts.
- **DC.** The DMPED July 15 webinar deck names the corridors and sites behind each preliminary tract.
- **Maryland.** The 114-tract roster carries a site label per tract (Tradepoint, Landover Mall, FDA Campus).
- **Kansas.** The scoring matrix, plus the local nominating contact for each of the 53 designated tracts.
- **Washington.** Done: 123 narratives (99 nominated, 24 applied but not chosen). Next: structure them into project records.
- **Texas, by city.** Dallas, San Antonio and Austin council memos and a Dallas ArcGIS layer.

**Records requests (drafts only; Jason decides and sends):** ranked by how precisely the
records can be named and whether a not-chosen comparison set comes with them.
1. Maryland: 168 nominations with Planned Project Tables (54 not designated). PIA route known.
2. Washington: only the ~29 applications with no narrative on the dashboard, plus the scoring sheets. GovQA portal, RCW 42.56.
3. South Carolina: Commerce's July 1 "executive summary and ranking of nominated tracts" and
   its list of high-potential tracts not recommended. FOIA procedures published.
4. Oregon: the 106 applications' Investment Readiness sections and the scores.
5. North Carolina: 340 nominations on a standard Excel form.
6. Indiana (350 recommendations / 234 tracts / 126 designated), Illinois (500+), Missouri
   (Submittable "pipeline indicators"), Arizona (per-tract justification and rank),
   California (1,232 local forms), Georgia (portal export + quantitative model), Kentucky.

Statute names for several states come from general knowledge, not a fetched page. Confirm before
drafting.

## Network

Worked: www.commerce.wa.gov, www.oregon.gov, business.utah.gov, commerce.mt.gov,
wyomingbusiness.org, invest.hawaii.gov, dmped.dc.gov, dhcd.maryland.gov, www.kansascommerce.gov,
others. Blocked by the proxy and requested in a second batch: ArcGIS (most state maps and
dashboards), Box (WA application and rubric), files.nc.gov, cedky.com, Texas city sites,
web.archive.org, the Ohio redirect host.

**Blocked by the site's own bot protection (a proxy change cannot fix these):** www.azcommerce.com,
commerce.idaho.gov, oedit.colorado.gov, www.commerce.alaska.gov, www.mass.gov,
business.delaware.gov, commerceri.com, accd.vermont.gov, www.maine.gov, www.tn.gov,
www.floridajobs.org, opportunityiowa.gov. These need a real browser (a local session).

## Metadata corrections found (not yet applied to `state_metadata.yaml`)

- Connecticut's page URL now 404s; live page is
  `portal.ct.gov/decd/content/community-development/04_incentives_liabilityrelief/location-based-incentives/opportunity-zones`.
- Kansas criteria weights are public (scoring matrix PDF); the note saying otherwise is stale.
- Iowa ran a July 2026 application process; `contact_only` is wrong as history.
- Virginia's November 2026 announcement came from Governor Spanberger; the entry names Youngkin.
- Minnesota's "counties, first-class cities and tribes rank tracts" language may be from 2018.

## Allowlist note

Added after the scout: www.arcgis.com, commercehub.maps.arcgis.com, services.arcgis.com,
deptofcommerce.box.com, files.nc.gov. A 20-host request (ArcGIS services1–8, Box CDN, cedky.com,
Texas city sites, web.archive.org, development.ohio.gov, governor.wv.gov) was rejected by the
environments service without a reason; small requests go through.

## ArcGIS sweep (2026-12-02, after ArcGIS was allowed)

Two agents searched ArcGIS Online (open search plus the scouts' links):
`data/pipeline/arcgis/{discovery,leads}.yaml`. Twelve public layers plus Washington were harvested
by `scripts/ingest_arcgis_nominations.py` → `data/pipeline/nomination_records.{parquet,csv}`
(11,131 rows). Only allowlisted fields are read. Contact names, emails and phones never reach
disk, and Alabama's "Name - Org" submitter field is cut down to the organization. A
regex check found no email or phone strings in the output.

| Source | Rows | What it adds |
|---|---|---|
| WI WEDC community applications | 141 | Narrative (median ~3,300 chars), summary, applicant's own priority, 5 readiness yes/no, supporting docs |
| WA Commerce dashboard | 123 | Application narrative |
| FL public-input submissions | 1,233 | Submitting organization and type (incl. developers), area description |
| AL ADECA submissions | 219 | Submitting org, rank, support letters |
| SC Commerce tracts | 1,323 | Submitted (294), who submitted + their rank, Commerce and Governor recommendation |
| AR AEDC nominations | 823 | Nominated, up to 4 nominators with priorities |
| IL omnibus (state, inferred) | 3,265 | Selected, reason (Pipeline, Housing, Economic Anchors, Stackability, Recommendations, Flexible, Below Thresholds), notes |
| IL recommendation survey | 3,265 | Recommended by Illinois EDC / Cook County / Chicago, with priority |
| GA designated tracts | 238 | One-category justification |
| Louisville, Pittsburgh, Dallas, Advantage Valley WV | 501 | Local recommendation, reasoning, tiers |

### First result: the application is the filter

In the six states where we have every application (or every submission), nearly every
designated tract had been put forward by someone, and tracts nobody put forward almost never
got in:

| State | Eligible | Designated | Put forward | Designated among those put forward | Designated tracts that were put forward | Designation rate, not put forward |
|---|---|---|---|---|---|---|
| WI | 308 | 77 | 131 | 56% | 96% | 1.7% |
| FL | 1,367 | 342 | 715 | 43% | 89% | 5.7% |
| AL | 563 | 141 | 219 | 57% | 88% | 4.9% |
| SC | 449 | 113 | 262 | 42% | 98% | 1.1% |
| AR | 310 | 78 | 154 | 47% | 94% | 3.2% |
| WA | 396 | 99 | 123* | 80% | 100% | 0.0% |

\*WA: tracts with a narrative on the dashboard (about 123 of 152 applications).

The census-variable model (pseudo-R² 0.09) was trying to predict a choice that was mostly made
upstream, by who applied. The next question is what separated the applications that were
chosen from the ones that were not, and here the narratives and readiness fields come in.

### Not harvested, needs a decision
- **NJ Community Survey responses** (`service_84ef7de40dff495c9c9e01c0cc86d7f1`, layer 1: 229
  tract recommendations with written answers, 170 tracts, 112 designated / 58 not). Publicly
  queryable, but layer 0 of the same service holds respondents' names and emails, which suggests
  the exposure is accidental. Not downloaded.
- NJ OZ projects (102 OZ 1.0 points), GA and OK OZ 1.0 project listings: useful for the
  transition-affected priority, not this question.
- DC "OZ Project Submissions" (Survey123): submit-only, not readable. Still a records-request target.

### Records requests, revised
SC, AL, WI, FL, AR and IL no longer need one for the basic who-applied question. Remaining
targets: Maryland (168 nominations with Planned Project Tables), Oregon (106 applications),
North Carolina (340), Indiana, Missouri, California, Arizona, DC, and the scoring sheets
anywhere the layers show only outcomes.

### Security note for WA Commerce
The draft layer `2025_Opp_Zone_WA` (services6.arcgis.com/tboeqGwETr5ppr5Q) allows anonymous
add, edit and delete. Not touched. Worth telling WA Commerce.
