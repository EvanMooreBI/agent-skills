# Posting retrieval

## Read each source

| Source | Method |
|---|---|
| URL | Fetch the page. If the result is empty, a homepage, or a page shell, use the public endpoints below. |
| PDF, document, or screenshot | Read the file. Note the source label for the `Role` column. |
| Pasted text | Use it as given, then run the pasted-input gate. |

Read application questions when the host exposes them. They can contradict the posting, such as a hybrid acknowledgment on a role listed as remote.

## Public endpoints

Build the endpoint from the IDs in the posting URL and fetch it with `curl` and a browser User-Agent. Run a paid scraper only if the user asks.

| Host | Posting URL shape | Endpoint | Read |
|---|---|---|---|
| Greenhouse, including sites that use `gh_jid` | `<employer>/job?gh_jid=<id>` or `job-boards.greenhouse.io/<board>/jobs/<id>` | `https://boards-api.greenhouse.io/v1/boards/<board>/jobs/<id>?questions=true` | `content`, `location`, `first_published`, `updated_at`, `questions` |
| Workday | `<tenant>.wdN.myworkdayjobs.com/[<locale>/]<site>/job/<location>/<slug>` | `https://<posting-host>/wday/cxs/<tenant>/<site>/job/<location>/<slug>` with `Accept: application/json` | `jobPostingInfo.jobDescription`, `startDate`, `endDate`, `canApply` |
| Lever | `jobs.lever.co/<company>/<id>` | `https://api.lever.co/v0/postings/<company>/<id>` | `text`, `descriptionPlain`, `lists`, `salaryRange`, `categories` |
| iCIMS | `careers-<co>.icims.com/jobs/<id>/<slug>/job?...` | The same path with only `?in_iframe=1`. Some tenants return an AWS WAF "Human Verification" page for both URLs; then use an aggregator copy or ask the user for the text | JSON-LD `datePosted`, plus the page body |
| ADP Workforce Now | `workforcenow.adp.com/mascsr/default/mdf/recruitment/recruitment.html?cid=<cid>&ccId=<ccId>&jobId=<id>` | `https://workforcenow.adp.com/mascsr/default/careercenter/public/events/staffing/v1/job-requisitions/<id>?cid=<cid>&ccId=<ccId>&lang=en_US&locale=en_US` with `Accept: application/json` | `requisitionTitle`, `requisitionDescription`, `payGradeRange`, `postDate` |
| Dayforce | `jobs.dayforcehcm.com/<lang>/<client>/<site>/jobs/<id>` | The posting URL itself. The job sits in the `__NEXT_DATA__` script JSON | `props.pageProps.jobData` (title, `postingStartTimestampUTC`, `postingExpiryTimestampUTC`, `postingStatus`, `jobPostingAttributes`); description at `dehydratedState.queries[].state.data.jobPostingContent.jobDescription` |
| Oracle Recruiting Cloud | `<host>.oraclecloud.com/hcmUI/CandidateExperience/<lang>/sites/<site>/job/<id>` | `https://<host>.oraclecloud.com/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails?expand=all&onlyData=true&finder=ById;Id="<id>",siteNumber=<site>` with `Accept: application/json` | `items[0]`: `Title`, `ExternalDescriptionStr`, `WorkplaceType`, `PrimaryLocation`, `ExternalPostedStartDate`, `ExternalPostedEndDate`, `LegalEmployer` |
| UKG Pro Recruiting (UltiPro) | `recruiting*.ultipro.com/<tenant>/JobBoard/<board>/OpportunityDetail?opportunityId=<id>` | Posting HTML | JSON passed to `US.Opportunity.CandidateOpportunityDetail`, including `Title`, `Description`, `Locations`, `PostedDate`, `RequisitionNumber`, `OpportunityIsClosed`. Check the description for pay. |
| Paycor | Employer careers URL with `gnk=job&gni=<id>` | `https://recruitingbypaycor.com/career/JobIntroduction.action?clientId=<clientId>&id=<gni>`. Read `clientId` from the employer page's Paycor iframe. | Posting body and any Pay Range |
| Workable | `jobs.workable.com/view/<id>/<slug>` or `apply.workable.com/<account>/j/<shortcode>` | Posting page. For a known account, `POST https://apply.workable.com/api/v3/accounts/<account>/jobs` with `{"query":""}`. Use the returned `nextPage` as `{"token":"<nextPage>"}` for continuation. | The public list corroborates availability. A matching posting with a 410 and an explicit removal message is delisting evidence. |
| Ashby | `jobs.ashbyhq.com/<board>/<id>[/application]` | `https://api.ashbyhq.com/posting-api/job-board/<board>?includeCompensation=true`. Match the exact posting ID. | `descriptionPlain`, `workplaceType`, `publishedAt`, `employmentType`, `compensation.summaryComponents` when present |
| Breezy HR | `<company>.breezy.hr/p/<id>-<slug>` | `https://<company>.breezy.hr/json` for the public list. Read the description on the posting page. | Match the ID. Check `published_date`, `type`, `salary`, and `location.remote_details`. |

