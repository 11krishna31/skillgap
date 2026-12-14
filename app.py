"""RAVEN - Skill Gap Analyzer (Streamlit presentation layer).
All data access goes through ApplicationService / Repository; this file never writes SQL.
Every piece of user- or posting-supplied text that is placed inside HTML goes through esc()."""
import os, io, json, re, uuid, hashlib, html
from datetime import datetime
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from repository import Repository
from services import JobPostingRetrievalService, AIAnalysisPipeline, ReportService, ApplicationService, safe_url, posting_search_links
from extractors import extract_text, ExtractionError
import theme

BASE = os.path.dirname(os.path.abspath(__file__))
st.set_page_config(page_title="RAVEN · Skill Gap Analyzer", page_icon="🪶", layout="wide")

C = theme.STATUS
ICON = {"Matched": ":green[●]", "Partially Matched": ":orange[●]", "Missing": ":red[●]"}
CATEGORIES = ["Programming", "Data", "AI/ML", "Web", "Database", "Cloud & DevOps", "Tools", "Security", "Business",
              "Soft Skill", "Education", "Discipline", "Experience", "Technical", "Other"]
PAGES = ["Dashboard", "Quick Match", "My Profile", "Job Analysis", "Results", "Recommendations", "Progress", "Reports", "Settings"]
EMAIL_RE = re.compile(r"^[^@\s<>]+@[^@\s<>]+\.[A-Za-z]{2,}$")
DEFAULTS = {"user": None, "pending_requirements": [], "selected_job": None, "latest_analysis": None, "req_confirmed": False, "nav": "Dashboard"}
theme.apply()


@st.cache_resource
def setup():
    repo = Repository()
    with open(os.path.join(BASE, "seed_data", "skills.json"), encoding="utf-8") as f: skills = json.load(f)
    with open(os.path.join(BASE, "seed_data", "resources.json"), encoding="utf-8") as f: resources = json.load(f)
    repo.seed_catalogues(skills, resources)
    retrieval = JobPostingRetrievalService(repo, os.path.join(BASE, "seed_data", "jobs.json"))
    pipeline = AIAnalysisPipeline(repo); report = ReportService()
    return repo, retrieval, pipeline, report, ApplicationService(repo, retrieval, pipeline, report)
repo, retrieval, pipeline, report_service, app_service = setup()

for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)


# ---------- small UI helpers ----------
def esc(x): return html.escape(str(x if x is not None else ""), quote=True)
def goto(page): st.session_state.nav = page
def title(t, sub=""):
    st.markdown(f'<h1 class="rv-h1">{esc(t)}</h1>' + (f'<p class="rv-sub">{esc(sub)}</p>' if sub else ""), unsafe_allow_html=True)
def section(t, sub=""):
    st.markdown(f'<h3 class="rv-h3">{esc(t)}</h3>' + (f'<p class="rv-sub sm">{esc(sub)}</p>' if sub else ""), unsafe_allow_html=True)
def kpi(col, label, value, sub=""):
    col.markdown(f'<div class="kpi"><div class="l">{esc(label)}</div><div class="v">{esc(value)}</div><div class="s">{esc(sub)}</div></div>', unsafe_allow_html=True)
def chip(text, kind=None):
    cls = kind or {"Matched": "m", "Partially Matched": "p", "Missing": "x", "Required": "n", "Preferred": "g", "Unclear": "g",
                   "High": "x", "Medium": "p", "Low": "g", "Completed": "m", "In Progress": "p", "Planned": "g"}.get(str(text), "g")
    return f'<span class="chip {cls}">{esc(text)}</span>'
def empty(heading, body, button=None, target=None, key=None):
    st.markdown(f'<div class="rv-empty"><h4>{esc(heading)}</h4><p>{esc(body)}</p></div>', unsafe_allow_html=True)
    if button and target: st.button(button, type="primary", on_click=goto, args=(target,), key=key or f"empty_{target}_{button}")
def stepper(active):
    labels = ["Profile", "Target job", "Confirm requirements", "Analyze", "Close gaps"]
    h = "".join(f'<div class="step {"done" if i < active else "now" if i == active else ""}">{"✓" if i < active else i + 1}&nbsp; {l}</div>'
                for i, l in enumerate(labels))
    st.markdown(f'<div class="steps">{h}</div>', unsafe_allow_html=True)
def counts(results): return {s: sum(x["status"] == s for x in results) for s in C}
def lines(text): return [x.strip()[:500] for x in str(text or "").splitlines() if x.strip()][:200]
def completeness(data): return int(100 * sum(bool((data or {}).get(k)) for k in ["education", "coursework", "skills", "projects", "certifications", "experience"]) / 6)
def fmt_time(iso): return str(iso or "")[:16].replace("T", " ")
def flash(msg, icon="✅"): st.session_state.setdefault("_toasts", []).append((msg, icon))
def show_flashes():
    for msg, icon in st.session_state.pop("_toasts", []): st.toast(msg, icon=icon)

def gauge(score):
    fig = go.Figure(go.Indicator(mode="gauge+number", value=score, number={"suffix": "%", "valueformat": ".1f", "font": {"size": 42, "family": "Newsreader, serif"}},
        gauge={"axis": {"range": [0, 100], "tickcolor": theme.ASH, "tickfont": {"color": theme.ASH, "size": 10}}, "bar": {"color": theme.SHEEN, "thickness": .28},
               "bgcolor": "rgba(0,0,0,0)", "borderwidth": 0,
               "steps": [{"range": [0, 40], "color": "#2E1A19"}, {"range": [40, 70], "color": "#2B2312"}, {"range": [70, 100], "color": "#14291E"}]}))
    fig.update_layout(**theme.plot_layout(height=230, margin=dict(l=24, r=24, t=16, b=0))); return fig
def donut(cn):
    keys = [k for k in cn if cn[k]]
    fig = go.Figure(go.Pie(labels=keys, values=[cn[k] for k in keys], hole=.7, sort=False, marker=dict(colors=[C[k] for k in keys], line=dict(color=theme.BG, width=3)),
                           textinfo="value", textfont=dict(size=13), hovertemplate="%{label}: %{value}<extra></extra>"))
    fig.update_layout(**theme.plot_layout(height=230, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-.08, x=.5, xanchor="center")))
    return fig

def current_analysis(user):
    a = st.session_state.latest_analysis
    if a and a.get("user_id") == user["user_id"]: return a
    h = repo.list_analyses(user["user_id"])
    st.session_state.latest_analysis = repo.get_analysis(h[0]["analysis_id"], user["user_id"]) if h else None
    return st.session_state.latest_analysis

def stage(user):
    if not repo.get_profile(user["user_id"]): return 0
    job = st.session_state.selected_job
    if job:
        if not st.session_state.req_confirmed: return 2
        a = current_analysis(user)
        return 4 if a and a.get("job_id") == job.get("job_id") else 3
    return 4 if repo.list_analyses(user["user_id"]) else 1

def evidence_profile(user):
    """Saved profile + completed learning (what every match is computed from)."""
    prof = repo.get_profile(user["user_id"])
    return app_service.evidence_profile(user, prof["data"]) if prof else None

def reanalyze(user, reason=""):
    """New snapshot for the latest target job. Returns (old_score, new_score) or None."""
    hist = repo.list_analyses(user["user_id"])
    prof = repo.get_profile(user["user_id"])
    if not hist or not prof: return None
    old = hist[0]
    up = app_service.reanalyze_latest(user, prof)
    if not up: return None
    st.session_state.latest_analysis = up
    return old["score"], up["score"]

SAMPLE = {"education": ["B.Sc. AI and Big Data, Woosong University, 2026"],
          "coursework": ["Database Management Systems", "Statistics for Data Science", "Machine Learning"],
          "skills": ["Python", "SQL", "Excel", "Pandas", "Git"],
          "projects": ["Student dropout prediction using Python and scikit-learn", "Sales dashboard built from SQL queries"],
          "certifications": ["Google Data Analytics Certificate (in progress)"],
          "experience": ["Teaching assistant - presented weekly findings to class (communication)"]}


# ---------- sign in ----------
@st.cache_data(show_spinner=False, ttl=3600)
def landing_data():
    jobs = retrieval.search_jobs("")
    picks = [j for j in jobs if j["job_id"] in ("JOB-001", "JOB-002", "JOB-003")] or jobs[:3]
    samples = []
    for j in picks:
        res = pipeline.match_skills(SAMPLE, pipeline.extract_requirements(j["description"]))
        samples.append({"title": j["title"], "company": j.get("company", ""), "location": j.get("location", ""),
                        "score": pipeline.calculate_match_score(res), "counts": counts(res),
                        "results": [{"skill": r["skill"], "status": r["status"], "priority": r["priority"]} for r in res]})
    meta = repo.get_skill_meta()
    fields = len({m.get("category") for m in meta.values() if m.get("category")})
    stats = {"skills": len(meta), "resources": len(repo.get_resources()), "jobs": len(jobs), "fields": fields}
    return stats, samples

