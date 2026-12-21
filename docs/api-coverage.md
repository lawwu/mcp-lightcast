# Lightcast API coverage

**Surveyed December 20, 2026** from the [Lightcast API reference](https://docs.lightcast.io/lightcast-api/reference/api-introduction) and the OpenAPI definitions it links.

Lightcast publishes more than forty API families. This server implements a focused subset. Each family has its own OAuth scope and base path. Your Lightcast license decides which families your credentials can use. Access to one family says nothing about access to another.

This page lists every family in the reference and sorts them into three groups: families the server already covered, families this survey added, and families it skipped, with the reason for each.

## Already covered

| Family | Scope | Reference |
| --- | --- | --- |
| Skills | `emsi_open` | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-skills) |
| Titles | `emsi_open` | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-titles) |
| Classification | `classification_api` | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-classification) |
| Similarity | `similarity` | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-similarity) |
| Occupation Benchmark | `occupation-benchmark` | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-occupation-benchmark) |
| Career Pathways | `career-pathways` | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-career-pathways) |
| Job Postings – US | `postings:us` | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-us-job-postings) |
| Core LMI (Agnitio) | `agnitio` | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-core-lmi) |

## Added

| Family | Base path | Scope | Operations implemented | Reference |
| --- | --- | --- | --- | --- |
| Job Postings – UK | `/uk-jpa` | `postings:uk` | Metadata, postings search, single posting, totals, rankings by facet, taxonomy search | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-uk-job-postings), [OpenAPI](https://docs.lightcast.io/lightcast-api/openapi/job-postings-uk.yml) |
| Job Postings – CA | `/ca-jpa` | `postings:ca` | The same six operations | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-ca-job-postings), [OpenAPI](https://docs.lightcast.io/lightcast-api/openapi/job-postings-ca.yml) |
| Job Postings – Global | `/global-postings` | `postings:global` | The same six operations | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-global-job-postings), [OpenAPI](https://docs.lightcast.io/lightcast-api/openapi/job-postings-global.yml) |
| Compensation | `/comp` | `emsiauth` | Estimate, estimates by experience, estimates by MSA, geographies, datarun, SOC version | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-compensation), [OpenAPI](https://docs.lightcast.io/lightcast-api/openapi/compensation-api.yml) |
| Companies | `/companies` | `emsi_open` (follows `LIGHTCAST_OAUTH_SCOPE`, like Skills and Titles) | Metadata, version metadata, search, single company, bulk retrieval, normalization | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-companies), [OpenAPI](https://docs.lightcast.io/lightcast-api/openapi/companies.yml) |
| Profiles – US (aggregates only) | `/profiles` | `profiles:us` | Metadata, totals, rankings by facet | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-us-profiles), [OpenAPI](https://docs.lightcast.io/lightcast-api/openapi/profiles-us.yml) |
| Projected Skill Growth | `/projected-skill-growth` | `projected-skill-growth` | Metadata, projected growth for one skill, skill category, or skill subcategory, optionally within a LOT specialized occupation | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-projected-skill-growth), [OpenAPI](https://docs.lightcast.io/lightcast-api/openapi/projected-skill-growth-api.yml) |
| Projected Occupation Growth | `/projected-occupation-growth` | `projected-occupation-growth` | Metadata, one- to ten-year projected growth for one LOT occupation or specialized occupation, optionally for one US state | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-projected-occupation-growth), [OpenAPI](https://docs.lightcast.io/lightcast-api/openapi/projected-occupation-growth-api.yml) |
| Salary Boosting Skills | `/salary-boosting-skills` | `salary-boosting-skills` | Metadata, salary boosting skills for one SOC, O*NET, LOT occupation, or LOT specialized occupation code | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-salary-boosting-skills), [OpenAPI](https://docs.lightcast.io/lightcast-api/openapi/salary-boosting-skills-api.yml) |

### Why these families

- **UK, Canada, and Global postings** answer the most common question the server could not: demand outside the United States. They share the US contract: a required `filter.when`, native filter fields, and `/postings`, `/totals`, and `/rankings/{facet}`. They also use the same documented taxonomy search, which finds the IDs that filters expect. One client serves all three, but each nation keeps its own scope and base path.
- **Compensation** gives salary percentiles for a title or SOC code in a region, with or without years of experience. Occupation Benchmark offers only one salary dataset for LOT occupations.
- **Companies** turns raw employer names into standard Lightcast company IDs, and retrieves NAICS, staffing, and Fortune 1000 flags. It uses the basic `emsi_open` scope.
- **US Profiles** counts and ranks talent supply, such as the skills, schools, or employers of people in an occupation. The server calls only the aggregate endpoints; see the next section.
- **Projected Skill Growth**, **Projected Occupation Growth**, and **Salary Boosting Skills** were added in follow-ups. They answer common career and training questions (which skills and occupations are gaining demand, and which skills pay more in an occupation) with one small endpoint each.

### Contract notes

- **Canada postings scope.** The Canada overview page names the `postings:ca` scope. The embedded OpenAPI security block names `emsi_open`. The client follows the overview, like the UK (`postings:uk`) and Global (`postings:global`) pages do. If your account needs a different scope, override it with `LIGHTCAST_API_SCOPES='{"postings_ca": "..."}'`.
- **Compensation responses have no `data` envelope.** `/estimate` returns its object directly. `/geographies` returns a bare array, and `/datarun` and `/soc_version` return bare strings. The client returns these shapes unchanged. When there is too little data for an estimate, the service answers HTTP 400; the tool reports that failure and does not invent a value. A `null` regional median in `/by_msa` means the MSA has too little employment to regionalize. It is not a zero.
- **Compensation inputs left out.** The reference marks `lots` as internal and says `model` is ignored. `edlevels` refers to an `/edlevels` endpoint that the reference does not publish. The `configuration` query parameter is for accounts that Lightcast tells to use it. The tools do not accept any of these four.
- **Global postings dataset.** `/global-postings` takes an optional `dataset` query parameter (`global` or `global_plus`). The tools use the documented default, `global`.
- **Profiles.** Only `/meta`, `/totals`, and `/rankings/{facet}` are implemented. Those return counts and rankings, not records of individual people.
- **Projected Skill Growth.** The OpenAPI definition includes a bulk request schema but publishes no path for it, so the client sends one skill per request. The LOT context `level` is free text in the request schema; the only documented value, `specializedOccupation`, is the one the tool sends. A valid skill without enough data returns a `warning`, which is passed through.
- **Projected Occupation Growth.** The request's optional `region` takes a nation (only `us`), a level (`nation` or `state`), and an ID. The reference gives no ID for the `nation` level, so the tool sends a region only for a state, as a 2-digit FIPS code like the reference example (`25`, Massachusetts). Without one it sends no region and the service default applies. LOT codes are checked against the same formats as Salary Boosting Skills before a request is sent.
- **Salary Boosting Skills.** Occupation codes are checked against the formats in the request schema before a request is sent. `lot_version` (`6` or `7`) and `new_taxonomy_versions` are optional query parameters; the tool exposes `lot_version`, and both are left to the service default when omitted. An occupation without enough data returns an empty `skills` list and a `warning`, both passed through.

## Skipped

| Family | Reason | Reference |
| --- | --- | --- |
| Profiles – US: search, samples, single profile | These return records about individual people. An agent-facing tool for that is a privacy decision for the operator, not a default. | [Search](https://docs.lightcast.io/lightcast-api/reference/post_search-2) |
| Profiles – CA, Profiles – Global | Same aggregate shape as US Profiles; candidates for a follow-up that reuses the US client with a nation argument. | [CA](https://docs.lightcast.io/lightcast-api/reference/overview-ca-profiles), [Global](https://docs.lightcast.io/lightcast-api/reference/overview-global-profiles) |
| Job Postings – Company | A company-scoped postings product with its own contract. | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-job-postings-company) |
| Company 2.0 | A newer, separate companies API with the `company` scope and a different request model. Companies (v1) works with the basic scope and was chosen first. | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-company-20) |
| Classification 2.0 | A newer classifier API with the `classification` scope. The server already covers classification through the existing API. | [Overview](https://docs.lightcast.io/lightcast-api/reference/classification2-overview) |
| Market Salary | Overlaps Compensation and Occupation Benchmark salary data. | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-market-salary) |
| Talent Benchmark | A composite of postings, profiles, diversity, and compensation data. The underlying families are now available directly. | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-talent-benchmark) |
| Defining, Distinguishing & Necessary Skills; Occupation Automation Index; Cost of Living Index; Occupational Earnings | Specialized model APIs, lower priority than the families added here. The Core LMI cost-of-living dataset already has a documented upstream limitation. | [DDN](https://docs.lightcast.io/lightcast-api/reference/overview-ddn), [Automation](https://docs.lightcast.io/lightcast-api/reference/overview-occupation-automation-index), [Cost of living](https://docs.lightcast.io/lightcast-api/reference/overview-cost-of-living-index), [Earnings](https://docs.lightcast.io/lightcast-api/reference/overview-occupational-earnings) |
| Resumes: Parse, Resume Classification, Search | Parse needs a separate four-part credential set rather than OAuth client credentials. Resume documents are personal data. | [Parse](https://docs.lightcast.io/lightcast-api/reference/copy-of-overview-parse) |
| Career Coach (Careers, Jobs, Profiles, Assessments, Programs) | Product APIs tied to a Career Coach site subdomain. | [US Careers](https://docs.lightcast.io/lightcast-api/reference/overview-cc-us-careers) |
| Alumni Pathways 2.0 | Institution-specific alumni data. | [Overview](https://docs.lightcast.io/lightcast-api/reference/overview-alumni-pathways) |
| Curricular Skills, IPEDS, Lightcast ACS, Geography (GIS), Input-Output (US) | Education, census, geography, and economic-model APIs outside this server's job, skills, and pay focus. Core LMI already exposes education completions. | [Curricular Skills](https://docs.lightcast.io/lightcast-api/reference/overview), [IPEDS](https://docs.lightcast.io/lightcast-api/reference/overview-ipeds), [ACS](https://docs.lightcast.io/lightcast-api/reference/overview-lightcast-acs), [GIS](https://docs.lightcast.io/lightcast-api/reference/overview-geography), [I-O](https://docs.lightcast.io/lightcast-api/reference/overview-io-us) |

The added families have offline contract tests only. Like every family, they need a live check with an account licensed for them before a release claims they are verified.
