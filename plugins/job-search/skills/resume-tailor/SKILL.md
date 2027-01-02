---
name: resume-tailor
description: Tailors an existing resume to one job posting without inventing experience. Use for "tailor my resume", matching a job description, adding supported keywords, or making a targeted copy. Not for rewriting single bullets (resume-bullet-writer) or deciding whether to apply.
license: MIT
metadata:
  version: "1.4.1"
---

# Resume Tailor

Read the [workspace and evidence contract](../job-posting-review/references/workspace-contract.md) before using candidate context. Reuse routed factual owners before asking for documents. For whole-career discovery or requested reusable fact updates, use the `career-context-builder` skill; ordinary tasks may ask focused questions and return bounded drafts without onboarding or persistent fact writes.

Specific supported qualitative contributions or outcomes are sufficient; preserve supported numbers without requiring or inventing them. Current records and corrections outrank resumes. Examples are fictional and require their stated facts for reuse. Drafts do not authorize sending, publishing, submission, or edits to other targets.

## When to Use This Skill

Use this skill when the user wants to:
- Customize their resume for a specific job posting
- Adjust their resume to match job requirements
- Create a targeted version of their resume
- Mentions: "tailor resume", "customize resume", "target role", "specific job", "match job description"

Reuse the current posting review and audited ledger. Use the `job-description-analyzer` skill for missing analysis. Check applicable skill descriptions. When available, use the `resume-bullet-writer` skill for bullet changes and the `resume-ats-optimizer` skill for searchability. Apply available prose or documentation guidance to wording and handoff notes. Standalone installs can apply the evidence and keyword checks here without those writing aids. Preserve voice, layout, employer attribution, official titles, metric scope and assisted-use limits.

**Keywords:** For every tailoring, follow the [keyword alignment procedure](references/keyword-alignment.md). It extracts the posting's valuable terms, checks them against the user's keyword bank, asks the user once about unbanked terms, checks permitted placements and verifies the saved text. Defer PDF checks to the authorized export stage. Its `scripts/keyword_bank.py` does the bookkeeping when a shell is available.

## Approved copies

A user selection from the `job-posting-review` skill or a direct request for a new copy authorizes only the named posting, master and scope. Honor conditional selections and carry forward open eligibility checks. Review only, an unselected recommendation or a request for proposed wording authorizes no copy. Resolve ambiguities before writing. For native Google Docs use the [copy and review procedure](references/google-docs.md). For other formats use the same authorization, identity, collision, readback and independent review checks with the supported storage tools.

Keep light changes within the approved 30-minute scope. Group valuable unbanked terms before introducing claims. If a necessary correction or keyword change would exceed scope, flag it and ask before expanding. Keep bank writes under separate authority.

## Core Capabilities

- Reorder experience sections by relevance to target role
- Adjust professional summary for specific position
- Add missing supported keywords from the job description, using the keyword alignment procedure
- Modify bullet points to match job requirements
- Maintain authenticity while optimizing match
- Create multiple targeted resume versions

## The Tailoring Philosophy

**Key Principle:** You're not lying or fabricating - you're HIGHLIGHTING the most relevant parts of your true experience.

Think of your full experience as a library of achievements. Tailoring means selecting the books that best fit what each employer is looking for.

## Tailoring Process

### Step 1: Check the current analysis
- Start from its graded requirement ledger. Prioritize underrepresented Essential and Core work. For transferable evidence, describe the actual work and tool at the documented depth. Never claim the missing qualification or imply proficiency from assisted use. Recheck legacy grades and current evidence before drafting.
- Identify required skills and keywords with the keyword alignment procedure
- Note the company's priorities
- Understand the role's primary responsibilities

### Step 2: Audit Your Resume
For each section, ask:
- Does this support my candidacy for THIS specific role?
- Is there a better way to phrase this for THIS job?
- Should this be higher or lower in priority?

### Step 3: Make Strategic Adjustments

**Professional Summary:** Rewrite to mirror the job's key requirements

**Skills Section:** Reorder to put most relevant skills first, add missing keywords

