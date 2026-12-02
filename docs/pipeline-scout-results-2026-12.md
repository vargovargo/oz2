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
