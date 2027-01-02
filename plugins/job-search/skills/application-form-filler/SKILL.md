---
name: application-form-filler
description: Answers job application form questions from the candidate's records and the posting, and audits a filled form. Use for "fill this out", screening questions, or Greenhouse, Lever, Ashby and Workday fields. Not for cover letters or resumes.
license: MIT
metadata:
  version: "1.1.1"
---

# Application Form Filler

Read the [workspace and evidence contract](../job-posting-review/references/workspace-contract.md) before using candidate context. Reuse routed factual owners before asking for documents. For whole-career discovery or requested reusable fact updates, use the `career-context-builder` skill; ordinary tasks may ask focused questions and return bounded drafts without onboarding or persistent fact writes.

Specific supported qualitative contributions or outcomes are sufficient; preserve supported numbers without requiring or inventing them. Current records and corrections outrank resumes. Examples are fictional and require their stated facts for reuse. Drafts do not authorize sending, publishing, submission, or edits to other targets.

## When to Use This Skill

Use this skill when the user wants to:
- Answer specific questions on a job application form
- Fill out text fields on Greenhouse, Lever, Ashby, Workday, or any ATS
- Write responses to "tell us about yourself" or "why do you want to work here" prompts
- Get clean, copy-pasteable answers to application questions
- Mentions: "fill this out", "what do I write here", "answer this question", "application form", "form field"

## Core Principle

Application form answers should be direct and specific — not a cover letter crammed into a text box. Each field has a purpose. Answer that purpose clearly, then stop.

**The answer should feel like:** A real person typed it, not a template was filled in.

## Before Answering

Always read:
1. **The job description** — mirror its language and priorities
2. **The routed career records and candidate's CV/profile** — pull supported projects, roles, contributions, and qualitative or quantitative evidence
3. **The specific question** — answer exactly what was asked, not what you wish was asked

Use supplied or routed records, profiles, and job descriptions before asking for them. If the required context is still unavailable, ask only for the missing inputs. Never invent personal motivation or opinions; ask when material, or label proposed wording for the user to confirm.

## Filling a Whole Form From Records

When the workspace routes to structured application records, such as contact details, self-identification answers, employment history, references, and standing rules, enter every documented answer from them the same way on every run. The [field audit reference](references/field-audit.md) defines the records format, the field inventory, the statuses, and `scripts/field_audit.py`.

- **Attachments.** Stage a copy in a location the upload tool can read. After attaching, verify the visible filename and remove the staged copy once it is no longer needed. Confirm submission only from visible confirmation or an actual receipt. Breezy's hidden "Application Submitted" template text alone does not establish submission.
- **Final-pass audit.** Before handoff, list every visible field on every step, required and optional, with its mapped record key. Run `validate` on the exported records, then `audit` on the inventory. Fix every `FILL`, `MISMATCH`, and `UNMAPPED-MATCH`, and run it again. A remaining `ASK` or `UNVERIFIED` means the application waits for the user with each field listed. When a review screen omits a field, check it on its original step or mark it `unverified`. Each handoff includes a **Field audit** section and states the submit date that a computed start date assumes.
- **Decline versus blank.** A recorded decline means choosing the form's decline-to-answer option. Never leave an optional self-identification field blank when the records hold a decline. Blank means "no answer recorded", not "declined".
- **One contact control per employer entry.** A "may we contact" permission is per employer. Each employer entry on the form has its own control, and each is set from that employer's record, never copied from another entry.
- **Routine notices by meaning.** Match a routine privacy or data-handling notice by meaning against the records' notice rule, not by exact wording. Pause for the user when a notice also covers marketing, unrelated data sharing, AI screening, a background or credit check, an attestation, a signature, or account creation. A standalone consent or authorization always goes to the user, even when a screening answer says they are willing to proceed.
- **Four write checks.** Write to the records only when the workspace gives you write access to them; otherwise report proposed updates and write nothing. When the user gives a new answer, record it as a reusable row. Confirm each change with the user before writing, log every changed cell, read the records back and validate them, and list each change under **Record updates made** in the final report. The reference has the details and the limits on what you may propose on your own.

## Question Types and How to Handle Each

---

### Type 1: Experience/Background Questions

**Examples:**
- "How many years of experience do you have with [technology]?"
- "Describe your experience with [domain]"
- "What backend frameworks have you used?"

**Format:**
```
[Technology/skill] — [X years]. [One sentence on what you used it for, with a
specific project or context]. [Optional: secondary tools in the same category].
```

**Rules:**
- Lead with the most used/relevant technology
- Give years honestly — don't inflate
- Anchor every claim to a real project or role
- For "describe experience" questions: 2-4 sentences max, one project per sentence
- If experience is indirect (adjacent domain), say so and pivot to what is relevant

---

### Type 2: Why This Company / What Interests You

**Examples:**
- "Why do you want to work at [Company]?"
- "What interests you about this role?"
- "Why are you a good fit?"

**Format:**
```
[Specific thing about the company/role that's genuinely interesting — not generic].
[How that connects to something the candidate has actually worked on].
[Optional: one line on why this domain, not just this company].
```