**Experience:** 
- Reorder jobs only within an approved deeper rewrite
- Swap bullet points to lead with most relevant achievements
- Add keywords naturally into existing bullets

**Education:** Highlight relevant coursework, certifications

## Section-by-Section Tailoring Guide

### Professional Summary

This is your "elevator pitch" - customize for each application.

**Generic Summary (AVOID):**
```
Results-driven professional with 5 years of experience in business operations. Strong analytical and communication skills. Looking for a challenging opportunity to grow.
```

**Tailored for Operations Manager Role:**
```
Operations Manager with 5 years optimizing supply chain processes and reducing costs by 25%. Expertise in Lean Six Sigma, vendor management, and cross-functional team leadership. Track record of improving operational efficiency while maintaining quality standards.
```

**Tailored for Project Manager Role (Same Person):**
```
Project Manager with 5 years leading cross-functional initiatives from concept to delivery. PMP-certified with expertise in Agile methodology, stakeholder management, and budget oversight. Track record of on-time, under-budget project delivery across $10M+ portfolios.
```

### Skills Section Reordering

**Job Description Emphasizes:** Data analysis, SQL, Python, stakeholder communication

**Before (Generic Order):**
```
Skills: Microsoft Office, Communication, Project Management, Python, SQL, Data Visualization, Leadership
```

**After (Tailored Order):**
```
Skills: SQL, Python, Data Analysis, Data Visualization, Stakeholder Communication, Project Management, Microsoft Office
```

### Experience Section

**Strategy 1: Reorder Jobs**

If your most recent job is less relevant than a previous role:

**Before:**
1. Marketing Coordinator (current, but applying for data role)
2. Data Analyst (previous, highly relevant)

**After:**
1. Data Analyst (labeled with dates, moved up)
2. Marketing Coordinator (still included, but secondary)

**Strategy 2: Swap Bullet Order**

Lead with bullets most relevant to the target role.

**Applying for Management Role - Lead with:**
- "Led team of 12..."
- "Managed budget of $2M..."

**Applying for Technical Role - Lead with:**
- "Developed automated system..."
- "Analyzed 500K+ data points..."

**Strategy 3: Adjust Bullet Language**

Incorporate job description keywords while staying truthful.

**Job Description Says:** "stakeholder management"
**Your Bullet Says:** "Worked with various teams"
**Tailored Version:** "Collaborated with teams"

The supplied evidence supports collaboration, not management, a department count or an alignment outcome. Ask a focused question before adding those claims; do not insert the job keyword by upgrading responsibility.

## Tailoring Templates

### For Each Job Application, Create:

```markdown
## RESUME TAILORING PLAN

**Target Position:** [Job Title]
**Company:** [Company Name]
**Requirement ledger:** [From JD Analyzer]

### Summary Customization
**Current:** [Your current summary]
**Tailored:** [Rewritten for this role]

### Skills Reordering
**Current Order:** [List]
**New Order:** [Reordered list with added keywords]
**Keywords Added:** [New skills from JD]

### Experience Adjustments

**Job 1: [Title]**
- Bullet to emphasize: [Which bullet to lead with]
- Keyword to add: [What phrase to incorporate]
- Bullet to de-emphasize: [Move down or remove if space needed]

**Job 2: [Title]**
[Same structure]

### Other Adjustments
- Education: [Any relevant coursework to add]
- Certifications: [Any to highlight]
- Projects: [Relevant projects to include]
```

## Common Tailoring Scenarios

### Scenario 1: Technical Role at Non-Tech Company

**Challenge:** They want technical skills but also business acumen

**Strategy:**
- Lead with technical achievements
- Describe a supported qualitative contribution/context or outcome; include business impact only when evidenced
- Add "translated technical concepts for business stakeholders"

### Scenario 2: Management Role (But You've Done Both IC and Management)

**Challenge:** Show leadership without abandoning technical credibility

**Strategy:**
- Summary: Emphasize leadership
- Experience: Lead with team management bullets
- Keep some technical bullets to show you understand the work

### Scenario 3: Startup (But You've Worked at Big Companies)

**Challenge:** Show you can thrive in ambiguity and wear many hats

