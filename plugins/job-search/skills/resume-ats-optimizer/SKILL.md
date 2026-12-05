---
name: resume-ats-optimizer
description: Optimize resumes for Applicant Tracking Systems, check ATS compatibility, and analyze keyword match
license: MIT
metadata:
  version: "1.1.0"
---

# Resume ATS Optimizer

Read the [workspace and evidence contract](../job-posting-review/references/workspace-contract.md) before using candidate context. Reuse routed factual owners before asking for documents. For whole-career discovery or requested reusable fact updates, use the `career-context-builder` skill; ordinary tasks may ask focused questions and return bounded drafts without onboarding or persistent fact writes.

Specific supported qualitative contributions or outcomes are sufficient; preserve supported numbers without requiring or inventing them. Current records and corrections outrank resumes. Examples are fictional and require their stated facts for reuse. Drafts do not authorize sending, publishing, submission, or edits to other targets.

## When to Use This Skill

Use this skill when the user wants to:
- Optimize their resume for Applicant Tracking Systems (ATS)
- Check if their resume will pass automated screening
- Understand why their applications aren't getting responses
- Mentions keywords like: "ATS", "not getting interviews", "resume not working", "optimize resume", "keyword optimization"

Also use when the user provides a resume file and mentions they're applying to jobs.

## Core Capabilities

- Parse resume and test ATS compatibility
- Extract and analyze keywords against job descriptions
- Identify formatting issues that break ATS parsers
- Report keyword coverage between a resume and a job posting
- Suggest keyword additions and placements
- Generate ATS-friendly formatting recommendations

## How Screening Works

Recent research, all from 2025 or later:

- In a February–March 2025 survey of 384 recruiters ([Jobscan](https://www.jobscan.co/state-of-the-job-search)), 99.7% said they filter applicants in their applicant tracking system (ATS), 76.4% filter on skills, and 55.3% on job title. Recruiters search for the posting's own words, so exact terms matter.
- In a November 2025 study of 25 recruiters ([Enhancv, via IT Brief](https://itbrief.co.uk/story/study-reveals-ats-rarely-auto-rejects-cvs-debunks-75-myth)), 92% said their system does not auto-reject on resume content. Knockout questions, such as work authorization or location, cause most automatic rejections. The often-quoted claim that three quarters of resumes are auto-rejected traces to an unsourced 2012 sales pitch; do not repeat it.
- Hidden text and injected instructions can move AI screening rankings, and vendors now detect them ([ACL Findings 2026](https://aclanthology.org/2026.findings-acl.142/); [Duke Pratt on USENIX Security 2026](https://pratt.duke.edu/news/thwarting-prompt-injection/)). Never use hidden, white, or tiny text.

The recruiter studies were run by vendors that sell resume tools, so treat their percentages as rough signals. Vendor ranking algorithms are not public, so there is no reliable match-percentage target.

For keyword work on a specific posting, follow the [keyword alignment procedure](../resume-tailor/references/keyword-alignment.md) from the `resume-tailor` skill. It covers extraction, the user's keyword bank, placement, and PDF verification.

Common reasons a resume parses or searches badly:
1. Poor formatting (tables, columns, headers/footers)
2. Missing keywords from job description
3. Inconsistent section headers
4. Non-standard fonts or special characters
5. Text embedded in images
6. Incorrect file format

## ATS Compatibility Checklist

### File Format
- ✅ Use .docx or .pdf (not .pages, .odt)
- ✅ PDF must be text-based, not scanned image
- ✅ File name: "FirstName_LastName_Resume.pdf"

### Font & Formatting
- ✅ Standard fonts: Arial, Calibri, Georgia, Times New Roman
- ✅ Font size: 10-12pt for body, 14-16pt for headers
- ✅ No text boxes, tables, or columns
- ✅ No headers/footers (put contact info in body)
- ✅ No images, graphics, or charts
- ✅ Consistent date formats (MM/YYYY)
- ✅ Standard bullet points (•, -, *)

### Section Headers
Use standard, recognizable headers:
- ✅ "Professional Experience" or "Work Experience" (not "Where I've Been")
- ✅ "Education" (not "Academic Background")
- ✅ "Skills" (not "Core Competencies")
- ✅ "Summary" or "Professional Summary"

### Contact Information
```
John Smith
email@example.com | (555) 123-4567 | LinkedIn: linkedin.com/in/johnsmith
San Francisco, CA
```

NOT in header/footer, and avoid:
- ❌ Tables for contact info
- ❌ Special characters in email
- ❌ Multiple phone numbers
- ❌ Full mailing address (city/state is enough)

## Keyword Optimization Process

### Step 1: Extract Job Description Keywords

Identify three types of keywords:

**Hard Skills (Technical)**
- Programming languages (Python, Java, SQL)
- Tools and platforms (Salesforce, AWS, Excel)
- Certifications (PMP, CPA, CFA)
- Methodologies (Agile, Six Sigma, SDLC)

**Soft Skills**
- Leadership, collaboration, communication
- Problem-solving, analytical thinking
- Project management, stakeholder management

**Industry Terms**
- B2B, SaaS, e-commerce
- Enterprise, SMB, mid-market
- ARR, MRR, churn rate

### Step 2: Match Analysis

For each keyword in job description:
1. Check if exact phrase appears in resume
2. Check for synonyms or variations
3. Count frequency of mention
4. Note location (summary, experience, skills)

### Step 3: Report Coverage

List each keyword with its priority, where the posting uses it, and whether the resume has it: Present, Proposed, or Gap with the reason. Do not compute a match percentage; it implies a precision that opaque vendor algorithms do not support.

### Step 4: Keyword Placement Strategy

**Priority 1: Professional Summary (Top of Resume)**
- Include 5-8 most important keywords
- Use naturally in 3-4 sentence paragraph
- Example: "Data Scientist with 5+ years using Python, SQL, and machine learning to drive business insights..."

**Priority 2: Skills Section**
- List keywords explicitly
- Group by category if needed
- Use exact phrasing from job description

**Priority 3: Experience Bullets**
- Incorporate keywords into achievement statements
- Don't force keywords unnaturally
- Use variations throughout

**Keyword Placement Guidelines:**
- Put each critical keyword in Skills, using the posting's exact phrasing, and, where a supported bullet exists, in one bullet that shows the evidence
- Write an acronym's long form once, such as "User Acceptance Testing (UAT)"
- Use a term about three times at most; more reads as stuffing
- Add only keywords the user's records support

## Analysis Output Format

When analyzing a resume, provide this structured report:

```markdown
# ATS COMPATIBILITY REPORT

### File Format Check ✅/❌
- Format: [DOCX/PDF]
- Text extraction: [Success/Failed]
- File size: [X KB/MB]

### Formatting Issues
✅ No tables or columns detected
❌ Contact info in header (move to body)
⚠️  Two different font sizes in skills section

### Keyword Coverage

Use the Keyword coverage table from the [keyword alignment procedure](../resume-tailor/references/keyword-alignment.md#keyword-coverage-table):

| Term | Priority | Posting source | Status | Evidence |
|---|---|---|---|---|
| Stakeholder Management | P1 | Required | Gap: Unanswered | None yet; ask the user |
| Process Improvement | P2 | Responsibilities (2x) | Present | Delivery record |


### Recommended Changes

**1. Add Missing Keywords:**

In Professional Summary, change:
"Experienced project manager with proven track record..."

To:
"Experienced project manager with proven track record in stakeholder management..." (only if the user confirms stakeholder management)

In Experience section, ask before adding a bullet:
Stakeholder management and budget management need evidence. Ask the user what they did and add a bullet only for supported work.

**2. Fix Formatting:**
- Move contact information from header to body of resume
- Make all skill section items same font size (currently 10pt and 11pt mixed)

**3. Strengthen Existing Keywords:**
Ask whether the user's work covered risk management, not only risk mitigation. Change "risk mitigation" to "risk management" only if their evidence supports the broader term

```

## Common ATS Failure Patterns

### Pattern 1: Creative Formatting
```
❌ PROBLEM:
[Two-column layout with graphics]
[Skill bars and proficiency charts]
[Text in colored boxes]

✅ SOLUTION:
- Single column layout
- Text-only skills list
- Simple bullet points
```

### Pattern 2: Unconventional Section Names
```
❌ PROBLEM:
"My Journey" (instead of Experience)
"What I Bring to the Table" (instead of Skills)
"Academic Pursuits" (instead of Education)

✅ SOLUTION:
Use standard headers ATS recognizes
```

### Pattern 3: Missing Keywords
```
❌ PROBLEM:
Job requires: "Python, SQL, Data Visualization"
Resume says: "Programming, databases, making charts"

✅ SOLUTION:
Use exact terminology from job description
```

### Pattern 4: Keyword Stuffing
```
❌ PROBLEM:
Skills: Python, Python programming, Python developer, Python expert, Python specialist, Advanced Python...

✅ SOLUTION:
Skills: Python, SQL, JavaScript, React, Node.js
(Then incorporate naturally in bullets)
```

## Industry-Specific Considerations

### Tech Resumes
- Emphasize programming languages and frameworks
- Include GitHub, portfolio links in Skills section (not header)
- Certifications and courses matter highly

### Business/Finance
- Focus on software proficiency (Excel, SAP, Salesforce)
- Certifications critical (CPA, CFA, PMP)
- Industry keywords (P&L, ROI, KPI)

### Healthcare
- Licenses and certifications required
- Specific systems (Epic, Cerner, MEDITECH)
- Compliance keywords (HIPAA, Joint Commission)

### Marketing
- Platform expertise (HubSpot, Salesforce, Google Analytics)
- Channel keywords (SEO, PPC, email marketing)
- Metrics and results-driven language

## Edge Cases & Special Situations

### Career Changers
- Focus on transferable skills
- Use keywords from TARGET industry, not just current
- May need two resume versions for ATS

### Recent Graduates
- Education section becomes priority for keywords
- Include relevant coursework, projects
- Internships count as experience - use those keywords

### Executive Level
- ATS still matters for senior roles
- Focus on strategic keywords
- Include board experience, P&L size, team size

### Gaps in Employment
- Use years only (not months) if it helps
- Include freelance/consulting with keywords
- Volunteer work can include relevant keywords

## Implementation Checklist

When helping user optimize for ATS:

1. ✅ Scan current resume for ATS compatibility issues
2. ✅ Analyze job description for required keywords
3. ✅ Build the keyword coverage table
4. ✅ Identify specific missing keywords
5. ✅ Suggest exact placements for new keywords
6. ✅ Flag formatting problems
7. ✅ Provide before/after examples
8. ✅ Recheck coverage after suggested changes, including the exported PDF
9. ✅ Verify file format and naming
10. ✅ Confirm the PDF text extracts cleanly

## Success Metrics

After optimization, the resume should:
- Carry every supported critical keyword from the posting
- Pass ATS parsing test (all sections recognized)
- Have zero formatting errors
- Use each critical keyword in Skills, and in an evidencing bullet where one exists, about three times at most
- Read naturally (not keyword-stuffed)
- Be ready to submit immediately