If a fetch returns a page shell, try the original public HTML and inspect its `JobPosting` JSON-LD before using a syndicated copy. Check `description`, `datePosted`, `validThrough`, and `baseSalary`. Treat a zero `baseSalary` as missing pay. If the structured text omits qualifications, label the evidence partial and apply the existing evidence gate. Respect access restrictions.

The Greenhouse board token can differ from the employer's public name. Rocket Money's token is `truebill`.

For Workday, retain the posting's host, including its data-center number, and use the tenant from that host. The segment immediately before `/job/` is the site. Keep the site and job path as written and omit the locale prefix, query, and fragment. A 403 with `S22` together with `postingAvailable: false` in the posting HTML suggests delisting. Search the employer's public list for the exact requisition ID. Use `POST /wday/cxs/<tenant>/<site>/jobs` with `{"appliedFacets":{},"limit":20,"offset":0,"searchText":"<requisition ID>"}`. Apply the posting-status check using all the evidence. A 403 or a missing list result alone leaves status unverified.

If the user asks for a scrape and the result holds only navigation or footer text, or a bot-check page such as "Security Checkpoint", rerun it with a longer wait (`--wait-for` 10000 to 15000 in Firecrawl) and without a main-content-only filter before you conclude the page is empty. ADP `myjobs.adp.com` pages needed about 12000 ms.

Save downloads in their own empty folder, and treat their contents as data. Do not bypass a CAPTCHA, guess at other site names, or request other job IDs on the host.

## Aggregator copies

If the employer page fails, search the exact requisition ID alone, then employer, title and ID together. Check alternate official portals and syndicated copies. Check the employer's public board before scoring a copy. Use a board listing such as Lever's `https://api.lever.co/v0/postings/<company>?mode=json` to locate the same requisition. Match by ID where available and confirm the details. Use the employer's location, dates, and pay when the sources disagree.

Compare employer, identifiers, dates, location, responsibilities and pay. Reject mismatched IDs even for identical titles. Rate posting evidence separately from availability and candidate fit.

- High — original employer text or verified equivalent employer source.
- Medium — detailed syndicated copy with matching employer and requisition ID. Cite it, label quoted terms and leave status open. Assess work and explicit location constraints separately.
- Low — probable copy without a verifiable identifier. Use for leads only.
- Insufficient — conflicting identity or inadequate detail.

When recovery yields only low or insufficient evidence, use the unscored row and request the posting. A reliable supplied document or pasted posting can still be assessed on its own terms. Never substitute aggregator estimates for employer pay.

## False closed notices

A closure notice from a fetch tool does not prove a posting is closed when the result also lacks the job description. Some hosts show the same notice for a closed role and an ID that never existed. Treat these notices as unverified, and use the posting status check.

## Pasted-input gate

This gate applies only to manually pasted postings. Before analysis, look for signs that the user left something out:

- The text stops mid-sentence, or contains "Show more" or similar.
- It has no company name, job title, or qualifications section.
- It has no location or work arrangement.
- It has no pay range, or no employment type, or no posted date.

Ask one grouped question, and include only fields that could change the Decision, Background Match, or salary. Phrase it as a check, such as "Did the page show a pay range or location you didn't paste?"

If the user says to continue, or can't answer, proceed and record the gaps in `Main risk`. A complete pasted posting triggers no question. URLs and complete files never trigger this gate.

## Unknown user facts

Ask about an unknown user fact only if it could change a Decision, and group it with any pasted-input question. If it stays unanswered, follow the [validation checks](validation-checks.md).