def login_screen():
    theme.inject_js()
    stats, samples = landing_data()
    st.html(theme.landing(stats, samples))
    st.html('<div id="signin" class="rv-anchor"></div>')
    l, r = st.columns([1, 1.05], gap="large")
    with l:
        st.markdown('<h2 class="rv-h2">Sign in to RAVEN</h2><p class="rv-sub">Your profile, analyses and learning plan are private to your account.</p>'
                    '<ul class="rv-ticks"><li>Paste any job posting and see your match in seconds</li><li>Every result shows the evidence it is based on</li>'
                    '<li>Gaps turn into concrete learning actions you can track</li></ul>', unsafe_allow_html=True)
    with r:
        t1, t2 = st.tabs(["Sign in", "Create account"])
        with t1:
            with st.form("login", border=False):
                email = st.text_input("Email", autocomplete="email"); pw = st.text_input("Password", type="password", autocomplete="current-password")
                ok = st.form_submit_button("Sign in", type="primary", width="stretch")
            if ok:
                wait = repo.login_locked_for(email)
                if wait:
                    st.error(f"Too many failed attempts. Try again in {max(1, wait // 60)} minute(s).")
                else:
                    u = repo.authenticate(email, pw)
                    if u:
                        st.session_state.user = u; st.session_state.nav = "Dashboard"; st.rerun()
                    st.error("That email and password don't match an account.")
        with t2:
            with st.form("register", border=False):
                n = st.text_input("Full name", max_chars=80, autocomplete="name"); e = st.text_input("Email address", max_chars=120, autocomplete="email")
                p1 = st.text_input("Password", type="password", help="At least 8 characters, including a letter and a number.", autocomplete="new-password")
                p2 = st.text_input("Confirm password", type="password", autocomplete="new-password")
                ok = st.form_submit_button("Create account", type="primary", width="stretch")
            if ok:
                err = None
                if len(n.strip()) < 2: err = "Enter your full name."
                elif not EMAIL_RE.match(e.strip()): err = "Enter a valid email address."
                elif len(p1) < 8 or not re.search(r"[A-Za-z]", p1) or not re.search(r"\d", p1): err = "Use at least 8 characters, including a letter and a number."
                elif p1 != p2: err = "The passwords don't match."
                elif repo.email_exists(e): err = "An account with this email already exists. Sign in instead."
                if err: st.error(err)
                else:
                    u = repo.register(n, e, p1)
                    st.session_state.user = u; st.session_state.nav = "My Profile"; flash("Welcome to RAVEN! Start by adding your profile.", "👋"); st.rerun()
    st.html(theme.landing_footer())