**Strategy:**
- Highlight cross-functional work
- Emphasize initiative and self-starting
- Show scrappy, creative problem-solving
- De-emphasize rigid processes and large team structures

### Scenario 4: Big Company (But You've Worked at Startups)

**Challenge:** Show you can work within structure and at scale

**Strategy:**
- Emphasize process improvement
- Highlight work that scaled
- Show collaboration across teams
- Use supported qualitative contributions or supported metrics; do not infer scale or impact

## Keyword Integration Rules

### DO:
- Add keywords that truthfully describe your work
- Use exact phrasing from job description when accurate
- Place keywords naturally in context
- Put each key term in Skills and, where a supported bullet exists, in one bullet that evidences it
- Never use hidden, white, or tiny text

### DON'T:
- Add skills you don't actually have
- Keyword stuff (more than about three uses of a term)
- Create a different meaning than your actual experience
- Sacrifice readability for keyword density

## Truth vs. Tailoring Line

**Acceptable Tailoring:**
- Reordering true information
- Emphasizing relevant experience
- Using industry-standard terminology
- Adding context to vague statements
- Matching language style to job description

**Unacceptable (Lying):**
- Adding skills you don't have
- Changing numbers or metrics
- Creating fake experiences
- Claiming titles you didn't hold
- Stating certifications you don't have

## Version Management

### Use Maintained Facts and an Existing Resume
- Follow the routed current factual records and their supporting evidence
- A master resume is an optional drafting reference, not factual authority over current records or user corrections
- Use the actual resume catalog; preserve existing names and local or Drive locations

### Create Targeted Versions

Use the native naming rule for Google Docs. The examples below apply to other formats.
- Name files clearly: "JohnSmith_Resume_ProductManager_TechCorp.pdf"
- Track which version went to which company
- Save tailoring notes for interview prep

### Version Naming Convention
```
[LastName]_Resume_[TargetRole]_[Company]_[Date].pdf

Examples:
- Smith_Resume_PM_Google_Jan2024.pdf
- Smith_Resume_DataAnalyst_Meta_Jan2024.pdf
- Smith_Resume_General_Master.docx (your master file)
```

## Quick Tailoring Checklist

Check the draft and, at authorized export, the final file.

1. ✅ Summary reflects the target function within the keyword title rule
2. ✅ Prioritize supported skills against the posting; leave unmet requirements unclaimed
3. ✅ Most relevant experience is positioned first
4. ✅ Each job's top bullet addresses job's key requirement
5. ✅ Keywords from JD appear naturally throughout
6. ✅ Company/industry terminology is used correctly
7. ✅ All claims are truthful
8. ✅ File is named appropriately
9. ✅ ATS formatting maintained
10. ✅ Check native pagination when available. Confirm page count from a real PDF after the last write at authorized export
11. ✅ Saved for interview prep reference

## Output Format

For each selection give the role, link to the new copy, changes, readback and independent review results, native pagination and unresolved items including PDF checks. For a blocked selection give the reason and any partial copy link. Use the following structure for change notes:

```markdown
# TAILORED RESUME CHANGES

## Target: [Job Title] at [Company]

### Summary Changes
**Before:** [Original]
**After:** [Tailored version]
**Keywords Added:** [List]

### Skills Section
**New Order:** [Reordered list]
**Added:** [New keywords]
**Removed:** [If any, for space]

### Experience Changes

**[Company Name] - [Title]**
- Move bullet X to position 1
- Modify bullet Y: [Before → After]
- Add keyword "[phrase]" to bullet Z

[Repeat for each relevant job]

### Keyword Coverage
[The Keyword coverage table from the keyword alignment procedure]

### Overall Changes Summary
- Keywords added: X
- Bullets modified: Y
- Sections reordered: Yes/No
```

## Implementation Notes

- Start with the audited ledger and fill missing analysis
- Keep tailoring changes documented for interview prep
- Resolve factual claims through current records and user corrections; resumes remain downstream drafts
- Never sacrifice ATS compatibility for tailoring
- Verify keywords with the keyword alignment procedure's Verify step, including the PDF at authorized export
