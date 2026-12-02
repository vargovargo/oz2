# Codebook: OZ 2.0 tract application narratives (v1, 2026-12-02)

Each item is the narrative a local applicant (city, county, EDO, tribe) wrote to argue that its
census tract should be nominated as an Opportunity Zone. Washington items are one narrative
field. Wisconsin items are several labeled fields joined: [Provide_a_narrative], [Summary],
[Prioritization], [Supporting_comments_].

Code only what the text says. Do not infer from outside knowledge, do not look anything up,
and do not guess whether the tract was chosen. You are not told the outcome, and it must not
matter. When a field is not stated, use null (numbers) or false (booleans).

Output one JSON object per item, on one line, with exactly these keys:

| key | type | rule |
|---|---|---|
| item_id | str | copy from input |
| named_project | bool | At least one specific project is identified by name, address, or a specific site ("the former Fred Meyer site on Pacific Ave", "Pleasant Harbor resort"). A general area or corridor alone does not count. |
| project_count | int | Number of distinct specific projects meeting the rule above (0 if none). |
| project_names | list[str] | Short names of those projects, max 5. |
| stage | str | The most advanced stage among the named projects: "none", "concept" (an idea or need), "planning" (plan, study or design underway), "entitled" (zoned, permitted, site plan approved), "financing" (capital being raised, investors at the table, funding committed), "construction" (underway or complete). |
| dollar_amount_usd | number or null | The largest private + public project investment figure stated for a specific project or the tract's pipeline, in dollars ("$300 million" -> 300000000). Not tax base, income or grant program totals unrelated to a project. |
| jobs_stated | number or null | Largest number of jobs stated as expected from projects. |
| housing_units_stated | number or null | Largest number of housing units stated as planned. |
| developer_or_investor_named | bool | A specific private developer, company, investor or fund is named. |
| investor_interest_stated | bool | The text says investors, developers or businesses have expressed interest or are ready to invest (named or not). |
| public_investment_cited | bool | Existing or committed public investment in the area is cited (infrastructure, TIF, grants, public land, transit, Recompete, Main Street funding, etc.). |
| plan_cited | bool | An adopted plan is cited (comprehensive, subarea, downtown, master plan, housing study, corridor plan). |
| site_control | bool | The text says the public sector or a named entity owns or controls a site to be developed (public land, land bank, acquired parcel). |
| sectors | list[str] | Any of: housing, affordable_housing, commercial_retail, industrial_manufacturing, mixed_use, hospitality_tourism, healthcare, education_workforce, energy, infrastructure, agriculture_food, childcare, other. Only for projects or development the text proposes. |
| rural_framing | bool | The case leans on rural, small-town or resource-economy decline. |
| need_framing | bool | The case leans on distress statistics (poverty, unemployment, closures, disinvestment). |
| community_benefit_language | bool | Mentions anti-displacement, community benefits, local hiring, or resident/community engagement in shaping the projects. |
| specificity | int 1-5 | 1 = generic need, no projects; 2 = general opportunities or areas; 3 = at least one identifiable site or project, few details; 4 = named project(s) with scale (dollars, units, jobs or acres) or stage; 5 = multiple named projects with scale, stage and named partners. |
| evidence | str | ≤ 25 words quoted from the text that best supports named_project/stage, or "" if none. |

Read each item fully before coding. Be consistent across items: the same wording gets the same code.
