# RAVEN — Skill Gap Analyzer

RAVEN compares the evidence in a student's resume or profile with any job posting — engineering, healthcare,
business or tech — scores the match, and turns every gap into a learning action that counts as evidence once completed.

**Fastest path:** create an account → **Quick Match** → paste a job posting → upload your resume → *Match my resume*.

**Guided path:** My Profile (type it in or *Import from your resume*) → Job Analysis (pick or paste a job) →
*Confirm requirements* → Results → *Run analysis* → Recommendations → Progress → Reports (PDF/CSV).

## 1. Requirements
- Python 3.10+ and pip · Windows, macOS or Linux

## 2. Setup
```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
Or double-click `run_windows.bat` / run `bash run_mac_linux.sh`. Open http://localhost:8501.

## 3. Administrator account
No password is built into the app. On first start RAVEN creates one administrator:
- set `RAVEN_ADMIN_EMAIL` and `RAVEN_ADMIN_PASSWORD` before the first start to choose them, **or**
- leave them unset and RAVEN prints a randomly generated password **in the terminal** where you ran `streamlit run`.

Sign in with it, then change it in Settings. Databases created by older versions that still use the old demo password
show a red warning on the Admin page until it is changed. Students create their own accounts on the sign-in page.

## 3b. Security and privacy (v8)
- Passwords: PBKDF2-SHA256 with a per-user salt; the hash never leaves the data layer or enters the session.
- Sign-in: 5 failed attempts within 5 minutes lock that email for 5 minutes. Passwords need 8+ characters with a letter and a number.
- Everything a user or a job posting supplies is HTML-escaped before display; links are kept only if they are http(s).
- Job postings a student pastes are private to that student. Logging out clears the whole browser session.
- Uploads: PDF/DOCX/TXT up to 10 MB; password-protected, scanned or damaged files get a clear message.
- Settings → *Download my data* (JSON) and *Delete my account* (removes the user and everything they own).
- Configuration in `.streamlit/config.toml` (upload limit, XSRF protection, no usage statistics, error details hidden).

## 4. Main workflow
1. Register/login.
2. Complete My Profile, add education, coursework, skills, projects, certifications and experience.
3. Optionally upload a PDF or DOCX resume. Extracted evidence is shown for confirmation.
4. Open Job Analysis and search the included sample job dataset or paste a job description manually.
5. Review and confirm extracted requirements. Priority is Required / Preferred / Unclear; uncertain priorities remain Unclear.
6. Run Skill-Gap Analysis.
7. Review results, supporting evidence, gap-linked recommendations and score.
8. Export a PDF report or CSV.
9. In Progress, record activities and run a new analysis to compare saved snapshots.
10. An administrator can manage the skill taxonomy and recommendation resources.

## 5. Design and implementation notes
- The frontend is Streamlit; it calls application/service functions and never writes SQL directly.
- `ApplicationService` coordinates workflows.
- `JobPostingRetrievalService` searches the included sample dataset and, when configured, the official Adzuna Jobs API. No scraping is performed.
- `AIAnalysisPipeline` performs local, explainable extraction and evidence matching with a controlled taxonomy (290 skills with English and Korean aliases, "implies" and "related" links). No external API key is required.
- `Repository` owns database reads/writes.
- Each analysis is stored as a dated snapshot. Earlier snapshots are not overwritten.
- The match score is weighted by priority (see section 5c).
- "Missing" means no adequate evidence was found in the submitted profile; it does not prove the student lacks the skill.
- For a public deployment, also put the app behind HTTPS, schedule database backups, and use an approved job-data provider (see section 7).

## 5b. What changed in this version
- Rebuilt UI: custom theme, sidebar navigation, workflow stepper, KPI cards, Plotly gauge/donut/priority charts.
- Separate Results, Recommendations (Planned / In Progress / Completed board) and Progress pages, matching the LLD navigation.
- Snapshot comparison with per-skill improved/declined status.
- Fixes: broken `.streamlit/config.toml`; recommendation status updates that never persisted; job evidence is now the matching sentence, not the first 500 characters.


## 5c. How requirements are extracted and the score is calculated (v7)
**Requirement priority** is read from the posting's structure, the way LinkedIn-style postings are written:
- Block headings set the section: *Requirements / Qualifications / What you'll bring / Must have* → **Required**;
  *Nice to have / Preferred qualifications / Bonus / Good to have* → **Preferred**;
  *What you'll do / Responsibilities* → **Unclear**; *About us / Benefits / Equal opportunity* → ignored.
- Inline headings (`Required: Python, SQL.`) apply to that sentence only.
- Cue words inside a clause adjust it: "Docker **is a plus**" under Requirements becomes Preferred; under a neutral section,
  "must", "required", "proficient in", "3+ years" make it Required. Anything under *Nice to have* stays Preferred.

**Matching** each requirement against profile evidence:
| Status | When |
|---|---|
| Matched | A profile entry names the skill or an alias (direct), or names a more specific skill that demonstrates it (implied: PyTorch → Deep Learning → Machine Learning; PostgreSQL → SQL). |
| Partially Matched | The skill appears only in an entry marked *in progress / beginner / familiar with*, **or** a related skill is present (Power BI ↔ Tableau; SQL for PostgreSQL; Machine Learning for Deep Learning). A programming language alone does not count towards a framework (Python ≠ Django). |
| Missing | No direct, implied or related evidence. |

**Score** = Σ(weight × credit) ÷ Σ(weight) × 100
- weight: Required **3**, Unclear **2**, Preferred **1**
- credit: Matched **1**, Partially Matched **0.5**, Missing **0**

Example: Required Python (Matched), Required SQL (Missing), Preferred Docker (Missing), Unclear Tableau (Partial)
→ (3×1 + 3×0 + 1×0 + 2×0.5) ÷ (3+3+1+2) = 4 ÷ 9 = **44.4%**.
The old unweighted formula gave 37.5% here and, worse, treated a missing *Nice to have* the same as a missing *Required* skill.
When every requirement has the same priority, the new formula gives the same number as the LLD formula.

### Bugs fixed in v7
1. Required/Preferred came out wrong for postings written with bullet lists: whitespace was collapsed before sentence splitting (and the code searched for a literal backslash-n), so a whole bullet list became one "sentence" and every skill in it took whichever cue word appeared anywhere in the list.
2. TF-IDF similarity gave false *Partially Matched* results whenever two texts shared a common word ("Statistics for **Data** Science" counted towards *Data Visualization*; "Machine **Learning**" towards *Deep Learning*).
3. `status = "Matched" if len(exact) >= 1 else "Partially Matched"` could never produce a partial from explicit evidence, so in-progress certificates counted as full matches.
4. Company blurbs and benefits sections created requirements ("we use AWS", "Excel training budget").
5. Coarse taxonomy merged distinct tools (Tableau, Power BI and matplotlib were one skill) and ambiguous aliases (`py`, `ml`, `cloud`, `presentation`) matched unrelated text. Words like *react*, *excel*, *go* are now only matched in their capitalised technical form.
6. The score ignored priority (see above).
7. Seed taxonomy changes never reached existing databases (`INSERT OR IGNORE`); seeds now refresh when the seed files change.

## 5d. Job board (v7)
- **Browse jobs**: 128 sample postings across engineering, healthcare, business and tech, all in South Korea (72 Korea-specific) with
  search, location, experience level, on-site/remote, job type and date-posted filters, sorted by **best match** for the
  signed-in student. Each card shows the match % and "x/y required skills"; the detail pane shows ✓ / ◐ / ✕ per skill.
- **Live search**: optional, via the official Saramin API (section 7); every live posting links to its original page.
- **Paste a job description**: paste any real posting (e.g. copied from LinkedIn) with its headings; it is extracted the same way.

## 5e. Quick Match (v7.1)
One screen: job posting (paste, upload a file, or pick from the job board) + resume (upload, or reuse the one saved
to your profile). The resume is split by its headings (Skills, Projects, Experience, Certifications, Education…;
Hobbies/References are ignored) and each line is treated as evidence, so "Familiar with: Docker" counts as partial.
| Figure | Meaning |
|---|---|
| Overall match | Weighted score from section 5c |
| Fit level | Strong ≥ 75% with (almost) every required skill met · Good ≥ 60% · Partial ≥ 40% · Low below |
| Skills matched | Fully matched skills / skills the posting asks for (partial and missing shown alongside) |
| Skill match % | Fully matched ÷ total, every skill weighted equally |
| Required skills met | Matched Required skills / Required skills |
The fit level describes how much of the posting the resume evidences. It is deliberately **not** called a hiring
probability: no data in this project could support such a number. Years of experience are detected and shown as a
reminder but not scored.

## 5f. v7.2 — re-analysis after learning, and any field of work
**Completed learning now counts as evidence.** Previously, marking a recommendation *Completed* changed nothing in the
data used for matching, so re-analysis always produced the same score. Now:
- Recommendations moved to *Completed* (or activities logged as *Completed* on the Progress page) are added as evidence
  ("Completed: <action> — <skills>") to every analysis and Quick Match. The latest status wins, so moving an item back to
  *Planned* (or **Remove** under *Completed learning* on the Progress page) takes the credit away again.
- Moving a recommendation to/from *Completed* re-analyzes automatically and saves a new snapshot (earlier ones are kept).
- Statuses of actions you already started carry over into the new snapshot.
- **Quick Match** keeps your inputs, recalculates live, has **Re-check now**, **Mark as completed** on each gap and
  **Done ✓** on each suggested action, shows the change since the last check, and keeps a match history per job.

**Any field of work.**
- Taxonomy grew from 118 to 274 skills: mechanical, civil/construction, electrical, electronics/VLSI, chemical/process,
  manufacturing & quality, healthcare/nursing, finance & accounting, sales & marketing, HR, supply chain, legal,
  teaching and hospitality, plus degrees and disciplines (B.E. Mechanical, B.Sc Nursing, B.Com, …).
- **Skills that are not in the taxonomy are still found.** Phrases are taken from the Requirements / Nice to have
  bullets ("Experience in plastic part design" → *Plastic part design*) and matched word by word against the resume.
  Partial credit needs at least half the key words and at least one specific word — "management" alone never counts.
  These rows show category *Other* on the review screen so the student can delete any that are not real skills.
- **Alternatives** ("SolidWorks or CATIA", "Python/R", "B.Com / M.Com", "Diploma or B.E.") are one requirement that
  either option satisfies.
- Ambiguous words are guarded: "communication systems" is not the soft skill *Communication*; "data warehousing" is not
  warehouse operations; "SWIFT" is not Swift; "shipping containers" is not Docker.
- The sample job board now has 199 postings, including 88 outside software (design, production, quality, HVAC, site,
  structural, electrical, embedded, VLSI, process, nursing, clinical research, accounts, finance, marketing, sales,
  recruiting, supply chain, procurement, teaching, hotel front office, graphic design, legal).
- Gaps with no curated resource link to a course search and ask the student to mark the action Completed when done.

## 5g. South Korean job market (v8.1)
- **72 Korea-specific sample postings, written in English** (24 roles × 3 levels: New Graduate / Experienced /
  Conversion-type Intern) in Seoul (Gangnam, Mapo, Seongdong …), Pangyo, Hwaseong, Pyeongtaek, Suwon, Cheongju, Ulsan,
  Changwon, Songdo, Busan, Daejeon, Sejong and more. Each has:
  - pay in KRW (“KRW 38–45 million / year”, “KRW 2.2 million / month” for interns, or “Per company policy”);
  - Korean employment types: permanent full-time, 1-year contract with conversion to permanent, conversion-type internship;
  - Korean working patterns: 3-shift rotation, day/night shifts, flexible or selective hours, hybrid days, 52-hour-week sites;
  - Korean working conditions: probation, military-service note for male applicants, veterans' preference;
  - typical benefits (4 major insurances, retirement pension, commuter bus, dormitory, Seollal/Chuseok bonuses) and
    hiring steps (document screening → aptitude test / coding test → interviews → offer);
  - application deadlines (D-12, Rolling, Until filled).
- Requirements mention what Korean employers ask for: Engineer Information Processing, SQLD, ADsP, General Machinery
  Engineer, Electrical Engineer licence, Quality Management Engineer, Korean nursing license, TOPIK level, OPIc, TOEIC.
  These are in RAVEN's skill list, so they are matched against the resume.
- The job board has a **Country** filter; “Working conditions”, “Benefits” and “Hiring process” sections are never
  treated as requirements.
- Postings pasted in Korean (from Saramin, Wanted, JobKorea) are also understood: 자격요건 = Required, 우대사항 = Preferred,
  particles such as “Python을” are handled, and Korean skill and certificate names are recognised.
- Optional live postings from Saramin: set `SARAMIN_ACCESS_KEY` (oapi.saramin.co.kr). Saramin returns metadata and job
  keywords, not the full text, so those postings are flagged; paste the full posting for a complete analysis.

## 6. Included modules
- `app.py`: Streamlit presentation layer and navigation
- `services.py`: ApplicationService, retrieval, AI pipeline, report service
- `repository.py`: SQLite persistence and repositories
- `extractors.py`: PDF/DOCX/TXT extraction
- `seed_data/`: sample job dataset, skill taxonomy and learning resources
- `tools/build_taxonomy.py`: source of `seed_data/skills.json` (edit, then run it)
- `tools/generate_jobs.py`: source of `seed_data/jobs.json` (fictional companies; edit roles, then run it)
- `tests/`: automated tests (`python -m pytest tests`, 31 tests, including end-to-end runs of the real app and the Korea job market)

## 7. Job sources
1. **Sample dataset (default).** `seed_data/jobs.json` — 271 postings (72 Korea-specific). All companies are fictional and every posting is
   labelled *Sample posting* in the UI. Use it for demos and testing; do not present it as real market data.
2. **Adzuna Jobs API (optional, live).** Register a free developer key at developer.adzuna.com, then:
   ```bash
   export ADZUNA_APP_ID=your_id
   export ADZUNA_APP_KEY=your_key
   export ADZUNA_COUNTRY=in        # in, gb, us, sg, au, ... (South Korea is not covered)
   streamlit run app.py
   ```
   On Windows use `set ADZUNA_APP_ID=...`. The API returns a shortened description, so those postings are flagged and the
   UI suggests pasting the full text for a complete analysis (same limitation the HLD §9 anticipates for Saramin).
3. **Saramin.** Once the team has an approved key, add a class with the same `search()` / `normalize()` shape as
   `AdzunaJobSource` and pass it as `live_source` to `JobPostingRetrievalService`.
4. **Paste a description.** Copy a posting from LinkedIn or a company site and paste it (keep the headings).

LinkedIn itself has no public job-search API and its terms prohibit scraping, so the app does not fetch from LinkedIn directly.

## 8. Troubleshooting
- If a PDF is image-only, text extraction may return little or no text; use a text-based PDF or enter profile evidence manually.
- If a DOCX file is password-protected or malformed, use manual profile entry.
- If Streamlit cannot start, confirm the virtual environment is active and dependencies installed.
- Delete `raven.db` only if you intentionally want to reset local demo data.

## 9. Visual theme (`theme.py`)
All styling lives in `theme.py`; `app.py` only calls it.
- **Landing:** an animated 3D star (hover to tilt, drag to spin), sample analyses that open full-screen, Menu and Updates
  overlays (CSS `:target`), and a *Sign in* button that jumps to the sign-in form. Only the star uses JavaScript.
- **App:** a fixed top bar (wordmark, your name, Log out), pill navigation on the left (a wrapped row on phones),
  serif page titles, KPI tiles, status chips (green matched, amber partial, red missing), toasts for confirmations and
  dashed empty-state panels that tell you what to do next. Every page starts scrolled to the top.
- Headings use Newsreader and body text Inter (both free Google Fonts). Colours are the variables at the top of `theme.py`.

## 9. Korea only, and links to original postings
- RAVEN lists South Korean postings only. Older databases are cleaned automatically on start (Indian/Singapore samples and Adzuna results are removed).
- The sample postings are fictional, so they have no original page. Their detail view shows **Saramin / JobKorea / Wanted / LinkedIn** buttons that open a
  search for the same role on each site.
- Live Saramin postings and postings you paste (with a link) show **Open original posting ↗**, which goes straight to the real page.