**Rules:**
- Must be specific to this company — no boilerplate
- Research the company before answering if needed
- Connect to real work, not aspirations
- Keep it under 150 words for a form field
- Don't repeat the JD back to them

---

### Type 3: Portfolio / Work Samples

**Examples:**
- "Include any other samples of work you're proud of"
- "Link to relevant projects or repositories"
- "Describe a project you've built end-to-end"

**Format:**
List projects with one-line descriptions and links. Lead with the most relevant.

```
[Project Name] ([live URL] | [github URL]) — [one line: what it is and one
proof point]. [Stack if relevant].
```

**Rules:**
- Only include projects relevant to the role
- Include verified links when available; never invent a link or disclose restricted work
- If the project has paying users or measurable usage, say so — once
- Don't pad with irrelevant projects to look prolific

---

### Type 4: Technical Skill Questions

**Examples:**
- "Which frontend frameworks have you used most extensively?"
- "Rate your proficiency in Python"
- "Describe your experience with cloud infrastructure"

**Format:**
For open-text fields:
```
[Primary skill] — [X years]. [Specific use: what you built with it, in what context].
[Secondary skill] — [X years]. [Same].
[Note any relevant gaps honestly].
```

For rating/dropdown fields: pick the honest level — don't optimize for the highest rating if it's not accurate.

**Rules:**
- Years + context beats years alone
- Acknowledge gaps rather than hiding them
- If asked to rate, rate honestly — inflated ratings create problems in technical interviews
- For stacks you've used but not recently, note it

---

### Type 5: Open-Ended / "Tell Us About Yourself"

**Examples:**
- "Tell us about yourself"
- "Describe your professional background"
- "What are you looking for in your next role?"

**Format:**
```
Current role + what you do there (1 sentence).
Relevant prior experience, briefly (1 sentence).
What you're looking for / why this role (1-2 sentences — specific to the company).
Optional: one project or side work that's relevant (1 sentence).
```

**Rules:**
- Start with the current or most recent role, using the correct employment status and tense
- Keep to 100-200 words for most form fields
- End on the forward-looking note (what you want, not where you've been)
- No trait statements ("I'm passionate about...") — just facts and projects

---

### Type 6: Situational / Behavioral Questions

**Examples:**
- "Describe a time you solved a complex technical problem"
- "Tell us about a project you led end-to-end"
- "How do you handle working across multiple teams?"

**Format:** Condensed STAR (no labels, just flow)

```
[Context in one sentence]. [What you specifically did — 2 sentences]. [Outcome
with a metric if possible — 1 sentence].
```

**Rules:**
- Be specific — name the project, the tech, the team size
- Don't generalize ("I always approach problems by...")
- Keep to 150-250 words
- First-person, active voice throughout
- End with the result, not the lesson learned (save that for interviews)

---

### Type 7: Opinion / Vision Questions

**Examples:**
- "Which technologies do you think are most important for the future?"
- "What would you learn if you had unlimited time?"
- "Where do you see AI/[domain] in 5 years?"

**Format:**
Answer with a genuine opinion. Pick one or two things and explain the reasoning briefly.

**Rules:**
- Have an actual point of view — vague answers are forgettable
- Ground opinions in domain knowledge or real experience
- Keep to 100-150 words
- Don't hedge everything — commit to a view, acknowledge it's one perspective

---

## Output Format

Always wrap the answer in a plain code block so it's clean to copy-paste:

```
[Answer text here]
```

If providing multiple answers (one per field), use separate code blocks with a label above each:

**Years of React experience:**
```
[Confirmed duration]. Used [framework] on [supported project], where I
[documented contribution]. [Supported secondary framework, if relevant].
```

**Describe your backend experience:**
```
...
```

## Length Calibration

| Field type | Target length |
|------------|---------------|
| Single-line text | 1 sentence |
| Short answer | 2-4 sentences |
| Long answer / textarea | 100-250 words |
| "Describe your experience" | 150-300 words |
| "Tell us about yourself" | 100-200 words |
| Portfolio / links section | List format, no prose |

When in doubt, shorter is better. Recruiters skim form answers. The goal is to be clear and memorable, not comprehensive.

## Common Mistakes to Avoid

**Repeating the JD:**
❌ "I am interested in this role because you are looking for someone to build scalable backend systems..."
✅ "What caught my attention was the real-time constraint — healthcare data at milliseconds latency is a different class of problem than most backend work."

**Generic trait claims:**
❌ "I am a fast learner who thrives in collaborative environments"
✅ [Just describe the actual work — the traits come through]

**Over-qualifying:**
❌ "While I may not have exactly 5 years, I believe my experience..."
✅ "The role mentions 5 years — I'm at 3, but the systems I've shipped are production-facing."

**Listing without context:**
❌ "React, Vue, Angular, Next.js, TypeScript, Node.js..."
✅ "[Framework] is my primary frontend framework — [confirmed duration] on [supported projects]. [Other tools and their actual usage limits, if relevant]."

**Padding to fill space:**
❌ Adding projects or experience that aren't relevant just to look prolific
✅ Include only what's relevant to this specific role