# ---------- dashboard ----------
def dashboard(user):
    first = esc(user["name"].split()[0]) if user["name"].strip() else "there"
    hour = datetime.now().hour
    greet = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    st.markdown(f'<h1 class="rv-h1">{greet}, {first}.</h1><p class="rv-sub">Here is where you stand and what to do next.</p>', unsafe_allow_html=True)
    s = stage(user); stepper(s)
    prof = repo.get_profile(user["user_id"]); hist = repo.list_analyses(user["user_id"])
    done = repo.completed_learning(user["user_id"])
    c = st.columns(4)
    kpi(c[0], "Profile strength", f"{completeness(prof['data']) if prof else 0}%", "6 evidence sections")
    kpi(c[1], "Latest match", f"{hist[0]['score']:.1f}%" if hist else "—", hist[0]["job"]["title"] if hist else "run your first analysis")
    kpi(c[2], "Jobs analyzed", len({h["job_id"] for h in hist}), f"{len(hist)} snapshot{'s' if len(hist) != 1 else ''} saved")
    kpi(c[3], "Learning completed", len(done), "counts as evidence")
    a, b = st.columns([1.55, 1], gap="large")
    with a:
        section("Match over time")
        if hist:
            h = list(reversed(hist[:20]))
            fig = go.Figure(go.Scatter(x=list(range(1, len(h) + 1)), y=[x["score"] for x in h], mode="lines+markers",
                            line=dict(color=theme.SHEEN, width=2.5, shape="spline"), marker=dict(size=8),
                            customdata=[[x["job"]["title"], fmt_time(x["created_at"])] for x in h],
                            hovertemplate="%{customdata[0]}<br>%{customdata[1]}<br><b>%{y:.1f}%</b><extra></extra>"))
            fig.update_layout(**theme.plot_layout(height=270, yaxis=dict(range=[0, 105], title="Match %", gridcolor=theme.LINE, zeroline=False),
                                                  xaxis=dict(title="Snapshot", dtick=1, gridcolor=theme.LINE, zeroline=False)))
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        else:
            empty("No analyses yet", "Add your profile, choose a target job and run your first analysis — or try Quick Match with your resume.")
    with b:
        section("Next step")
        nxt = [("Build your profile", "Add your education, skills, projects and experience — or import them from your resume.", "My Profile"),
               ("Choose a target job", "Browse postings ranked by your match, or paste one from any site.", "Job Analysis"),
               ("Confirm the requirements", "Check the skills RAVEN extracted from the posting before analyzing.", "Job Analysis"),
               ("Run the analysis", "Compare your evidence with the confirmed requirements.", "Results"),
               ("Close your gaps", "Work through the learning actions linked to each gap.", "Recommendations")][s]
        st.markdown(f'<div class="card"><h4>{esc(nxt[0])}</h4><span class="muted">{esc(nxt[1])}</span></div>', unsafe_allow_html=True)
        st.button(f"Open {nxt[2]} →", type="primary", on_click=goto, args=(nxt[2],), width="stretch", key="dash_next")
        st.button("Quick Match — any job + your resume", on_click=goto, args=("Quick Match",), width="stretch", key="dash_qm")
        a_ = current_analysis(user)
        if a_:
            top = [x for x in a_["results"] if x["status"] != "Matched"]
            top.sort(key=lambda x: ({"Required": 0, "Unclear": 1, "Preferred": 2}.get(x["priority"], 1), x["status"] != "Missing"))
            if top:
                st.markdown('<p class="muted" style="margin:.9rem 0 .35rem">Open gaps for your latest target</p>'
                            + "".join(chip(x["skill"], "x" if x["status"] == "Missing" else "p") for x in top[:6]), unsafe_allow_html=True)
    if hist:
        section("Recent analyses")
        st.dataframe(pd.DataFrame([{"Date": fmt_time(x["created_at"]), "Role": x["job"]["title"], "Company": x["job"].get("company") or "—",
                                    "Match %": round(x["score"], 1)} for x in hist[:8]]), hide_index=True, width="stretch",
                     column_config={"Match %": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f%%")})


# ---------- profile ----------
PROFILE_SECTIONS = [("education", "Education", "B.Tech in Mechanical Engineering, COEP, 2024"), ("coursework", "Coursework", "One course per line"),
                    ("skills", "Skills", "One skill or skill group per line, e.g.\nPython, SQL\nAutoCAD, SolidWorks"),
                    ("projects", "Projects", "What you built and which tools you used, one per line"),
                    ("certifications", "Certifications", "One per line. Add “(in progress)” if not finished."),
                    ("experience", "Experience", "Internships, jobs, TA roles, clinical postings, site work — one per line")]

def profile_page(user):
    title("My Profile", "Evidence you can back up. RAVEN matches jobs against what is written here.")
    saved = repo.get_profile(user["user_id"]); d = saved["data"] if saved else {}
    pct = completeness(d)
    is_empty = not any(d.get(k) for k, _, _ in PROFILE_SECTIONS)
    top = st.columns([3, 1], vertical_alignment="bottom") if is_empty else [st.container()]
    top[0].progress(pct / 100, text=f"Profile strength: {pct}%" + ("" if pct == 100 else " — fill every section for the most accurate matches"))
    if is_empty:
        if top[1].button("Try a sample profile", width="stretch", help="Fills the form with an example student's profile"):
            repo.save_profile(user["user_id"], {"name": user["name"], **SAMPLE}); flash("Sample profile loaded. Replace it with your own details any time."); st.rerun()
    with st.expander("Import from your resume", expanded=(not saved) or st.session_state.get("prof_resume") is not None, icon="📄"):
        st.caption("Upload a resume and RAVEN sorts its lines into the sections below. Review them, then add them to your profile.")
        up = st.file_uploader("Resume (PDF, DOCX or TXT, up to 10 MB)", type=["pdf", "docx", "txt"], key="prof_resume")
        if up is not None:
            fid = hashlib.md5(up.getvalue()).hexdigest()
            if st.session_state.get("prof_resume_id") != fid:
                try:
                    txt = extract_text(up.name, up.getvalue())
                    st.session_state.prof_resume_data = {"id": fid, "name": up.name, "text": txt, "parsed": pipeline.parse_resume(txt)}
                except ExtractionError as e:
                    st.session_state.prof_resume_data = None; st.error(str(e))
                st.session_state.prof_resume_id = fid
            pr = st.session_state.get("prof_resume_data")
            if pr:
                parsed = pr["parsed"]; labels = {k: lab for k, lab, _ in PROFILE_SECTIONS}; back = {lab: k for k, lab in labels.items()}
                rows = []
                for k in labels:
                    for v in parsed.get(k, []):
                        if k == "skills":   # one row per skill, without group labels like "Languages & Databases:"
                            rows += [{"Add": True, "Section": labels[k], "Line": x} for x in pipeline.split_skill_line(v)]
                        else:
                            rows.append({"Add": True, "Section": labels[k], "Line": v})
                seen_rows = set(); rows = [r for r in rows if not ((r["Section"], r["Line"].lower()) in seen_rows or seen_rows.add((r["Section"], r["Line"].lower())))]
                if not rows: st.warning("No sections were recognised. Check that the resume has headings such as Skills, Projects, Experience and Education.")
                else:
                    st.caption(f"{len(rows)} items found — skills are listed one per row. Untick anything you don't want, edit a row, or move it to another section.")
                    ed = st.data_editor(pd.DataFrame(rows), hide_index=True, width="stretch", key=f"imp_{pr['id'][:8]}", height=min(420, 38 + 35 * len(rows)),
                                        column_config={"Add": st.column_config.CheckboxColumn(width="small"),
                                                       "Section": st.column_config.SelectboxColumn(options=list(labels.values()), width="medium", required=True),
                                                       "Line": st.column_config.TextColumn(width="large")})
                if rows and st.button("Add ticked lines to my profile", type="primary"):
                    merged = {"name": user["name"], **{k: list(d.get(k, [])) for k, _, _ in PROFILE_SECTIONS}}
                    added = 0
                    for _, r in ed.iterrows():
                        k = back.get(r["Section"]); v = str(r["Line"] or "").strip()[:500]
                        if r["Add"] and k and v and v.lower() not in {x.lower() for x in merged[k]}: merged[k].append(v); added += 1
                    repo.save_profile(user["user_id"], merged)
                    p = repo.get_profile(user["user_id"]); repo.save_resume(p["profile_id"], pr["name"], pr["text"])
                    st.session_state.prof_resume_data = None
                    ch = reanalyze(user)
                    flash(f"Added {added} line{'s' if added != 1 else ''} from your resume." + (f" Latest match: {ch[0]:.1f}% → {ch[1]:.1f}%." if ch else ""))
                    st.rerun()
    with st.form("profile"):
        tabs = st.tabs([s[1] + (f" · {len(d.get(s[0], []))}" if d.get(s[0]) else "") for s in PROFILE_SECTIONS]); vals = {}
        for t, (k, lab, ph) in zip(tabs, PROFILE_SECTIONS):
            vals[k] = t.text_area(lab, "\n".join(d.get(k, [])), height=200, placeholder=ph, label_visibility="collapsed")
        st.caption("One item per line. Write what you did and the tools you used — “Built a sales dashboard in Power BI” is stronger evidence than “Power BI”.")
        if st.form_submit_button("Save profile", type="primary"):
            new = {"name": user["name"], **{k: lines(v) for k, v in vals.items()}}
            if saved and all(new.get(k, []) == d.get(k, []) for k, _, _ in PROFILE_SECTIONS):
                flash("No changes to save.", "ℹ️")
            else:
                repo.save_profile(user["user_id"], new)
                try:
                    ch = reanalyze(user)
                    flash("Profile saved." + (f" Your latest target was re-analyzed: {ch[0]:.1f}% → {ch[1]:.1f}%." if ch else ""))
                except Exception as e:
                    flash(f"Profile saved, but re-analysis failed: {e}", "⚠️")
            st.rerun()


# ---------- job board ----------
JOBS_PER_PAGE = 8
SOURCE_LABEL = {"sample_dataset": "Sample posting", "prepared_dataset": "Prepared dataset", "manual": "Added by you", "adzuna_api": "Adzuna (live)",
                "saramin_api": "Saramin (live)"}
POSTED = {"Any time": None, "Past 24 hours": 1, "Past week": 7, "Past month": 30}

def _ago(job):
    try:
        days = (pd.Timestamp.now(tz="UTC").date() - pd.Timestamp(str(job.get("posted_at") or "")[:10]).date()).days
    except Exception:
        return ""
    if days <= 0: return "Today"
    if days == 1: return "1 day ago"
    if days < 7: return f"{days} days ago"
    if days < 30: return f"{days // 7} week{'s' if days >= 14 else ''} ago"
    return f"{days // 30} month{'s' if days >= 60 else ''} ago"

@st.cache_data(show_spinner=False, max_entries=64, ttl=900)
def _match_all(profile_json, job_sig, user_id):
    """Score every listed posting against the profile (cached per profile + job list)."""
    idx = pipeline.build_profile_index(json.loads(profile_json))
    out = {}
    for jid in job_sig.split("|"):
        job = retrieval.retrieve_posting(jid, user_id)
        if job: out[jid] = pipeline.quick_match(idx, job)
    return out

def _badge(m):
    if not m: return chip("Add a profile to see your match")
    cls = "m" if m["score"] >= 70 else "p" if m["score"] >= 40 else "x"
    req = f'{m["required_matched"]}/{m["required_total"]} required skills' if m["required_total"] else f'{m["matched"]}/{m["total"]} skills'
    return chip(f'{m["score"]:.0f}% match', cls) + chip(req)

def _posting_html(job):
    out, in_list = [], False
    for raw in (job.get("description") or "").split("\n"):
        line = raw.strip()
        if not line:
            if in_list: out.append("</ul>"); in_list = False
            continue
        bullet = re.match(r"^[-*•·▪]\s*(.+)$", line)
        if bullet:
            if not in_list: out.append('<ul class="rv-ul">'); in_list = True
            out.append(f"<li>{esc(bullet.group(1))}</li>"); continue
        if in_list: out.append("</ul>"); in_list = False
        is_head = len(line) <= 45 and not line.endswith(".") and len(line.split()) <= 6
        out.append(f'<p class="rv-ph">{esc(line)}</p>' if is_head else f'<p class="rv-pp">{esc(line)}</p>')
    if in_list: out.append("</ul>")
    return "".join(out)

def _select_for_analysis(job):
    st.session_state.selected_job = job
    st.session_state.pending_requirements = pipeline.extract_requirements(job.get("description", ""))
    for r in st.session_state.pending_requirements: r["confirmed"] = True
    st.session_state.req_confirmed = False

def _job_board(user, jobs, key, profile):
    if not jobs:
        empty("No postings match", "Clear a filter, try a different keyword, or paste a job description in the third tab."); return
    matches = _match_all(json.dumps(profile, sort_keys=True), "|".join(j["job_id"] for j in jobs), user["user_id"]) if profile else {}
    sort = st.session_state.get(f"{key}_sort", "Best match")
    if sort == "Best match" and matches:
        jobs = sorted(jobs, key=lambda j: -(matches.get(j["job_id"], {}).get("score", 0)))
    elif sort == "Most recent":
        jobs = sorted(jobs, key=lambda j: j.get("posted_at") or "", reverse=True)
    pages = max(1, -(-len(jobs) // JOBS_PER_PAGE))
    page = max(1, min(st.session_state.get(f"{key}_page", 1), pages))
    shown = jobs[(page - 1) * JOBS_PER_PAGE: page * JOBS_PER_PAGE]
    pv_key = f"{key}_preview"
    if st.session_state.get(pv_key) not in [j["job_id"] for j in shown]:
        st.session_state[pv_key] = shown[0]["job_id"]
    left, right = st.columns([1, 1.45], gap="large")
    with left:
        st.caption(f"{len(jobs)} result{'s' if len(jobs) != 1 else ''} · page {page} of {pages}")
        for j in shown:
            m = matches.get(j["job_id"]); sel = st.session_state[pv_key] == j["job_id"]
            with st.container(border=True, key=f"{key}_card_{j['job_id']}"):
                wp = f" ({esc(j['workplace_type'])})" if j.get("workplace_type") and j["workplace_type"].lower() not in (j.get("location") or "").lower() else ""
                dl = f' · <span class="rv-dl">{esc(j["deadline"])}</span>' if j.get("deadline") else ""
                st.markdown(f'<div class="rv-jt">{esc(j["title"])}</div><div class="muted">{esc(j.get("company") or "—")} · {esc(j.get("location") or "—")}{wp}</div>'
                            f'<div class="muted rv-meta">{esc(_ago(j))}{(" · " + esc(j["applicants"]) + " applicants") if j.get("applicants") else ""}{dl}</div>{_badge(m)}',
                            unsafe_allow_html=True)
                if st.button("Viewing" if sel else "View details", key=f"{key}_v_{j['job_id']}", width="stretch", disabled=sel):
                    st.session_state[pv_key] = j["job_id"]; st.rerun()
        if pages > 1:
            a, b, c = st.columns([1, 1.2, 1], vertical_alignment="center")
            if a.button("← Previous", key=f"{key}_prev", disabled=page <= 1, width="stretch"):
                st.session_state[f"{key}_page"] = page - 1; st.rerun()
            b.markdown(f'<div style="text-align:center" class="muted">{page} / {pages}</div>', unsafe_allow_html=True)
            if c.button("Next →", key=f"{key}_next", disabled=page >= pages, width="stretch"):
                st.session_state[f"{key}_page"] = page + 1; st.rerun()
    with right:
        job = next((j for j in shown if j["job_id"] == st.session_state[pv_key]), shown[0])
        m = matches.get(job["job_id"])
        with st.container(border=True):
            meta = list(dict.fromkeys(job.get(k) for k in ("seniority", "employment_type", "workplace_type", "experience", "salary") if job.get(k)))
            if job.get("work_schedule"): meta.append(job["work_schedule"])
            if job.get("deadline"): meta.append("Deadline: " + job["deadline"])
            st.markdown(f'<h2 class="rv-h2" style="margin:.2rem 0 .3rem">{esc(job["title"])}</h2>'
                        f'<div class="muted">{esc(job.get("company") or "—")} · {esc(job.get("location") or "—")} · {esc(_ago(job))}</div>'
                        f'<div style="margin:.7rem 0 .2rem">{"".join(chip(x) for x in meta)}{chip(SOURCE_LABEL.get(job.get("source_type"), job.get("source_type") or "Dataset"), "n")}</div>',
                        unsafe_allow_html=True)
            is_sel = (st.session_state.selected_job or {}).get("job_id") == job["job_id"]
            b1, b2 = st.columns([1, 1])
            if b1.button("Selected ✓ — review below" if is_sel else "Analyze this job →", key=f"{key}_go_{job['job_id']}",
                         type="secondary" if is_sel else "primary", width="stretch", disabled=is_sel):
                _select_for_analysis(job); st.rerun()
            url = safe_url(job.get("source_url"))
            if url: b2.link_button("Open original posting ↗", url, width="stretch")
            else:
                st.caption("Sample posting — it has no page of its own. See real openings for this role:")
                for col, (name, link) in zip(st.columns(4), posting_search_links(job)):
                    col.link_button(name + " ↗", link, width="stretch")
            if m:
                res = m["results"]
                st.markdown('<p class="rv-label">How your profile matches</p>' + _badge(m) + '<div style="margin-top:.45rem">'
                            + "".join(chip("✓ " + x["skill"], "m") for x in res if x["status"] == "Matched")
                            + "".join(chip("~ " + x["skill"], "p") for x in res if x["status"] == "Partially Matched")
                            + "".join(chip("✕ " + x["skill"] + (" · required" if x["priority"] == "Required" else ""), "x") for x in res if x["status"] == "Missing")
                            + "</div>", unsafe_allow_html=True)
            if job.get("description_complete") is False:
                st.info("This source returns a shortened description. For a complete analysis, open the original posting and paste the full text in the *Paste a job description* tab.")
            st.markdown(f'<div class="rv-post">{_posting_html(job)}</div>', unsafe_allow_html=True)

def job_page(user):
    title("Job Analysis", "Find a target role, then confirm the requirements RAVEN extracted from it")
    stepper(stage(user))
    profile = evidence_profile(user)
    t1, t2, t3 = st.tabs(["Browse jobs", "Live search", "Paste a job description"])
    with t1:
        opts = retrieval.filter_options()
        a, c, d = st.columns([2, 1.3, 1])
        q = a.text_input("Search", placeholder="Title, skill or company — e.g. data analyst, AutoCAD, nurse", key="jb_q", max_chars=80)
        ctry = ["South Korea"]
        loc = c.text_input("City / area", placeholder="Seoul, Pangyo, Busan, Daejeon …", key="jb_loc", max_chars=60)
        d.selectbox("Sort by", ["Best match", "Most recent"], key="jb_sort")
        f1, f2, f3, f4 = st.columns(4)
        lev = f1.multiselect("Experience level", opts["seniority"], key="jb_lev", placeholder="Any")
        wp = f2.multiselect("On-site / remote", opts["workplace_type"], key="jb_wp", placeholder="Any")
        et = f3.multiselect("Job type", opts["employment_type"], key="jb_et", placeholder="Any")
        posted = f4.selectbox("Date posted", list(POSTED), key="jb_posted")
        sig = (q, tuple(ctry), loc, tuple(lev), tuple(wp), tuple(et), posted, st.session_state.get("jb_sort"))
        if st.session_state.get("jb_sig") != sig: st.session_state.jb_sig = sig; st.session_state.jb_page = 1
        jobs = retrieval.search_jobs(q, {"country": ctry, "location": loc, "seniority": lev, "workplace_type": wp, "employment_type": et,
                                         "posted_within_days": POSTED[posted]}, user_id=user["user_id"])
        if not profile: st.info("Save your profile to see a match score on every posting.")
        _job_board(user, jobs, "jb", profile)
    with t2:
        sources = retrieval.live_sources()
        if not sources:
            st.markdown('<div class="card"><h4>Live job search is not switched on</h4><span class="muted">'
                        'RAVEN can pull current Korean postings, each with a link to its original page, from the official Saramin API. '
                        'An administrator sets the key and restarts the app:<br>'
                        '• <b>Saramin</b> (South Korea): <code>SARAMIN_ACCESS_KEY</code> — apply at oapi.saramin.co.kr<br>'
                        'Until then, copy any posting from Saramin, Wanted, JobKorea or LinkedIn and paste it in the next tab.</span></div>', unsafe_allow_html=True)
        else:
            with st.form("live"):
                a, b, c = st.columns([2, 1, 1]); lq = a.text_input("Keywords", placeholder="data analyst, mechanical design, python …", max_chars=80)
                ll = b.text_input("Location", placeholder="Seoul, Gyeonggi …", max_chars=60)
                src_name = c.selectbox("Source", [x.name for x in sources])
                go_ = st.form_submit_button("Search live postings", type="primary")
            if go_:
                if not lq.strip(): st.error("Enter at least one keyword.")
                else:
                    try:
                        with st.spinner("Contacting the job source…"):
                            src = next(x for x in sources if x.name == src_name)
                            st.session_state.live_ids = [j["job_id"] for j in retrieval.live_search(lq, ll, source=src)]
                    except Exception as e:
                        st.error(str(e))
            ids = st.session_state.get("live_ids") or []
            if ids:
                _job_board(user, [j for j in (retrieval.retrieve_posting(i, user["user_id"]) for i in ids) if j], "lv", profile)
    with t3:
        st.caption("The posting is saved privately to your account. Keep its headings (Requirements, Preferred, …) — they decide which skills are required.")
        with st.form("manual"):
            a, b, c = st.columns(3); ti = a.text_input("Job title *", max_chars=150); co = b.text_input("Company", max_chars=120); lo = c.text_input("Location", max_chars=120)
            src = st.text_input("Link to the original posting (optional)", max_chars=500)
            desc = st.text_area("Full job description *", height=240, max_chars=retrieval.MAX_DESCRIPTION)
            if st.form_submit_button("Save and extract requirements", type="primary"):
                if not ti.strip() or not desc.strip(): st.error("A job title and the description are required.")
                elif src.strip() and not safe_url(src): st.error("The link must start with http:// or https://")
                else:
                    j = retrieval.add_manual_posting(ti, co, lo, desc, source_url=src, owner_user_id=user["user_id"])
                    _select_for_analysis(j); flash("Posting saved. Review the extracted requirements below."); st.rerun()
    _requirement_review(user)

def _requirement_review(user):
    job = st.session_state.selected_job
    if not job: return
    st.divider()
    section(f"Review requirements — {job['title']}" + (f" · {job.get('company')}" if job.get("company") else ""),
            "Untick or delete rows that are not real requirements, add any that are missing, and set the priority. "
            "Required counts 3×, Unclear 2×, Preferred 1× in the score. Rows in category “Other” were found outside RAVEN's skill list — check them.")
    reqs = st.session_state.pending_requirements
    df = pd.DataFrame([{"Include": r.get("confirmed", True), "Requirement": r["name"], "Category": r.get("category") or "Other", "Priority": r["priority"],
                        "Confidence": round(float(r.get("confidence", 1)), 2), "Evidence": r.get("evidence", "")} for r in reqs],
                      columns=["Include", "Requirement", "Category", "Priority", "Confidence", "Evidence"])
    cats = sorted({m.get("category") for m in repo.get_skill_meta().values() if m.get("category")} | set(CATEGORIES))
    ed = st.data_editor(df, num_rows="dynamic", width="stretch", hide_index=True, key=f"req_ed_{job['job_id']}", column_config={
        "Include": st.column_config.CheckboxColumn(width="small", default=True),
        "Requirement": st.column_config.TextColumn(required=True, max_chars=80),
        "Priority": st.column_config.SelectboxColumn(options=["Required", "Preferred", "Unclear"], default="Required", required=True),
        "Category": st.column_config.SelectboxColumn(options=cats, default="Other"),
        "Confidence": st.column_config.NumberColumn(min_value=0.0, max_value=1.0, format="%.2f", disabled=True),
        "Evidence": st.column_config.TextColumn(width="large", disabled=True)})
    a, b = st.columns([1, 3], vertical_alignment="center")
    if a.button("Confirm requirements", type="primary", width="stretch"):
        new, seen = [], set()
        for _, r in ed.iterrows():
            name = str(r["Requirement"]).strip() if pd.notna(r["Requirement"]) else ""
            if not name or name.lower() in seen: continue
            seen.add(name.lower())
            new.append({"requirement_id": str(uuid.uuid4()), "name": name[:80], "category": r["Category"] if pd.notna(r["Category"]) else "Other",
                        "priority": r["Priority"] if pd.notna(r["Priority"]) else "Unclear",
                        "confidence": float(r["Confidence"]) if pd.notna(r["Confidence"]) else 1.0,
                        "evidence": str(r["Evidence"]) if pd.notna(r["Evidence"]) and str(r["Evidence"]).strip() else "Added by student",
                        "confirmed": bool(r["Include"]) if pd.notna(r["Include"]) else True})
        if not any(x["confirmed"] for x in new): st.error("Keep at least one requirement ticked.")
        else:
            st.session_state.pending_requirements = new; st.session_state.req_confirmed = True
            flash(f"{sum(x['confirmed'] for x in new)} requirements confirmed."); st.rerun()
    if st.session_state.req_confirmed:
        b.button("Run analysis →", type="primary", on_click=goto, args=("Results",))


# ---------- Quick Match ----------
def _guess_job_meta(text):
    rows = [r.strip() for r in str(text or "").splitlines() if r.strip()][:8]
    title_, company, loc = "", "", ""
    for r in rows:
        if not title_ and len(r) <= 80 and not re.search(r"about the job|apply|save|·|\|", r, re.I):
            title_ = r; continue
        if title_ and ("·" in r or "|" in r):
            parts = [p.strip() for p in re.split(r"[·|]", r) if p.strip()]
            company = parts[0] if parts else ""
            loc = parts[1] if len(parts) > 1 and not re.search(r"ago|applicant|clicked", parts[1], re.I) else ""
            break
    return title_[:150], company[:120], loc[:120]

def _fit_class(fit): return {"Strong fit": "m", "Good fit": "m", "Partial fit": "p"}.get(fit, "x")

def quick_match_page(user):
    title("Quick Match", "Paste a job posting from any site, add your resume, and see how well you match")
    prof = repo.get_profile(user["user_id"])
    saved_resume = repo.get_latest_resume(prof["profile_id"]) if prof else None
    left, right = st.columns(2, gap="large")
    with left:
        with st.container(border=True):
            section("1 · Job posting")
            how = st.radio("Job source", ["Paste text", "Upload file", "From job board"], horizontal=True, label_visibility="collapsed", key="qm_src")
            job_text, job_meta = "", ("", "", "")
            if how == "Paste text":
                job_text = st.text_area("Job posting", height=250, key="qm_job_text", label_visibility="collapsed", max_chars=retrieval.MAX_DESCRIPTION,
                                        placeholder="Copy the whole posting from LinkedIn, Saramin, Wanted, JobKorea or a careers page and paste it here.\n\n"
                                                    "Keep the headings (Requirements, Preferred, …) — they decide which skills are required.")
                job_meta = _guess_job_meta(job_text)
            elif how == "Upload file":
                jf = st.file_uploader("Job description (PDF, DOCX or TXT)", type=["pdf", "docx", "txt"], key="qm_job_file")
                if jf:
                    try: job_text = extract_text(jf.name, jf.getvalue()); job_meta = _guess_job_meta(job_text)
                    except ExtractionError as e: st.error(str(e))
            else:
                jobs = retrieval.search_jobs("", user_id=user["user_id"])
                pick = st.selectbox("Posting", jobs, format_func=lambda j: f"{j['title']} — {j.get('company') or '—'} ({j.get('location') or '—'})", key="qm_pick")
                if pick: job_text, job_meta = pick["description"], (pick["title"], pick.get("company", ""), pick.get("location", ""))
            if job_text.strip():
                c1, c2 = st.columns(2); jk = hashlib.md5(job_text.encode()).hexdigest()[:10]
                st.session_state.qm_title = c1.text_input("Job title", value=job_meta[0], key=f"qm_t_{jk}", max_chars=150)
                st.session_state.qm_company = c2.text_input("Company", value=job_meta[1], key=f"qm_c_{jk}", max_chars=120)
                st.session_state.qm_loc = job_meta[2]
    with right:
        with st.container(border=True):
            section("2 · Your resume")
            opts = ["Upload a resume"] + (["Use my saved resume"] if saved_resume else [])
            rsrc = st.radio("Resume source", opts, horizontal=True, label_visibility="collapsed", key="qm_rsrc")
            resume_text, resume_name = "", ""
            if rsrc == "Upload a resume":
                rf = st.file_uploader("Resume (PDF, DOCX or TXT, up to 10 MB)", type=["pdf", "docx", "txt"], key="qm_resume")
                if rf:
                    try: resume_text, resume_name = extract_text(rf.name, rf.getvalue()), rf.name
                    except ExtractionError as e: st.error(str(e))
            else:
                resume_text, resume_name = saved_resume.get("extracted_text") or "", saved_resume["file_name"]
                st.markdown(f'<p class="muted">Using <b>{esc(resume_name)}</b>, saved {esc(saved_resume["uploaded_at"][:10])}.</p>', unsafe_allow_html=True)
            use_profile = st.checkbox("Also count the evidence in my RAVEN profile", value=False, disabled=not prof, key="qm_useprof",
                                      help="Adds your saved profile's skills, projects and experience to the resume.")
            if resume_text:
                with st.expander("Text read from your resume"):
                    st.text(resume_text[:4000] + ("…" if len(resume_text) > 4000 else ""))
    ready = bool(job_text.strip() and resume_text.strip())
    go_ = st.button("Match my resume →", type="primary", disabled=not ready)
    if not ready: st.caption("Add a job posting and a resume to enable matching.")
    if go_:
        st.session_state.qm_inputs = {"job_text": job_text, "resume_text": resume_text, "resume_name": resume_name, "resume_src": rsrc,
                                      "use_profile": use_profile, "job_title": (st.session_state.get("qm_title") or "Job posting").strip(),
                                      "company": (st.session_state.get("qm_company") or "").strip(), "location": st.session_state.get("qm_loc", "")}
        st.session_state.qm_save = True
    inp = st.session_state.get("qm_inputs")
    if not inp: return
    _quick_match_result(user, prof, inp)

def _quick_match_result(user, prof, inp):
    st.divider()
    extra = dict(prof["data"]) if (inp["use_profile"] and prof) else {}
    count_done = st.session_state.get("qm_count_done", True)
    if count_done: extra["completed"] = app_service.evidence_profile(user, {})["completed"]
    with st.spinner("Matching…"):
        m = pipeline.match_resume_to_job(inp["resume_text"], inp["job_text"], extra)
    job_key = hashlib.md5(inp["job_text"].strip().encode()).hexdigest()
    history = repo.list_quick_matches(user["user_id"], job_key)
    if st.session_state.pop("qm_save", False) and m["total"]:
        repo.save_quick_match(user["user_id"], job_key, inp["job_title"], inp["company"], m["score"], m["matched"], m["total"])
    h1, h2, h3 = st.columns([3, 1.2, 1], vertical_alignment="center")
    h1.markdown(f'<h2 class="rv-h2">{esc(inp["job_title"])}' + (f' <span class="muted" style="font-size:1rem">· {esc(inp["company"])}</span>' if inp.get("company") else "") + "</h2>",
                unsafe_allow_html=True)
    h2.toggle("Count completed learning", value=True, key="qm_count_done", help="Learning you marked Completed in RAVEN counts as evidence.")
    if h3.button("↻ Re-check", width="stretch", help="Recalculate with your latest completed learning and save it to this job's history"):
        st.session_state.qm_save = True; st.rerun()
    if not m["total"]:
        empty("No skills found in this posting", "Paste the full description, including its Requirements section, and match again."); return
    prev = next((h for h in history if abs(h["score"] - m["score"]) > 0.01), None) if history else None
    if prev:
        d = m["score"] - prev["score"]
        msg = f"Your match for this job changed from **{prev['score']:.1f}%** ({prev['created_at'][:10]}) to **{m['score']:.1f}%** ({d:+.1f} pts)."
        if d >= 0: st.success(msg, icon="📈")
        else: st.warning(msg, icon="📉")
    g, k = st.columns([1, 1.6])
    with g:
        st.plotly_chart(gauge(m["score"]), width="stretch", key="qm_gauge", config={"displayModeBar": False})
        st.markdown(f'<div style="text-align:center;margin-top:-.5rem">{chip(m["fit"], _fit_class(m["fit"]))}</div>', unsafe_allow_html=True)
    with k:
        r1 = st.columns(2); r2 = st.columns(2)
        kpi(r1[0], "Overall match", f"{m['score']:.1f}%", "weighted by Required / Preferred")
        kpi(r1[1], "Skills matched", f"{m['matched']} / {m['total']}", f"+ {m['partially_matched']} partial · {m['missing']} missing")
        kpi(r2[0], "Skill match %", f"{m['skill_match_pct']:.0f}%", "skills fully matched ÷ skills asked")
        kpi(r2[1], "Required skills met", f"{m['required_matched']} / {m['required_total']}" if m["required_total"] else "—",
            "the ones that matter most" if m["required_total"] else "posting marks none as required")
    if m.get("years_required"):
        st.info(f"The posting asks for about **{m['years_required']}+ years** of experience. RAVEN does not score experience length — check this yourself.", icon="ℹ️")
    res = m["results"]
    cols = st.columns(3)
    order = {"Required": 0, "Unclear": 1, "Preferred": 2}
    for col, (status, head, cls) in zip(cols, [("Matched", "✓ You have", "m"), ("Partially Matched", "~ Partly there", "p"), ("Missing", "✕ Missing", "x")]):
        rows = sorted([x for x in res if x["status"] == status], key=lambda x: order.get(x["priority"], 1))
        with col.container(border=True):
            st.markdown(f'<p class="rv-label">{head} ({len(rows)})</p>', unsafe_allow_html=True)
            if not rows: st.caption("None")
            for i, x in enumerate(rows):
                note = (("From completed learning · " if x.get("evidence_section") == "completed" else "") + (x["student_evidence"] or "")) if status == "Matched" \
                    else x["reason"] if status == "Partially Matched" else ""
                st.markdown(f'{chip(x["skill"], cls)}<span class="muted" style="font-size:.78rem">{esc(x["priority"])}</span>'
                            + (f'<div class="muted rv-note">{esc(note[:140])}</div>' if note else ""), unsafe_allow_html=True)
                if status != "Matched" and st.button("Mark as completed", key=f"qm_done_{status}_{i}_{hashlib.md5(x['skill'].encode()).hexdigest()[:8]}", type="tertiary",
                                                     help="Only once you can show evidence: a finished course, certificate, project or task."):
                    repo.save_progress(user["user_id"], f"Learned {x['skill']}", x["skill"], "Completed", "Logged from Quick Match.")
                    st.session_state.qm_save = True; flash(f"“{x['skill']}” marked as completed. Add it to your resume too."); st.rerun()
    recs = pipeline.generate_recommendations(res)[:5]
    if recs:
        section("What to work on first")
        for i, r in enumerate(recs):
            a_, b_ = st.columns([5, 1], vertical_alignment="center")
            url = safe_url(r.get("url"))
            a_.markdown(f'{chip(r["priority"])} <b>{esc(r["title"])}</b> <span class="muted">— {esc(", ".join(r["skills"]))}</span>'
                        + (f' · <a href="{esc(url)}" target="_blank" rel="noopener noreferrer">open ↗</a>' if url else ""), unsafe_allow_html=True)
            if b_.button("Done ✓", key=f"qm_rec_{i}", width="stretch", help="Mark this action completed; its skills count from now on"):
                repo.save_progress(user["user_id"], r["title"], ", ".join(r["skills"]), "Completed", "Logged from Quick Match.")
                st.session_state.qm_save = True; flash("Action marked as completed."); st.rerun()
    if len(history) > 1:
        with st.expander(f"Match history for this job ({len(history)} checks)"):
            st.dataframe(pd.DataFrame([{"Checked": fmt_time(h["created_at"]), "Match %": round(h["score"], 1),
                                        "Skills matched": f"{h['matched']}/{h['total']}"} for h in history]), hide_index=True, width="stretch")
    with st.expander("How these numbers are calculated"):
        st.markdown(
            "- **Overall match** = Σ(weight × credit) ÷ Σ(weight) × 100. Weight: Required 3, Unclear 2, Preferred 1. Credit: Matched 1, Partially Matched 0.5, Missing 0.\n"
            "- **Skill match %** = skills fully matched ÷ all skills the posting asks for (every skill counts the same).\n"
            "- **Fit level**: Strong ≥ 75% with (almost) all required skills met · Good ≥ 60% · Partial ≥ 40% · Low below that.\n"
            "- Alternatives such as *SolidWorks or CATIA* are one requirement — either one is enough.\n"
            "- Skills outside RAVEN's list (any field) are still extracted from the Requirements section and matched word by word.\n"
            "- This measures how much of the posting your resume *shows evidence for*. It is **not** a probability of being hired.")
    st.caption("Marked something by mistake? Remove it under *Completed learning* on the Progress page. Add new skills to your resume too — employers only see the resume.")
    a, b, c = st.columns(3)
    if a.button("Save job & open full analysis", width="stretch"):
        try:
            j = retrieval.add_manual_posting(inp["job_title"], inp.get("company", ""), inp.get("location", ""), inp["job_text"], owner_user_id=user["user_id"])
            _select_for_analysis(j); st.session_state.nav = "Job Analysis"; st.rerun()
        except ValueError as e: st.error(str(e))
    if inp.get("resume_src") == "Upload a resume" and prof and b.button("Save this resume to my profile", width="stretch"):
        repo.save_resume(prof["profile_id"], inp["resume_name"] or "resume.txt", inp["resume_text"]); flash("Resume saved to your profile.")
    df = pd.DataFrame([{"Skill": x["skill"], "Priority": x["priority"], "Status": x["status"], "Resume evidence": x["student_evidence"],
                        "Reason": x["reason"], "Job evidence": x["job_evidence"]} for x in res])
    c.download_button("Download CSV", df.to_csv(index=False).encode("utf-8"), file_name="RAVEN_quick_match.csv", mime="text/csv", width="stretch")


# ---------- results ----------
def results_page(user):
    title("Results", "Every status is backed by the evidence it was based on")
    prof = repo.get_profile(user["user_id"]); job = st.session_state.selected_job
    if job and st.session_state.req_confirmed:
        stepper(stage(user))
        n_conf = len([r for r in st.session_state.pending_requirements if r.get("confirmed")])
        with st.container(border=True):
            a, b = st.columns([3, 1], vertical_alignment="center")
            a.markdown(f'<p class="rv-label">Ready to analyze</p><b>{esc(job["title"])}</b>' + (f' · {esc(job.get("company"))}' if job.get("company") else "")
                       + f'<div class="muted">{n_conf} confirmed requirement{"s" if n_conf != 1 else ""}</div>', unsafe_allow_html=True)
            if b.button("Run analysis", type="primary", width="stretch", disabled=not prof):
                try:
                    with st.spinner("Comparing your evidence with the requirements…"):
                        st.session_state.latest_analysis = app_service.run_analysis(user, prof, job, st.session_state.pending_requirements)
                    st.session_state.selected_job = None; st.session_state.req_confirmed = False
                    flash("Analysis saved as a new snapshot."); st.rerun()
                except Exception as e: st.error(str(e))
        if not prof: st.warning("Save your profile first.")
    hist = repo.list_analyses(user["user_id"])
    if not hist:
        if not prof: empty("Start with your profile", "Add your education, skills and experience so there is evidence to match.", "Open My Profile", "My Profile")
        else: empty("No results yet", "Choose a target job and confirm its requirements, then run the analysis here.", "Open Job Analysis", "Job Analysis")
        return
    a = current_analysis(user)
    if len(hist) > 1:
        labels = {h["analysis_id"]: f"#{len(hist) - i} · {fmt_time(h['created_at'])} · {h['job']['title']} · {h['score']:.1f}%" for i, h in enumerate(hist)}
        ids = list(labels)
        pick = st.selectbox("Snapshot", ids, index=ids.index(a["analysis_id"]) if a and a["analysis_id"] in ids else 0, format_func=labels.get)
        if not a or pick != a["analysis_id"]:
            st.session_state.latest_analysis = a = repo.get_analysis(pick, user["user_id"])
    j = a["job"]
    st.markdown(f'<h2 class="rv-h2">{esc(j["title"])}' + (f' <span class="muted" style="font-size:1rem">· {esc(j.get("company"))}</span>' if j.get("company") else "")
                + f'</h2><p class="muted">Snapshot from {esc(fmt_time(a["created_at"]))} · {len(a["results"])} requirements</p>', unsafe_allow_html=True)
    cn = counts(a["results"]); g1, g2, g3 = st.columns([1.1, 1, 1.25], gap="medium")
    g1.plotly_chart(gauge(a["score"]), width="stretch", config={"displayModeBar": False})
    g2.plotly_chart(donut(cn), width="stretch", config={"displayModeBar": False})
    with g3:
        pr = ["Required", "Unclear", "Preferred"]
        fig = go.Figure([go.Bar(name=s, y=pr, x=[sum(x["priority"] == p and x["status"] == s for x in a["results"]) for p in pr], orientation="h",
                                marker_color=C[s], hovertemplate=f"{s}: %{{x}}<extra></extra>") for s in C])
        fig.update_layout(**theme.plot_layout(barmode="stack", height=230, margin=dict(l=0, r=0, t=26, b=0), showlegend=False,
                                              title=dict(text="By priority", font=dict(size=13, color=theme.ASH), x=0),
                                              xaxis=dict(dtick=1, gridcolor=theme.LINE), yaxis=dict(autorange="reversed")))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    bd = pipeline.score_breakdown(a["results"]); k = st.columns(3)
    for col, p in zip(k, ["Required", "Unclear", "Preferred"]):
        x = bd[p]; kpi(col, f"{p} · weight {x['weight']}×", f"{x['matched']}/{x['total']}" if x["total"] else "—",
                       f"{x['partial']} partial · {x['missing']} missing" if x["total"] else "none in this posting")
    st.caption("Score = Σ(weight × credit) ÷ Σ(weight) × 100 · weight Required 3, Unclear 2, Preferred 1 · credit Matched 1, Partial 0.5, Missing 0. "
               "A decision-support metric, not a hiring probability. *Missing* means no evidence was found in your profile.")
    f = st.pills("Show", list(C), selection_mode="multi", default=list(C), key="res_filter")
    for x in sorted(a["results"], key=lambda x: (list(C).index(x["status"]) * -1, {"Required": 0, "Unclear": 1, "Preferred": 2}.get(x["priority"], 1))):
        if x["status"] not in (f or []): continue
        with st.expander(f"{ICON[x['status']]}  {x['skill']}  ·  {x['status']}  ·  {x['priority']}"):
            c1, c2 = st.columns(2)
            c1.markdown(f'<p class="rv-label">From the job posting</p><div class="ev">{esc(x.get("job_evidence") or "—")}</div>', unsafe_allow_html=True)
            src = {"completed": "completed learning"}.get(x.get("evidence_section"), x.get("evidence_section") or "")
            c2.markdown(f'<p class="rv-label">From your profile{(" · " + esc(src)) if src else ""}</p><div class="ev">{esc(x.get("student_evidence") or "No supporting evidence found")}</div>',
                        unsafe_allow_html=True)
            st.caption(x["reason"])
    st.button("View recommendations →", type="primary", on_click=goto, args=("Recommendations",))


# ---------- recommendations ----------
def recs_page(user):
    title("Recommendations", "Learning actions linked to your gaps. Completing one counts as evidence and re-analyzes automatically.")
    a = current_analysis(user)
    if not a: empty("No recommendations yet", "Run an analysis first — every gap it finds becomes an action here.", "Open Job Analysis", "Job Analysis"); return
    st.markdown(f'<p class="muted">For <b>{esc(a["job"]["title"])}</b> · snapshot {esc(fmt_time(a["created_at"]))} · match {a["score"]:.1f}%</p>', unsafe_allow_html=True)
    recs = repo.list_recommendations(a["analysis_id"], user["user_id"])
    if not recs: empty("No open gaps", "Every confirmed requirement is matched for this target. Try another job or Quick Match."); return
    order = {"High": 0, "Medium": 1, "Low": 2}; recs.sort(key=lambda r: order.get(r["priority"], 1))
    done = sum(r.get("progress_status") == "Completed" for r in recs)
    st.progress(done / len(recs), text=f"{done} of {len(recs)} actions completed")
    cols = st.columns(3, gap="medium"); statuses = ["Planned", "In Progress", "Completed"]
    for col, status in zip(cols, statuses):
        items = [x for x in recs if x.get("progress_status", "Planned") == status]
        col.markdown(f'<p class="rv-label">{status} · {len(items)}</p>', unsafe_allow_html=True)
        if not items: col.caption("Nothing here yet.")
        for r in items:
            with col.container(border=True):
                url = safe_url(r.get("url"))
                st.markdown(f'{chip(r["priority"])}{chip(r["action_type"])}<p class="rv-ct">{esc(r["title"])}</p><p class="muted">{esc(r["rationale"])}</p>'
                            + "".join(chip(s, "n") for s in r["skills"])
                            + (f'<p style="margin:.5rem 0 0"><a href="{esc(url)}" target="_blank" rel="noopener noreferrer">Open resource ↗</a></p>' if url else ""),
                            unsafe_allow_html=True)
                new = st.segmented_control("Status", statuses, default=status, key="s" + r["recommendation_id"], label_visibility="collapsed")
                if new and new != status:
                    repo.update_recommendation_status(r["recommendation_id"], a["analysis_id"], user["user_id"], new)
                    repo.save_progress(user["user_id"], r["title"], ", ".join(r["skills"]), new, "Recommendation status changed.", previous=a["analysis_id"])
                    if "Completed" in (new, status):
                        try:
                            ch = reanalyze(user)
                            if ch: flash(f"Re-analyzed: {ch[0]:.1f}% → {ch[1]:.1f}%. A new snapshot was saved.", "📈" if ch[1] >= ch[0] else "📉")
                        except Exception as e: flash(f"Status saved, but re-analysis failed: {e}", "⚠️")
                    else: flash(f"Moved to {new}.")
                    st.rerun()
    st.divider()
    if st.button("Re-analyze with my latest profile", help="Creates a new snapshot; earlier ones are kept"):
        ch = reanalyze(user)
        flash(f"New snapshot saved: {ch[0]:.1f}% → {ch[1]:.1f}%." if ch else "Nothing to re-analyze yet.", "📈"); st.rerun()


# ---------- progress ----------
def progress_page(user):
    title("Progress", "How your match has changed, and the learning that counts as evidence")
    hist = repo.list_analyses(user["user_id"])
    if hist:
        first = hist[0]; same = [h for h in hist if h["job_id"] == first["job_id"]]
        section(f"Latest target · {first['job']['title']}")
        if len(same) >= 2:
            cur, prev = repo.get_analysis(same[0]["analysis_id"], user["user_id"]), repo.get_analysis(same[1]["analysis_id"], user["user_id"])
            c = st.columns(3)
            kpi(c[0], "Current", f"{cur['score']:.1f}%", fmt_time(cur["created_at"])); kpi(c[1], "Previous", f"{prev['score']:.1f}%", fmt_time(prev["created_at"]))
            kpi(c[2], "Change", f"{cur['score'] - prev['score']:+.1f} pts", f"{len(same)} snapshots of this job")
            if cur["job"].get("description") != prev["job"].get("description"): st.warning("The job description changed between these snapshots, so they may not be directly comparable.")
            pm = {x["skill"]: x["status"] for x in prev["results"]}; rank = {s: i for i, s in enumerate(C)}
            rows = [{"Skill": x["skill"], "Previous": pm.get(x["skill"], "—"), "Current": x["status"],
                     "Change": ("▲ improved" if rank[x["status"]] < rank[pm[x["skill"]]] else "▼ declined" if rank[x["status"]] > rank[pm[x["skill"]]] else "—")
                     if x["skill"] in pm else "new"} for x in cur["results"]]
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        else:
            st.caption("Complete a learning action or update your profile — the next snapshot will be compared with this one here.")
    done = repo.completed_learning(user["user_id"])
    section("Completed learning", "Counts as evidence in every analysis and Quick Match. Remove anything marked by mistake.")
    if not done: st.caption("Nothing completed yet. Mark recommendations as Completed, or log an activity below.")
    for i, d in enumerate(done):
        a_, b_ = st.columns([6, 1], vertical_alignment="center")
        a_.markdown(f'<span class="chip m">✓</span><b>{esc(d["activity"])}</b>' + (f' <span class="muted">— {esc(", ".join(d["skills"]))}</span>' if d["skills"] else "")
                    + f' <span class="muted">· {esc(d["completed_at"][:10])}</span>', unsafe_allow_html=True)
        if b_.button("Remove", key=f"undo_{i}", width="stretch"):
            repo.save_progress(user["user_id"], d["activity"], ", ".join(d["skills"]), "Planned", "Completion removed by student.")
            ch = reanalyze(user); flash("Removed." + (f" Re-analyzed: {ch[0]:.1f}% → {ch[1]:.1f}%." if ch else "")); st.rerun()
    section("Log an activity", "A course, certificate, project or task you did outside RAVEN.")
    with st.form("prog", clear_on_submit=True):
        a, b, c = st.columns([2, 1.3, 1]); act = a.text_input("Activity", placeholder="Completed NPTEL course on Finite Element Analysis", max_chars=150)
        sk = b.text_input("Skill(s) it shows", placeholder="FEA, ANSYS", max_chars=120); stt = c.selectbox("Status", ["Completed", "In Progress", "Planned"])
        notes = st.text_input("Notes (optional)", max_chars=300)
        if st.form_submit_button("Record", type="primary"):
            if not act.strip(): st.error("Describe the activity.")
            else:
                repo.save_progress(user["user_id"], act.strip(), sk.strip(), stt, notes.strip())
                ch = reanalyze(user) if stt == "Completed" else None
                flash("Recorded." + (f" Re-analyzed: {ch[0]:.1f}% → {ch[1]:.1f}%." if ch else "")); st.rerun()
    rows = repo.list_progress(user["user_id"])
    if rows:
        with st.expander(f"Activity history ({len(rows)})"):
            st.dataframe(pd.DataFrame([{"When": fmt_time(r["created_at"]), "Activity": r["activity"], "Skill": r["skill"], "Status": r["status"], "Notes": r["notes"]}
                                       for r in rows]), hide_index=True, width="stretch")


# ---------- reports ----------
def reports_page(user):
    title("Reports", "Download any saved snapshot as a PDF or CSV")
    hist = repo.list_analyses(user["user_id"])
    if not hist: empty("No saved analyses yet", "Run an analysis and it will be available here to download.", "Open Job Analysis", "Job Analysis"); return
    labels = {h["analysis_id"]: f"#{len(hist) - i} · {h['job']['title']} · {fmt_time(h['created_at'])} · {h['score']:.1f}%" for i, h in enumerate(hist)}
    aid = st.selectbox("Snapshot", list(labels), format_func=labels.get)
    a = repo.get_analysis(aid, user["user_id"]); a["recommendations"] = repo.list_recommendations(aid, user["user_id"])
    cn = counts(a["results"]); c = st.columns(4)
    kpi(c[0], "Match", f"{a['score']:.1f}%"); [kpi(c[i + 1], s, cn[s]) for i, s in enumerate(C)]
    st.dataframe(pd.DataFrame([{"Requirement": x["skill"], "Priority": x["priority"], "Status": x["status"], "Your evidence": x.get("student_evidence") or "—",
                                "Why": x["reason"]} for x in a["results"]]), hide_index=True, width="stretch")
    buf = io.BytesIO()
    try: report_service.export_pdf(a, buf); pdf = buf.getvalue()
    except Exception as e: pdf = None; st.error(f"The PDF could not be generated: {e}")
    slug = re.sub(r"[^A-Za-z0-9]+", "_", a["job"]["title"]).strip("_")[:40] or "report"
    d1, d2 = st.columns(2)
    if pdf: d1.download_button("Download PDF report", pdf, f"RAVEN_{slug}.pdf", "application/pdf", type="primary", width="stretch")
    d2.download_button("Download CSV", pd.DataFrame(a["results"]).to_csv(index=False).encode(), f"RAVEN_{slug}.csv", "text/csv", width="stretch")


# ---------- admin ----------
def admin_page(user):
    if user["role"] != "Administrator": st.error("Administrator access required."); return
    title("Administration", "Maintain the skill list and the learning-resource catalogue")
    if repo.uses_default_admin_password():
        st.error("An administrator account still uses the default password from older versions. Change it in Settings now.", icon="🔒")
    t1, t2 = st.tabs(["Skill list", "Learning resources"])
    with t1:
        tax = repo.get_taxonomy(); meta = repo.get_skill_meta()
        st.caption(f"{len(tax)} skills. Aliases are matched case-insensitively; prefix an alias with cs: to match it case-sensitively (e.g. cs:React).")
        with st.form("tax", clear_on_submit=True):
            a, b = st.columns(2); s = a.text_input("Skill", max_chars=80); y = b.text_input("Aliases (comma-separated)", max_chars=600)
            if st.form_submit_button("Add / update", type="primary"):
                if s.strip(): repo.save_taxonomy_item(s.strip(), [x.strip() for x in y.split(",") if x.strip()]); flash(f"Saved “{s.strip()}”."); st.rerun()
                else: st.error("Enter a skill name.")
        qf = st.text_input("Filter", placeholder="Search skills or aliases", key="tax_q")
        rows = [{"Skill": k, "Category": (meta.get(k) or {}).get("category", ""), "Aliases": ", ".join(v)} for k, v in tax.items()
                if not qf or qf.lower() in (k + " " + " ".join(v)).lower()]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", height=380)
        d = st.selectbox("Remove a skill", [""] + list(tax), key="tax_del")
        if d and st.button(f"Delete “{d}”", type="secondary"): repo.delete_taxonomy_item(d); flash(f"Deleted “{d}”."); st.rerun()
    with t2:
        res = repo.get_resources()
        with st.form("res", clear_on_submit=True):
            a, b = st.columns(2); ti = a.text_input("Title", max_chars=150); ty = b.selectbox("Type", ["Course", "Certification", "Project", "Practice", "Documentation"])
            u = st.text_input("URL (https://…)", max_chars=500); rs = st.text_input("Related skills (comma-separated)", max_chars=300); nt = st.text_input("Availability note", max_chars=200)
            if st.form_submit_button("Add resource", type="primary"):
                if not ti.strip(): st.error("Enter a title.")
                elif u.strip() and not safe_url(u): st.error("The URL must start with http:// or https://")
                else:
                    repo.save_resource({"resource_id": "CUSTOM-" + uuid.uuid4().hex[:8], "title": ti.strip(), "type": ty, "url": safe_url(u),
                                        "related_skills": [x.strip() for x in rs.split(",") if x.strip()], "availability_note": nt.strip()})
                    flash("Resource added."); st.rerun()
        st.dataframe(pd.DataFrame([{"ID": r["resource_id"], "Title": r["title"], "Type": r.get("type"), "Skills": ", ".join(r.get("related_skills", [])), "URL": r.get("url")}
                                   for r in res]), hide_index=True, width="stretch", height=380)
        d = st.selectbox("Remove a resource", [""] + [r["resource_id"] for r in res], format_func=lambda i: next((f"{r['resource_id']} · {r['title']}" for r in res if r["resource_id"] == i), i), key="res_del")
        if d and st.button("Delete resource", type="secondary"): repo.delete_resource(d); flash("Resource deleted."); st.rerun()


# ---------- settings ----------
def settings_page(user):
    title("Settings", f"Signed in as {user['email']}")
    a, b = st.columns(2, gap="large")
    with a:
        section("Account")
        with st.form("acct"):
            n = st.text_input("Full name", value=user["name"], max_chars=80)
            if st.form_submit_button("Save name", type="primary"):
                if len(n.strip()) < 2: st.error("Enter your full name.")
                else:
                    repo.update_name(user["user_id"], n); st.session_state.user = repo.get_user(user["user_id"]); flash("Name updated."); st.rerun()
        section("Password")
        with st.form("pw", clear_on_submit=True):
            o = st.text_input("Current password", type="password", autocomplete="current-password")
            n1 = st.text_input("New password", type="password", help="At least 8 characters, including a letter and a number.", autocomplete="new-password")
            c = st.text_input("Confirm new password", type="password", autocomplete="new-password")
            if st.form_submit_button("Change password", type="primary"):
                if not repo.authenticate(user["email"], o): st.error("Your current password is incorrect.")
                elif len(n1) < 8 or not re.search(r"[A-Za-z]", n1) or not re.search(r"\d", n1): st.error("Use at least 8 characters, including a letter and a number.")
                elif n1 != c: st.error("The new passwords don't match.")
                else: repo.change_password(user["user_id"], n1); flash("Password changed.")
    with b:
        section("Your data")
        st.caption("Download everything RAVEN stores about you: profile, resumes, analyses, recommendations, progress and Quick Match history.")
        st.download_button("Download my data (JSON)", json.dumps(repo.export_user_data(user["user_id"]), indent=1, default=str).encode("utf-8"),
                           "RAVEN_my_data.json", "application/json", width="stretch")
        if user["role"] != "Administrator":
            section("Delete account")
            st.caption("Permanently deletes your account and all of your data. This cannot be undone.")
            with st.container(key="danger"), st.form("del"):
                conf = st.text_input("Type DELETE to confirm", max_chars=10); pw = st.text_input("Password", type="password")
                if st.form_submit_button("Delete my account permanently"):
                    if conf != "DELETE": st.error("Type DELETE in capitals to confirm.")
                    elif not repo.authenticate(user["email"], pw): st.error("Your password is incorrect.")
                    else:
                        repo.delete_user(user["user_id"]); st.session_state.clear(); st.rerun()


# ---------- shell ----------
show_flashes()
if not st.session_state.user:
    login_screen(); st.stop()
user = repo.get_user(st.session_state.user["user_id"])
if not user or not user.get("active"):
    st.session_state.clear(); st.rerun()
st.session_state.user = user
pages = PAGES + (["Admin"] if user["role"] == "Administrator" else [])
if st.session_state.nav not in pages: st.session_state.nav = "Dashboard"
if st.session_state.get("_shown_nav") != st.session_state.nav:
    st.session_state._shown_nav = st.session_state.nav; theme.scroll_top()
st.markdown(theme.APP_CSS, unsafe_allow_html=True)
with st.container(key="topbar"):
    tl, tr = st.columns([1, 1], vertical_alignment="center")
    tl.markdown('<div class="mt-logo">RAVEN <span class="rv-tag">Skill Gap Analyzer</span></div>', unsafe_allow_html=True)
    _n, _o = tr.columns([3, 1], vertical_alignment="center")
    initials = "".join(w[0] for w in user["name"].split()[:2]).upper() or "?"
    _n.markdown(f'<div class="rv-user"><span class="rv-av">{esc(initials)}</span><span>{esc(user["name"])}</span>'
                + (' <span class="chip n">Admin</span>' if user["role"] == "Administrator" else "") + '</div>', unsafe_allow_html=True)
    if _o.button("Log out", width="stretch"):
        st.session_state.clear(); st.rerun()
with st.container(key="sidenav"):
    for _p in pages:
        st.button(_p, key="nav_" + _p, type="primary" if st.session_state.nav == _p else "secondary", on_click=goto, args=(_p,), width="content")
{"Dashboard": dashboard, "My Profile": profile_page, "Job Analysis": job_page, "Results": results_page, "Recommendations": recs_page,
 "Progress": progress_page, "Reports": reports_page, "Settings": settings_page, "Admin": admin_page, "Quick Match": quick_match_page}[st.session_state.nav](user)
