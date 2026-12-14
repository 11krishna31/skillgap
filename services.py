"""Application and domain services for the RAVEN Skill Gap Analyzer."""
import json, re, uuid, os, hashlib
import urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta

# ---------------------------------------------------------------------------
# Scoring constants (documented in README section "How the score is calculated")
# ---------------------------------------------------------------------------
PRIORITY_WEIGHT = {"Required": 3, "Unclear": 2, "Preferred": 1}
STATUS_CREDIT = {"Matched": 1.0, "Partially Matched": 0.5, "Missing": 0.0}


def safe_url(url):
    """Only http(s) links are kept; anything else (javascript:, data:, file:) becomes empty."""
    u = str(url or "").strip()
    return u if re.match(r"^https?://[^\s<>\"']+$", u, re.I) else ""


def posting_search_links(job):
    """Search links on the main Korean job sites for a role. Sample postings are not real listings, so they have
    no page of their own; these links open the live listings for the same role instead."""
    kw = urllib.parse.quote(re.sub(r"\s+", " ", str(job.get("title") or "")).strip())
    return [("Saramin", f"https://www.saramin.co.kr/zf_user/search?searchword={kw}"),
            ("JobKorea", f"https://www.jobkorea.co.kr/Search/?stext={kw}"),
            ("Wanted", f"https://www.wanted.co.kr/search?query={kw}&tab=position"),
            ("LinkedIn", f"https://www.linkedin.com/jobs/search/?keywords={kw}&location=South%20Korea")] if kw else []


class RetrievalError(Exception):
    """User-safe message for a job source that could not be reached."""


class AdzunaJobSource:
    name = "Adzuna"
    """Optional live job source (official Adzuna Jobs API, free developer key).
    Enabled only when ADZUNA_APP_ID and ADZUNA_APP_KEY are set. The API returns a
    shortened description, so postings are flagged description_complete=False."""
    BASE = "https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"

    def __init__(self, app_id=None, app_key=None, country=None):
        self.app_id = app_id or os.environ.get("ADZUNA_APP_ID", "")
        self.app_key = app_key or os.environ.get("ADZUNA_APP_KEY", "")
        self.country = (country or os.environ.get("ADZUNA_COUNTRY", "in")).lower()

    @property
    def enabled(self):
        return bool(self.app_id and self.app_key)

    def search(self, query, location="", page=1, per_page=20):
        if not self.enabled:
            raise RetrievalError("Live search is not configured. Set ADZUNA_APP_ID and ADZUNA_APP_KEY.")
        params = {"app_id": self.app_id, "app_key": self.app_key, "results_per_page": per_page,
                  "what": query or "", "content-type": "application/json"}
        if location: params["where"] = location
        url = self.BASE.format(country=self.country, page=page) + "?" + urllib.parse.urlencode(params)
        try:
            with urllib.request.urlopen(url, timeout=12) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:  # timeouts, HTTP 401/429, no network
            raise RetrievalError(f"Live job search is unavailable right now ({exc.__class__.__name__}). "
                                 "The prepared dataset is still available.") from exc
        return [self.normalize(r) for r in payload.get("results", [])]

    def normalize(self, r):
        created = (r.get("created") or "")[:10]
        contract = {"full_time": "Full-time", "part_time": "Part-time"}.get(r.get("contract_time") or "", "")
        salary = ""
        if r.get("salary_min"):
            salary = f"{int(r['salary_min']):,}" + (f" – {int(r['salary_max']):,}" if r.get("salary_max") else "")
        return {"job_id": f"ADZ-{r.get('id')}", "title": r.get("title", "").strip(),
                "company": (r.get("company") or {}).get("display_name", ""),
                "location": (r.get("location") or {}).get("display_name", ""),
                "description": re.sub(r"<[^>]+>", " ", r.get("description", "")).strip(),
                "source_url": r.get("redirect_url", ""), "source_type": "adzuna_api",
                "employment_type": contract, "posted_at": created, "salary": salary,
                "industry": (r.get("category") or {}).get("label", ""),
                "experience": "", "education": "", "description_complete": False}


class SaraminJobSource:
    """Optional live source for Korean postings: the official Saramin Open API (https://oapi.saramin.co.kr).
    Enabled only when SARAMIN_ACCESS_KEY is set. Saramin returns posting metadata (title, company, location,
    experience, education, salary, job keywords) but not the full description, so a short description is built
    from the job keywords and the posting is flagged description_complete=False (HLD section 9)."""
    URL = "https://oapi.saramin.co.kr/job-search"
    name = "Saramin"

    def __init__(self, access_key=None):
        self.key = access_key or os.environ.get("SARAMIN_ACCESS_KEY", "")

    @property
    def enabled(self):
        return bool(self.key)

    def search(self, query, location="", page=1, per_page=30):
        if not self.enabled:
            raise RetrievalError("Saramin search is not configured. Set SARAMIN_ACCESS_KEY.")
        params = {"access-key": self.key, "keywords": query or "", "count": per_page, "start": max(0, page - 1), "sort": "pd",
                  "fields": "posting-date,expiration-date,keyword-code,count"}
        url = self.URL + "?" + urllib.parse.urlencode(params)
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            raise RetrievalError(f"Saramin is unavailable right now ({exc.__class__.__name__}). The sample job board still works.") from exc
        if isinstance(payload, dict) and payload.get("code") and payload.get("message"):
            raise RetrievalError(f"Saramin returned an error: {payload.get('message')}")
        jobs = ((payload or {}).get("jobs") or {}).get("job") or []
        out = [self.normalize(j) for j in jobs]
        if location: out = [j for j in out if location.lower() in (j.get("location") or "").lower()]
        return out

    @staticmethod
    def _name(d, *path):
        for p in path:
            d = (d or {}).get(p) if isinstance(d, dict) else None
        return (d or {}).get("name", "") if isinstance(d, dict) else (d or "")

    def normalize(self, j):
        pos = j.get("position") or {}
        title = re.sub(r"<[^>]+>", "", pos.get("title", "")).strip()
        keywords = [k.strip() for k in re.split(r"[,·]", (pos.get("job-code") or {}).get("name", "") + "," + (j.get("keyword") or "")) if k.strip()]
        keywords = list(dict.fromkeys(keywords))
        exp = self._name(pos, "experience-level"); edu = self._name(pos, "required-education-level")
        desc = ["[자격요건]"] + [f"• {k}" for k in keywords] + ([f"• {exp}"] if exp else []) + ([f"• {edu}"] if edu else [])
        ts = j.get("posting-timestamp") or j.get("opening-timestamp")
        posted = datetime.fromtimestamp(int(ts), timezone.utc).date().isoformat() if str(ts or "").isdigit() else ""
        exp_ts = j.get("expiration-timestamp")
        deadline = ""
        if str(exp_ts or "").isdigit():
            days = (datetime.fromtimestamp(int(exp_ts), timezone.utc).date() - datetime.now(timezone.utc).date()).days
            deadline = f"D-{days}" if days >= 0 else "Closed"
        return {"job_id": f"SRM-{j.get('id')}", "title": title, "company": self._name(j.get("company"), "detail"),
                "location": re.sub(r"&gt;", ">", self._name(pos, "location")).replace(",", ", "), "country": "South Korea",
                "description": "\n".join(desc), "source_url": safe_url(j.get("url")), "source_type": "saramin_api",
                "employment_type": self._name(pos, "job-type"), "seniority": exp, "experience": exp, "education": edu,
                "salary": self._name(j, "salary"), "industry": self._name(pos, "industry"), "posted_at": posted, "deadline": deadline,
                "applicants": j.get("apply-cnt"), "language": "ko", "description_complete": False}


class JobPostingRetrievalService:
    def __init__(self, repository, seed_jobs_path, live_source=None):
        self.repo = repository
        with open(seed_jobs_path, encoding="utf-8") as f:
            self.seed_jobs = [j for j in json.load(f) if j.get("country", "South Korea") == "South Korea"]   # Korea only
        today = datetime.now(timezone.utc).date()
        for job in self.seed_jobs:
            job.setdefault("source_type", "prepared_dataset")
            if "posted_days_ago" in job and not job.get("posted_at"):
                # Sample postings keep a relative age so the "Date posted" filter stays meaningful.
                job["posted_at"] = (today - timedelta(days=int(job["posted_days_ago"]))).isoformat()
            if "example.com" in (job.get("source_url") or ""): job["source_url"] = ""
            self.repo.save_job(job)
        # Databases created by earlier versions still hold Indian/Singapore samples and Adzuna results: remove them.
        self.repo.purge_public_jobs_except({j["job_id"] for j in self.seed_jobs})
        self.live = live_source   # optional extra source; Saramin is the default live source
        self.saramin = SaraminJobSource()

    def live_sources(self):
        """Configured live sources, Korean first."""
        return [s for s in (self.saramin, self.live) if s is not None and s.enabled]

    def search_jobs(self, query="", filters=None, user_id=None):
        jobs = self.repo.list_jobs(query, user_id=user_id)
        f = filters or {}
        def keep(j):
            if f.get("location") and f["location"].lower() not in (j.get("location") or "").lower(): return False
            if f.get("country") and (j.get("country") or "Other") not in f["country"]: return False
            for key in ("workplace_type", "seniority", "employment_type", "source_type"):
                if f.get(key) and j.get(key) not in f[key]: return False
            if f.get("posted_within_days"):
                try:
                    days = (datetime.now(timezone.utc).date() - datetime.fromisoformat(j.get("posted_at", "")[:10]).date()).days
                    if days > f["posted_within_days"]: return False
                except ValueError:
                    return False
            return True
        return [j for j in jobs if keep(j)]

    def filter_options(self):
        jobs = self.repo.list_jobs("")   # public postings only
        opt = lambda k: sorted({j.get(k) for j in jobs if j.get(k)})
        return {"country": opt("country"), "workplace_type": opt("workplace_type"), "seniority": opt("seniority"),
                "employment_type": opt("employment_type"), "source_type": opt("source_type")}

    def live_search(self, query, location="", source=None):
        src = source or next(iter(self.live_sources()), None)
        if src is None: raise RetrievalError("Live search is not configured. Set SARAMIN_ACCESS_KEY.")
        jobs = [j for j in src.search(query, location) if (j.get("country") or "South Korea") == "South Korea"]
        for j in jobs: self.repo.save_job(j)
        return jobs

    def retrieve_posting(self, job_id, user_id=None):
        return self.repo.get_job(job_id, user_id=user_id)

    MAX_DESCRIPTION = 60_000

    def add_manual_posting(self, title, company, location, description, experience="", education="", source_url="", owner_user_id=None):
        """A posting the student pasted. It is private to that student (owner_user_id)."""
        title = re.sub(r"\s+", " ", str(title or "")).strip()[:150] or "Job posting"
        description = str(description or "").strip()[:self.MAX_DESCRIPTION]
        if not description: raise ValueError("The job description is empty.")
        job = {"job_id": "MAN-" + uuid.uuid4().hex[:10].upper(), "title": title, "company": str(company or "").strip()[:120],
               "location": str(location or "").strip()[:120], "description": description, "experience": experience,
               "education": education, "source_url": safe_url(source_url), "source_type": "manual",
               "posted_at": datetime.now(timezone.utc).date().isoformat(), "owner_user_id": owner_user_id}
        self.repo.save_job(job)
        return job


# ---------------------------------------------------------------------------
# Requirement extraction: section- and cue-aware, so "Nice to have" skills are not
# reported as Required and "About us" text does not create requirements.
# ---------------------------------------------------------------------------
_APOS = r"(?:'|’)?"
_HEAD_PREF = (r"preferred(?: qualifications| skills| experience)?|nice[ -]to[ -]haves?|good[ -]to[ -]haves?|bonus(?: points)?|"
              r"pluses|plus|desired(?: skills| qualifications)?|desirable|extra credit|ideally|it" + _APOS + r"s a plus|"
              r"preferred requirements|additional qualifications")
_HEAD_REQ = (r"requirements?|job requirements|qualifications?|basic qualifications|minimum qualifications|required(?: skills| qualifications| experience)?|"
             r"must[ -]haves?|what you" + _APOS + r"ll need|what you need|what you" + _APOS + r"ll bring|what you bring|"
             r"what we" + _APOS + r"re looking for|what we are looking for|who you are|you have|skills (?:and|&) experience|key skills|"
             r"technical skills|skills|eligibility(?: criteria)?|who you" + _APOS + r"ll be")
_HEAD_NEUTRAL = (r"responsibilities|key responsibilities|duties|what you" + _APOS + r"ll do|what you will do|the role|about the role|"
                 r"role overview|your role|day[ -]to[ -]day|in this role|job description|overview|your impact|what you" + _APOS + r"ll work on")
_HEAD_SKIP = (r"about us|about the company|about [\w .&-]{2,40}|who we are|benefits|perks(?: and benefits| & benefits)?|what we offer|"
              r"compensation|salary|equal opportunity(?: employer)?|how to apply|working conditions|work conditions|employment conditions|additional information|other conditions|hiring process|recruitment process|why join us|our culture|our values|life at [\w .&-]+")
# Korean postings (Saramin / Wanted / JobKorea style): 자격요건, 우대사항, 주요업무, 혜택 및 복지 ...
_HEAD_PREF += (r"|우대\s?사항|우대\s?조건|우대\s?요건|우대\s?역량|우대\s?자격|이런\s?분이면\s?더\s?좋아요|이런\s?경험이\s?있으면\s?좋아요|"
               r"있으면\s?좋은\s?(?:경험|역량|점)|플러스\s?요인|가산점")
_HEAD_REQ += (r"|자격\s?요건|지원\s?자격|자격\s?조건|필수\s?(?:요건|사항|역량|자격|조건)|요구\s?(?:사항|역량)|필요\s?(?:역량|기술|경험)|"
              r"이런\s?분을\s?찾아요|이런\s?분과\s?함께하고\s?싶어요|지원\s?요건|모집\s?요강|기술\s?스택|사용\s?기술")
_HEAD_NEUTRAL += (r"|주요\s?업무|담당\s?업무|업무\s?내용|직무\s?(?:내용|소개|설명)|모집\s?부문|하시게\s?될\s?업무|합류하면\s?함께\s?할\s?업무(?:에요|예요)?|"
                  r"이런\s?일을\s?해요|포지션\s?소개|채용\s?포지션")
_HEAD_SKIP += (r"|회사\s?소개|기업\s?소개|팀\s?소개|혜택\s?및\s?복지|복리\s?후생|복지(?:\s?제도)?|채용\s?절차|전형\s?절차|근무\s?조건|근무\s?환경|근무지|"
               r"근무\s?형태|기타\s?사항|접수\s?방법|접수\s?기간|제출\s?서류|유의\s?사항|참고\s?사항|급여(?:\s?조건)?|연봉|마감일")
_HEAD_ORDER = [("Preferred", _HEAD_PREF), ("Required", _HEAD_REQ), ("Unclear", _HEAD_NEUTRAL), ("Skip", _HEAD_SKIP)]
# Korean cue words (no \b: Hangul words carry particles, e.g. 우대합니다, 필수입니다)
_CUE_PREF_KO = re.compile(r"우대|선호|있으면\s?좋|가산점|플러스|환영")
_CUE_REQ_KO = re.compile(r"필수|반드시|\d+\s*년\s*이상|이상의?\s*경력|능숙|숙련|보유자|가능하신\s?분|필요합니다")
_CUE_NEG_KO = re.compile(r"무관|필수\s?아님|필수는\s?아니")

_CUE_NEG = re.compile(r"\b(?:not required|not mandatory|not essential|optional)\b")
_CUE_PREF = re.compile(r"\b(?:preferred|preferably|nice[ -]to[ -]have|good[ -]to[ -]have|a plus|is a bonus|bonus|desirable|ideally|"
                       r"advantageous|an advantage|helpful|would be great|beneficial)\b")
_CUE_REQ = re.compile(r"\b(?:required|requires?|must|mandatory|essential|need to have|you have|proficien(?:cy|t) (?:in|with)|"
                      r"strong (?:knowledge|experience|skills?|understanding|proficiency)|solid (?:knowledge|experience|understanding)|"
                      r"hands-on experience|minimum of|at least|\d+\s*\+?\s*years?)\b")
_BULLET = re.compile(r"^\s*(?:[-*•·▪◦‣–—ㆍ・○●■□▶▷◆◇※✔✓]|\d+[.)]|#+)\s*")
_CLAUSE_SPLIT = re.compile(r";|,\s*(?:and|but|while|whereas)\s+|\s+but\s+|\s+while\s+|\s+(?:하며|이며|하고),?\s+")
_WEAK = re.compile(r"\b(?:in progress|in-progress|ongoing|currently (?:learning|taking|pursuing|studying)|beginner|basic knowledge|basics of|"
                   r"familiar with|exposure to|introductory|planned|enrolled|self-taught basics|learning in progress)\b", re.I)


# ---------------------------------------------------------------------------
# Open-vocabulary support: skills that are not in the taxonomy (any field of work)
# ---------------------------------------------------------------------------
_STOP = set("""a an the and or of in on at to for with by from as is are be been being this that these those it its your you we our their
they them he she his her will would should must can could may might shall have has had do does did not no nor any all each every
such other than then so very also etc including include includes eg e.g ie i.e via per into within across over under about up out
able willing ready plus preferred required requirement requirements mandatory essential desirable must-have nice""".split())
_GENERIC = set("""experience experienced knowledge knowledgeable understanding skill skills ability abilities proficiency proficient familiarity familiar
exposure expertise background command grasp competence competency competencies capability strong solid good excellent sound deep thorough basic
working practical hands-on hands relevant prior professional extensive some proven demonstrated year years yr yrs month months minimum least
related field various using use used candidate candidates role job position team teams environment work works like well new high level levels
similar equivalent preferably ideally strongly highly advanced intermediate expert certification certifications certified certificate
valid registration principles concepts fundamentals basics understanding demonstrable another other related discipline disciplines field fields
recognised recognized university college institute accepted equivalent practical any clear state""".split())
# Words that are too broad to give partial credit on their own ("management" alone is not "inventory management").
_BROAD = set("""management manag manage engineering engineer design analysis analys analysi system systems process data development develop operat
operations planning plan control technical service services report reporting software tool tools equipment maintenance handling support
production product products project projects quality business application applications methods method techniques technique standards standard""".split())
_DEGREE = re.compile(r"\b(?:degree|bachelor|master|diploma|graduate|graduation|b\.?\s?tech|b\.?e\b|m\.?\s?tech|b\.?sc|m\.?sc|phd|ph\.d|mba|pgdm|llb|b\.?com|m\.?com|b\.?ed|bba|cgpa|gpa|percentage|qualification|qualified)\b", re.I)
_LEAD = re.compile(r"^(?:(?:candidates?|applicants?|you)\s+(?:should|must|will)?\s*(?:have|possess|be)\s+|(?:must|should)\s+(?:have|possess|be)\s+|"
                   r"(?:at least|minimum(?: of)?|min\.?)\s+|\d+\s*\+?\s*(?:-|–|to)?\s*\d*\s*\+?\s*(?:years?|yrs?)\s*(?:of\s+)?|"
                   r"(?:proven|demonstrated|strong|solid|good|excellent|sound|deep|thorough|basic|working|practical|hands-on|hands on|in-depth|relevant|prior|"
                   r"professional|extensive|some|any|clear|very good|sound)\s+|"
                   r"(?:experience|exposure|knowledge|understanding|proficiency|familiarity|expertise|background|command|grasp|skills?|ability|capability|"
                   r"competence|track record|certification|training|working knowledge|hands-on experience)\s*(?:in|with|of|on|to|using|across|for|as)?\s+|"
                   r"(?:a|an|the)\s+)", re.I)


_VERBS = set("""read write work perform handle manage operate prepare ensure maintain use support create build develop conduct coordinate
communicate lead learn travel follow apply execute deliver review monitor analyse analyze identify plan organize organise implement interpret""".split())


def _stem(w):
    for suf in ("ings", "ing", "ations", "ation", "ments", "ment", "ies", "es", "ed", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[:-len(suf)] + ("y" if suf == "ies" else "")
    return w


def _tokens(text):
    words = re.findall(r"[a-z0-9][a-z0-9+#&]*", str(text or "").lower())
    return {_stem(w) for w in words if w not in _STOP and w not in _GENERIC and len(w) > 1}


def _open_phrases(text, full_clause=None, had_skills=False):
    """Candidate skill phrases from a requirement line, for skills that are not in the taxonomy.
    Leftovers next to a recognised skill must be at least two words ("Clear" from "Clear communication skills" is dropped)."""
    if _DEGREE.search(full_clause or text): return []
    out = []
    for part in re.split(r",|;|:|\(|\)|/|\band\b|\bor\b|\betc\b|\bincluding\b|\bsuch as\b|\be\.g\.?", text, flags=re.I):
        ph = part.strip(" .-–•*\t\"'")
        for _ in range(6):
            new = _LEAD.sub("", ph).strip(" .-–")
            if new == ph: break
            ph = new
        ph = re.sub(r"\b(?:skills?|knowledge|experience|is a plus|a plus|preferred|required|is required|is preferred)\s*$", "", ph, flags=re.I).strip(" .-–")
        ph = re.sub(r"^(?:(?:of|with|in|for|on|to|at|by|from|as|the|a|an|its|their|your)\s+)+", "", ph, flags=re.I)
        ph = re.sub(r"(?:\s+(?:of|with|in|for|on|to|at|by|from|as|the|a|an))+$", "", ph, flags=re.I).strip(" .-–")
        words = ph.split()
        if not (1 <= len(words) <= 5) or len(ph) > 48 or not re.search(r"[A-Za-z]{2}", ph): continue
        if not _tokens(ph): continue
        if re.search(r"[가-힣]", ph): continue        # Korean leftovers ("등 BI 툴 사용 경험") are not skill names
        if re.fullmatch(r"(?:business|native|fluent|conversational|advanced|basic)(?:[ -]level)?|level \d+(?: or higher)?|(?:im|ih|al)\d? or higher", ph, re.I): continue
        if len(words) == 1 and (had_skills or len(ph) < 3 or ph.lower() in _BROAD or ph.lower() in _VERBS): continue
        if words[-1].lower() in _VERBS and len(words) <= 2: continue
        out.append(ph[0].upper() + ph[1:])
    return out


def _heading(line):
    """Return (section, rest_of_line) when the line starts with a section heading, else (None, line)."""
    clean = re.sub(r"[*_#\[\]【】〈〉<>《》「」『』]+", "", _BULLET.sub("", line)).strip()
    low = clean.lower()
    for section, pat in _HEAD_ORDER:
        m = re.fullmatch(r"(?:" + pat + r")\s*:?\s*", low)
        if m and len(clean) <= 60:
            return section, ""
        m = re.match(r"(?:" + pat + r")\s*:\s*(.+)$", low)
        if m and len(clean[:m.start(1)]) <= 45:
            return section, clean[m.start(1):]
    return None, line


class AIAnalysisPipeline:
    """Local, explainable pipeline. No external model/API is required."""
    def __init__(self, repository):
        self.repo = repository
        self._lex_key = None
        self._lex = None

    # ---------------- taxonomy / lexicon ----------------
    def _lexicon(self):
        taxonomy = self.repo.get_taxonomy()
        meta = self.repo.get_skill_meta()
        key = hashlib.md5(json.dumps([taxonomy, meta], sort_keys=True).encode()).hexdigest()
        if key == self._lex_key:
            return self._lex
        patterns = {}
        for skill, aliases in taxonomy.items():
            # Ambiguous names (React, Excel, Go, R, C) are only matched through their case-sensitive alias.
            canonical = [] if ("cs:" + skill) in aliases else [skill]
            patterns[skill] = self._compile_many(dict.fromkeys(canonical + list(aliases)))
        # implied closure: PyTorch -> Deep Learning -> Machine Learning
        implies = {s: set((meta.get(s) or {}).get("implies", [])) for s in taxonomy}
        closure = {}
        for s in taxonomy:
            seen, stack = set(), list(implies[s])
            while stack:
                x = stack.pop()
                if x in seen or x == s or x not in taxonomy: continue
                seen.add(x); stack.extend(implies.get(x, ()))
            closure[s] = seen
        related = {s: set((meta.get(s) or {}).get("related", [])) for s in taxonomy}
        for s in list(related):  # make "related" symmetric
            for r in related[s]:
                if r in related: related[r].add(s)
        category = {s: (meta.get(s) or {}).get("category") or
                    ("Soft Skill" if s in ("Communication", "Problem Solving") else "Technical") for s in taxonomy}
        exclude = {}
        for s_ in taxonomy:
            ex = (meta.get(s_) or {}).get("exclude") or []
            if ex: exclude[s_] = re.compile("|".join(re.escape(e) for e in sorted(ex, key=len, reverse=True)), re.I)
        self._lex = {"patterns": patterns, "closure": closure, "related": related, "category": category, "exclude": exclude}
        self._lex_key = key
        return self._lex

    @staticmethod
    def _bounded(alias, case_sensitive=False):
        """Word boundaries that also work in Korean text: 'Python을', 'SQL과' and 'Excel 활용' all count,
        while a Korean alias may be followed by a particle (파이썬을) but not preceded by another syllable."""
        a = alias if case_sensitive else alias.lower()
        left = r"(?<![가-힣])" if re.match(r"[가-힣]", a) else (r"(?<![A-Za-z0-9_-])" if case_sensitive else r"(?<![A-Za-z0-9_])")
        right = "" if re.search(r"[가-힣]$", a) else (r"(?![A-Za-z0-9_&+#-])" if case_sensitive else r"(?![A-Za-z0-9_])")
        return left + re.escape(a) + right

    @classmethod
    def _compile_many(cls, aliases):
        """One case-insensitive and one case-sensitive regex per skill (fast to scan)."""
        ci = sorted([a for a in aliases if not a.startswith("cs:")], key=len, reverse=True)
        cs = sorted([a[3:] for a in aliases if a.startswith("cs:")], key=len, reverse=True)
        out = []
        if ci: out.append(re.compile("|".join(cls._bounded(a) for a in ci), re.I))
        if cs: out.append(re.compile("|".join(cls._bounded(a, True) for a in cs)))
        return out

    @classmethod
    def _compile(cls, alias):
        if alias.startswith("cs:"):
            return re.compile(cls._bounded(alias[3:], True))
        return re.compile(cls._bounded(alias), re.I)

    def _patterns_for(self, name, lex=None):
        lex = lex or self._lexicon()
        return lex["patterns"].get(name) or [self._compile(name)]

    def _mentions(self, text, lex=None):
        """Canonical skills explicitly mentioned in a piece of text."""
        lex = lex or self._lexicon()
        out = []
        for s, pats in lex["patterns"].items():
            if not any(p.search(text) for p in pats): continue
            ex = lex["exclude"].get(s)
            if ex and not any(p.search(ex.sub(" ", text)) for p in pats): continue   # only excluded phrases matched
            out.append(s)
        return out

    # ---------------- text ----------------
    def clean_text(self, text):
        return re.sub(r"\s+", " ", str(text or "")).strip()

    def _units(self, job_text):
        """Split a posting into (section, sentence) units, tracking headings."""
        text = str(job_text or "").replace("\r", "")
        section = "Unclear"
        units = []
        for raw in text.split("\n"):
            if not raw.strip(): continue
            head, rest = _heading(raw)
            if head and not rest:            # block heading on its own line
                section = head; continue
            line_section = section
            body = raw
            for sent in re.split(r"(?<=[.!?])\s+", _BULLET.sub("", body).strip()):
                if not sent.strip(): continue
                h, r = _heading(sent)          # inline "Required: Python, SQL."
                if h and r:
                    units.append((h, r.strip(), True))
                else:
                    units.append((line_section, sent.strip(), False))
        return units

    @staticmethod
    def _clause_priority(clause):
        low = clause.lower()
        if _CUE_NEG.search(low) or _CUE_PREF.search(low) or _CUE_PREF_KO.search(low) or _CUE_NEG_KO.search(low): return "Preferred"
        if _CUE_REQ.search(low) or _CUE_REQ_KO.search(low): return "Required"
        return None

    @staticmethod
    def _sentence_priority(sentence):
        """Only use a sentence-wide cue when the sentence is not mixed."""
        low = sentence.lower()
        pref = bool(_CUE_NEG.search(low) or _CUE_PREF.search(low) or _CUE_PREF_KO.search(low) or _CUE_NEG_KO.search(low))
        req = bool(_CUE_REQ.search(low) or _CUE_REQ_KO.search(low))
        return "Preferred" if pref and not req else ("Required" if req and not pref else None)

    def _first_pos(self, skill, text, lex):
        pos = [m.start() for p in lex["patterns"].get(skill, []) for m in [p.search(text)] if m]
        return min(pos) if pos else 10**6

    def _group_alternatives(self, clause, skills, lex):
        """'SolidWorks or CATIA', 'Python/R', 'B.Com / M.Com' -> one requirement 'SolidWorks / CATIA' met by either."""
        out, used = [], set()
        for seg in re.split(r",|;|\band\b|\bas well as\b|\s및\s", clause, flags=re.I):
            if not re.search(r"\bor\b|/|또는|혹은|이나\s|나\s", seg, re.I): continue
            here = [s for s in skills if s not in used and self._first_pos(s, seg, lex) < 10**6]
            by_cat = {}
            for s_ in here: by_cat.setdefault(lex["category"].get(s_), []).append(s_)
            for cat, group in by_cat.items():
                if cat not in ("Education", "Discipline"):   # "SolidWorks or CATIA 3D 모델링": CAD is implied, not an alternative
                    group = [g for g in group if not any(g in lex["closure"].get(o, ()) for o in group if o != g)]
                if len(group) >= 2:
                    group.sort(key=lambda g: self._first_pos(g, seg, lex))
                    out.append(" / ".join(group)); used.update(group)
        return out + [s for s in skills if s not in used]

    def _alternatives(self, name, lex):
        parts = [p.strip() for p in name.split(" / ")]
        return parts if len(parts) > 1 and all(p in lex["patterns"] for p in parts) else None

    def extract_requirements(self, job_text):
        lex = self._lexicon()
        rank = {"Required": 3, "Preferred": 2, "Unclear": 1}
        found = {}
        open_found = {}
        for section, sentence, inline in self._units(job_text):
            if section == "Skip": continue
            for clause in _CLAUSE_SPLIT.split(sentence):
                skills = self._mentions(clause, lex)
                if section in ("Required", "Preferred"):
                    rest = clause
                    for sk in skills:
                        for pat in lex["patterns"][sk]: rest = pat.sub(",", rest)
                    for ph in _open_phrases(rest, clause, bool(skills)):
                        key = frozenset(_tokens(ph))
                        if key and key not in open_found:
                            cue = None if inline else self._clause_priority(clause)
                            pr = "Preferred" if (section == "Preferred" or cue == "Preferred") else "Required"
                            open_found[key] = {"name": ph, "priority": pr, "evidence": sentence[:300]}
                if not skills: continue
                skills = self._group_alternatives(clause, skills, lex)
                cue = None if inline else self._clause_priority(clause)
                if section == "Preferred":
                    priority = "Preferred"                   # "3+ years of Kubernetes" under Nice to have stays Preferred
                elif section == "Required":
                    priority = "Preferred" if cue == "Preferred" else "Required"
                else:
                    if cue is None:
                        cue = self._sentence_priority(sentence)  # "Python and SQL are required."
                    priority = cue or "Unclear"
                for skill in skills:
                    cur = found.get(skill)
                    basis = "section" if section in ("Required", "Preferred") else ("cue" if cue else "none")
                    if cur is None or rank[priority] > rank[cur["priority"]]:
                        found[skill] = {"priority": priority, "evidence": sentence[:300], "basis": basis,
                                        "mentions": (cur or {}).get("mentions", 0) + 1}
                    else:
                        cur["mentions"] += 1
        out = []
        for skill, f in found.items():
            conf = 0.7 + (0.15 if f["basis"] != "none" else 0) + min(0.1, 0.05 * (f["mentions"] - 1))
            alts = self._alternatives(skill, lex)
            out.append({"requirement_id": str(uuid.uuid4()), "name": skill, "category": lex["category"].get((alts or [skill])[0], "Technical"),
                        "priority": f["priority"], "evidence": f["evidence"], "confidence": round(min(conf, 0.98), 2),
                        "confirmed": False})
        known = {frozenset(_tokens(r["name"])) for r in out}
        for key, f in list(open_found.items())[:15]:
            if key in known: continue
            out.append({"requirement_id": str(uuid.uuid4()), "name": f["name"], "category": "Other", "priority": f["priority"],
                        "evidence": f["evidence"], "confidence": 0.55, "confirmed": False, "open_vocab": True})
        order = {"Required": 0, "Unclear": 1, "Preferred": 2}
        out.sort(key=lambda r: (order[r["priority"]], r.get("open_vocab", False), r["name"]))
        return out

    # ---------------- profile evidence ----------------
    PROFILE_SECTIONS = ["skills", "projects", "experience", "certifications", "coursework", "education", "summary", "completed"]

    # ---------------- resume -> profile ----------------
    _RESUME_HEADS = [
        ("skills", r"보유\s?기술|기술\s?스택|보유\s?역량|스킬|역량|사용\s?가능\s?툴|컴퓨터\s?활용\s?능력|(?:technical |core |key |professional |clinical |software |computer |it |engineering |soft )?skills(?: (?:&|and) (?:tools|technologies|abilities|competencies|expertise))?|technologies|tech stack|tools(?: (?:&|and) (?:technologies|software))?|(?:core )?competencies|areas of expertise|expertise|software (?:proficiency|known)|programming languages|languages(?: known)?|strengths|key strengths"),
        ("projects", r"프로젝트(?:\s?경험)?|포트폴리오|연구\s?(?:경험|실적)|졸업\s?(?:작품|프로젝트)|(?:academic |personal |key |selected |major |minor |final year |capstone )?projects?(?: (?:&|and) (?:research|publications))?|research(?: experience| projects| work)?|publications|thesis|dissertation"),
        ("experience", r"경력(?:\s?사항)?|인턴(?:\s?경험)?|대외\s?활동|활동\s?사항|실습\s?경험|임상\s?실습|아르바이트|(?:work |professional |relevant )?experience|employment(?: history)?|internships?|work history|positions? of responsibility|leadership|extracurricular(?: activities)?|activities|volunteering|clinical (?:experience|rotations|postings)|rotations|industrial (?:training|experience|visits?)|in-?plant training|apprenticeship|teaching experience|career history|employment record"),
        ("certifications", r"자격증|자격\s?사항|자격\s?및\s?면허|면허|어학(?:\s?(?:능력|성적))?|수상(?:\s?경력)?|교육\s?이수|certifications?|certificates?|licen[cs]es(?: (?:&|and) certifications)?|courses (?:&|and) certifications|training(?:s| (?:&|and) certifications)?|professional (?:development|qualifications|memberships)|memberships|registrations?|awards(?: (?:&|and) certifications)?"),
        ("coursework", r"수강\s?과목|이수\s?과목|전공\s?과목|(?:relevant )?coursework|courses|academic courses"),
        ("education", r"학력(?:\s?사항)?|education(?:al background)?|academic (?:background|qualifications?)|qualifications"),
        ("summary", r"자기\s?소개(?:서)?|소개|summary|profile|professional summary|career objective|objective|about me"),
        ("skip", r"hobbies|interests|references|declaration|personal (?:details|information)|contact|취미|특기|인적\s?사항|연락처|병역(?:\s?사항)?"),
    ]

    def parse_resume(self, text):
        """Split resume text into profile sections by its headings; each line becomes one evidence item."""
        prof = {k: [] for k in self.PROFILE_SECTIONS}
        section = "summary"
        for raw in str(text or "").replace("\r", "").split("\n"):
            line = _BULLET.sub("", raw).strip(" \t|:-–•")
            if not line: continue
            low = re.sub(r"\s+", " ", re.sub(r"[^a-z가-힣&/ ]", "", line.lower())).strip()
            head = next((k for k, pat in self._RESUME_HEADS if re.fullmatch(pat, low)), None) if len(line) <= 45 else None
            if head:
                section = head; continue
            # "Skills: Python, SQL" style lines
            m = re.match(r"^([A-Za-z가-힣 &/]{2,40}):\s*(.+)$", line)
            if m:
                h = next((k for k, pat in self._RESUME_HEADS if re.fullmatch(pat, m.group(1).lower().strip())), None)
                if h and h != "skip":
                    prof[h].append(m.group(2)); continue
            if section != "skip":
                prof[section].append(line)
        return prof

    _SKILL_LABEL = re.compile(r"^\s*([A-Za-z][A-Za-z &/+\-]{1,40}?)\s*[:\-–—]\s+(?=\S)")

    def split_skill_line(self, line):
        """'Languages & Databases: Python, SQL, SQLite.' -> ['Python', 'SQL', 'SQLite'].
        Drops the group label, splits on commas / semicolons / bullets / pipes / ' and ' / ' & ', removes trailing
        full stops. A 'Familiar with:' or 'Basic:' label is kept as '(beginner)' so it still counts as partial evidence."""
        text = str(line or "").strip()
        weak = False
        m = self._SKILL_LABEL.match(text)
        if m and "," not in m.group(1):
            weak = bool(_WEAK.search(m.group(1)) or re.search(r"\b(basic|learning|beginner|familiar)\b", m.group(1), re.I))
            text = text[m.end():]
        # protect separators inside parentheses: "Exploratory Data Analysis (EDA, stats)"
        depth, buf, parts = 0, "", []
        for ch in text:
            depth += ch == "("; depth -= ch == ")"
            if depth <= 0 and ch in ",;|•·、ㆍ":
                parts.append(buf); buf = ""
            else:
                buf += ch
        parts.append(buf)
        out = []
        for p in parts:
            for q in re.split(r"\s+(?:and|&|및)\s+|\s+/\s+", p, flags=re.I):
                q = re.sub(r"^\s*(?:and|&|etc\.?)\s+", "", q.strip(), flags=re.I).strip(" .;:-–—*\t")
                q = re.sub(r"\s+etc\.?$", "", q, flags=re.I).strip(" .")
                if not q or len(q) > 60 or not re.search(r"[A-Za-z0-9]", q) or q.lower() in ("etc", "others", "more"): continue
                item = q + (" (beginner)" if weak else "")
                if item.lower() not in {o.lower() for o in out}: out.append(item)
        return out

    def fit_level(self, score, required_missing, required_total):
        """A plain-language band. It describes coverage of the posting's requirements, not a hiring probability."""
        if score >= 75 and required_missing <= max(0, required_total // 5): return "Strong fit"
        if score >= 60: return "Good fit"
        if score >= 40: return "Partial fit"
        return "Low fit"

    def match_resume_to_job(self, resume_text, job_text, extra_profile=None):
        """One-shot match used by Quick Match: any posting text + any resume text."""
        prof = self.parse_resume(resume_text)
        for k, v in (extra_profile or {}).items():
            if k in prof and isinstance(v, list): prof[k] += v
        reqs = self.extract_requirements(job_text)
        res = self.match_skills(prof, reqs)
        cnt = {s: sum(x["status"] == s for x in res) for s in ("Matched", "Partially Matched", "Missing")}
        req_rows = [x for x in res if x["priority"] == "Required"]
        req_missing = sum(x["status"] == "Missing" for x in req_rows)
        score = self.calculate_match_score(res)
        years = re.findall(r"(\d+)\s*\+?\s*(?:-|–|to)?\s*\d*\s*\+?\s*years?", str(job_text), re.I) \
            + re.findall(r"경력\s*(\d+)\s*년|(?<!\d)(\d+)\s*년\s*이상", str(job_text))
        years = [y if isinstance(y, str) else next((x for x in y if x), "0") for y in years]
        return {"requirements": reqs, "results": res, "score": score, "total": len(res), **{k.lower().replace(" ", "_"): v for k, v in cnt.items()},
                "skill_match_pct": round(100 * cnt["Matched"] / len(res), 1) if res else 0.0,
                "required_total": len(req_rows), "required_matched": sum(x["status"] == "Matched" for x in req_rows),
                "required_missing": req_missing, "fit": self.fit_level(score, req_missing, len(req_rows)) if res else "No skills found",
                "years_required": max((int(y) for y in years), default=None), "breakdown": self.score_breakdown(res),
                "resume_sections": {k: len(v) for k, v in prof.items()}}

    def build_profile_index(self, profile):
        """One record per profile evidence item, with the skills it mentions and implies."""
        lex = self._lexicon()
        items = []
        for key in self.PROFILE_SECTIONS:
            value = (profile or {}).get(key, [])
            if isinstance(value, str): value = [value]
            for item in value or []:
                if isinstance(item, dict):
                    label = item.get("name") or item.get("title") or item.get("description") or str(item)
                    text = f"{label} {item.get('description', '')}"
                else:
                    label = text = str(item)
                direct = set(self._mentions(text, lex))
                implied = set().union(*[lex["closure"].get(s, set()) for s in direct]) - direct if direct else set()
                toks = _tokens(text)
                items.append({"section": key, "label": str(label), "text": text, "direct": direct, "tokens": toks,
                              "implied": implied, "weak": key != "completed" and bool(_WEAK.search(text))})
        return items

    def match_skills(self, profile, requirements, profile_index=None):
        lex = self._lexicon()
        items = profile_index if profile_index is not None else self.build_profile_index(profile)
        output = []
        rank = {"Matched": 2, "Partially Matched": 1, "Missing": 0}
        for req in requirements:
            alts = self._alternatives(req["name"], lex)
            if alts:
                subs = [self.match_skills(None, [{**req, "name": a}], profile_index=items)[0] for a in alts]
                best = max(subs, key=lambda x: rank[x["status"]])
                best = {**best, "skill": req["name"], "gap_id": str(uuid.uuid4()),
                        "reason": ("Any one of these is enough. " + best["reason"]) if best["status"] != "Missing"
                                  else "None of the alternatives was found in the submitted profile."}
                output.append(best); continue
            name = req["name"]
            if name in lex["patterns"]:
                direct = [i for i in items if name in i["direct"]]
            else:  # skill not in the taxonomy (any field): exact phrase, or every meaningful word present in one entry
                pats = self._patterns_for(name, lex)
                want = _tokens(name)
                direct = [i for i in items if any(p.search(i["text"]) for p in pats) or (want and want <= i["tokens"])]
            implied = [i for i in items if name in i["implied"] and i not in direct]
            strong_direct = [i for i in direct if not i["weak"]]
            strong_implied = [i for i in implied if not i["weak"]]
            ev, match_type = None, "none"
            if strong_direct:
                status, ev, match_type = "Matched", strong_direct[0], "direct"
                reason = f"Your {ev['section']} entry explicitly mentions {name}."
            elif strong_implied:
                status, ev, match_type = "Matched", strong_implied[0], "implied"
                via = sorted(s for s in ev["direct"] if name in lex["closure"].get(s, ()))
                reason = f"Your {ev['section']} entry mentions {', '.join(via)}, which demonstrates {name}."
            elif direct or implied:
                status, ev, match_type = "Partially Matched", (direct or implied)[0], "weak"
                reason = f"{name} appears in your profile, but only as in-progress or beginner-level evidence."
            else:
                partial_sources = set(lex["related"].get(name, set()))
                # A general skill gives partial credit for a specific one (SQL -> PostgreSQL),
                # except plain programming languages (Python alone does not evidence Django).
                partial_sources |= {g for g in lex["closure"].get(name, set()) if lex["category"].get(g) != "Programming"}
                rel = [(i, sorted(i["direct"] & partial_sources)) for i in items if i["direct"] & partial_sources]
                kw = None
                if not rel and name not in lex["patterns"]:
                    want = _tokens(name)
                    best = max(((len(want & i["tokens"]), i) for i in items), key=lambda x: x[0], default=(0, None)) if want else (0, None)
                    if best[1] is not None and len(want) >= 2 and best[0] / len(want) >= 0.5 and (want & best[1]["tokens"]) - _BROAD:
                        kw = best[1]
                if kw is not None:
                    status, ev, match_type = "Partially Matched", kw, "keyword"
                    reason = f"Some key words of \"{name}\" appear in your {kw['section']} entry, but not all of them."
                elif rel:
                    status, (ev, via), match_type = "Partially Matched", rel[0], "related"
                    reason = f"Related evidence found ({', '.join(via)}), but nothing that shows {name} itself."
                else:
                    status, reason = "Missing", "No adequate supporting evidence was found in the submitted profile."
            output.append({"gap_id": str(uuid.uuid4()), "requirement_id": req["requirement_id"], "skill": name,
                           "category": req.get("category") or lex["category"].get(name, "Technical"),
                           "priority": req.get("priority", "Unclear"), "status": status, "reason": reason,
                           "match_type": match_type, "evidence_section": ev["section"] if ev else "",
                           "student_evidence": ev["label"] if ev else "", "job_evidence": req.get("evidence", "")[:350]})
        return output

    # ---------------- scoring ----------------
    def calculate_match_score(self, results):
        """Weighted score: sum(weight x credit) / sum(weight) x 100.
        weight: Required 3, Unclear 2, Preferred 1. credit: Matched 1, Partially Matched 0.5, Missing 0."""
        if not results: return 0.0
        total = sum(PRIORITY_WEIGHT.get(x.get("priority", "Unclear"), 2) for x in results)
        got = sum(PRIORITY_WEIGHT.get(x.get("priority", "Unclear"), 2) * STATUS_CREDIT.get(x["status"], 0) for x in results)
        return round(got / total * 100, 2)

    def score_breakdown(self, results):
        out = {}
        for p in ("Required", "Unclear", "Preferred"):
            rows = [x for x in results if x.get("priority", "Unclear") == p]
            out[p] = {"total": len(rows), "matched": sum(x["status"] == "Matched" for x in rows),
                      "partial": sum(x["status"] == "Partially Matched" for x in rows),
                      "missing": sum(x["status"] == "Missing" for x in rows), "weight": PRIORITY_WEIGHT[p]}
        return out

    def quick_match(self, profile_index, job):
        """Score a posting against a pre-built profile index (used to rank the job list)."""
        reqs = self.extract_requirements(job.get("description", ""))
        res = self.match_skills(None, reqs, profile_index=profile_index)
        req_rows = [x for x in res if x["priority"] == "Required"]
        return {"score": self.calculate_match_score(res), "total": len(res),
                "matched": sum(x["status"] == "Matched" for x in res),
                "partial": sum(x["status"] == "Partially Matched" for x in res),
                "required_total": len(req_rows), "required_matched": sum(x["status"] == "Matched" for x in req_rows),
                "missing_required": [x["skill"] for x in req_rows if x["status"] == "Missing"],
                "results": res}

    def generate_recommendations(self, results):
        resources=self.repo.get_resources()
        grouped={}
        for result in results:
            if result["status"]=="Matched": continue
            skill=result["skill"]
            matches=sorted([r for r in resources if skill in r.get("related_skills",[])],key=lambda r:r["related_skills"].index(skill))
            if matches:
                for resource in matches[:2]:
                    key=resource["resource_id"]
                    if key not in grouped:
                        grouped[key]={"recommendation_id":str(uuid.uuid4()),"analysis_id":None,
                          "gap_ids":[],"skills":[],"action_type":resource["type"],"title":resource["title"],
                          "url":safe_url(resource.get("url")),"priority":"Low","progress_status":"Planned",
                          "rationale":"Build evidence for the linked skill gaps using this learning resource."}
                    grouped[key]["gap_ids"].append(result["gap_id"])
                    grouped[key]["skills"].append(skill)
                    rank={"Low":0,"Medium":1,"High":2}
                    p={"Required":"High","Unclear":"Medium","Preferred":"Low"}.get(result["priority"],"Medium")
                    if rank[p]>rank[grouped[key]["priority"]]: grouped[key]["priority"]=p
            else:
                rec={"recommendation_id":str(uuid.uuid4()),"analysis_id":None,
                  "gap_ids":[result["gap_id"]],"skills":[skill],"action_type":"Project",
                  "title":f"Build evidence for {skill}: a course, certificate or hands-on task",
                  "url":"https://www.coursera.org/search?query="+urllib.parse.quote(skill),
                  "priority":{"Required":"High","Unclear":"Medium","Preferred":"Low"}.get(result["priority"],"Medium"),
                  "progress_status":"Planned","rationale":f"No curated resource yet. Complete a course, certificate, project or on-the-job task for {skill}, then mark it Completed so it counts in your next analysis."}
                grouped[rec["recommendation_id"]]=rec
        for rec in grouped.values():
            rec["gap_ids"]=list(dict.fromkeys(rec["gap_ids"]))
            rec["skills"]=list(dict.fromkeys(rec["skills"]))
        return list(grouped.values())

class ReportService:
    def build_report_data(self, analysis):
        counts={s:sum(x["status"]==s for x in analysis["results"]) for s in ["Matched","Partially Matched","Missing"]}
        return {"analysis":analysis,"counts":counts}

    @staticmethod
    def _pdf_text(value, keep_unicode=False):
        """Escape for reportlab's mini-markup and keep to characters the built-in fonts can draw."""
        import html as _h
        t = str(value if value is not None else "")
        for x, y in {"₹": "Rs ", "₩": "KRW ", "◐": "~", "✓": "", "✕": "", "→": "->", "≥": ">=", "≤": "<=", "×": "x", "Σ": "sum"}.items():
            t = t.replace(x, y)
        if not keep_unicode: t = t.encode("cp1252", "replace").decode("cp1252")
        return _h.escape(t, quote=False)

    def export_pdf(self, analysis, output_path):
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        blob = json.dumps(analysis, ensure_ascii=False)
        korean = bool(re.search(r"[가-힣]", blob))
        if korean:   # built-in Adobe CID font for Korean (no font file needed)
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.cidfonts import UnicodeCIDFont
            try: pdfmetrics.getFont("HYGothic-Medium")
            except KeyError:
                pdfmetrics.registerFont(UnicodeCIDFont("HYGothic-Medium"))
                pdfmetrics.registerFontFamily("HYGothic-Medium", normal="HYGothic-Medium", bold="HYGothic-Medium",
                                              italic="HYGothic-Medium", boldItalic="HYGothic-Medium")
        T = (lambda v: self._pdf_text(v, keep_unicode=True)) if korean else self._pdf_text
        data = self.build_report_data(analysis); a = analysis; ss = getSampleStyleSheet()
        ink, mute, accent = colors.HexColor("#14141A"), colors.HexColor("#6B6B76"), colors.HexColor("#4B3FA8")
        F, FB = ("HYGothic-Medium", "HYGothic-Medium") if korean else ("Helvetica", "Helvetica-Bold")
        title = ParagraphStyle("t", parent=ss["Title"], fontName=FB, fontSize=20, leading=24, alignment=0, textColor=ink, spaceAfter=2)
        h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName=FB, fontSize=12, textColor=accent, spaceBefore=10, spaceAfter=4)
        body = ParagraphStyle("b", parent=ss["Normal"], fontName=F, fontSize=9.5, leading=13, textColor=ink)
        small = ParagraphStyle("s", parent=body, fontSize=8, leading=10.5)
        meta = ParagraphStyle("m", parent=body, textColor=mute)
        cnt = data["counts"]; job = a.get("job", {})
        story = [Paragraph("RAVEN Skill Gap Report", title),
                 Paragraph(T(f"{job.get('title','')}" + (f" - {job.get('company')}" if job.get("company") else "")), ParagraphStyle("j", parent=body, fontSize=12, leading=16)),
                 Paragraph(T(f"Created {str(a.get('created_at',''))[:16].replace('T',' ')} UTC"), meta), Spacer(1, 5*mm)]
        kpis = Table([[Paragraph(f"<font size=18><b>{a['score']:.1f}%</b></font><br/><font color='#6B6B76'>Overall match</font>", body),
                       Paragraph(f"<font size=18 color='#1E8A5A'><b>{cnt['Matched']}</b></font><br/><font color='#6B6B76'>Matched</font>", body),
                       Paragraph(f"<font size=18 color='#B7791F'><b>{cnt['Partially Matched']}</b></font><br/><font color='#6B6B76'>Partially matched</font>", body),
                       Paragraph(f"<font size=18 color='#C0392B'><b>{cnt['Missing']}</b></font><br/><font color='#6B6B76'>Missing</font>", body)]],
                     colWidths=[46*mm]*4)
        kpis.setStyle(TableStyle([("BOX", (0,0), (-1,-1), .5, colors.HexColor("#DDDDE3")), ("INNERGRID", (0,0), (-1,-1), .5, colors.HexColor("#DDDDE3")),
                                  ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#F6F6F9")), ("PADDING", (0,0), (-1,-1), 8)]))
        story += [kpis, Paragraph("Requirements and evidence", h2)]
        status_color = {"Matched": "#1E8A5A", "Partially Matched": "#B7791F", "Missing": "#C0392B"}
        rows = [[Paragraph(f"<b>{h}</b>", small) for h in ("Requirement", "Priority", "Status", "Your evidence", "Why")]]
        for x in a["results"]:
            rows.append([Paragraph(T(x["skill"]), small), Paragraph(T(x["priority"]), small),
                         Paragraph(f"<font color='{status_color.get(x['status'], '#14141A')}'>{T(x['status'])}</font>", small),
                         Paragraph(T(x.get("student_evidence") or "-"), small), Paragraph(T(x.get("reason", "")), small)])
        table = Table(rows, repeatRows=1, colWidths=[34*mm, 18*mm, 22*mm, 52*mm, 58*mm])
        table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#ECEBFA")), ("LINEBELOW", (0,0), (-1,-1), .3, colors.HexColor("#DDDDE3")),
                                   ("VALIGN", (0,0), (-1,-1), "TOP"), ("PADDING", (0,0), (-1,-1), 4),
                                   ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#FAFAFC")])]))
        story.append(table)
        recs = a.get("recommendations", [])
        if recs:
            story.append(Paragraph("Recommended next actions", h2))
            for rec in recs:
                line = f"<b>{T(rec.get('title','Learning action'))}</b> - {T(rec.get('priority','Medium'))} priority, {T(rec.get('progress_status','Planned'))}"
                if rec.get("skills"): line += f"<br/><font color='#6B6B76'>Closes: {T(', '.join(rec['skills']))}</font>"
                url = safe_url(rec.get("url"))
                if url: line += f"<br/><font color='#4B3FA8'>{T(url)}</font>"
                story += [Paragraph(line, body), Spacer(1, 2*mm)]
        story += [Paragraph("How to read this report", h2),
                  Paragraph("Score = sum(weight x credit) / sum(weight) x 100. Weight: Required 3, Unclear 2, Preferred 1. "
                            "Credit: Matched 1, Partially Matched 0.5, Missing 0. Missing means no adequate evidence was found in the "
                            "submitted profile; it does not prove the skill is absent. The score supports a decision; it is not a probability of being hired.", body)]
        def footer(canvas, doc):
            canvas.saveState(); canvas.setFont("Helvetica", 7.5); canvas.setFillColor(mute)
            canvas.drawString(14*mm, 9*mm, "RAVEN Skill Gap Analyzer"); canvas.drawRightString(A4[0] - 14*mm, 9*mm, f"Page {doc.page}")
            canvas.restoreState()
        SimpleDocTemplate(output_path, pagesize=A4, rightMargin=14*mm, leftMargin=14*mm, topMargin=14*mm, bottomMargin=16*mm,
                          title="RAVEN Skill Gap Report", author="RAVEN").build(story, onFirstPage=footer, onLaterPages=footer)

class ApplicationService:
    def __init__(self, repository, retrieval, pipeline, report_service):
        self.repo=repository; self.retrieval=retrieval; self.pipeline=pipeline; self.reports=report_service

    def run_analysis(self,user,profile,job,requirements):
        if not profile: raise ValueError("Complete your profile before running analysis.")
        seen=set(); confirmed=[]
        for r in requirements:
            key=(r.get("name") or "").strip().lower()
            if r.get("confirmed") and key and key not in seen:   # ignore blank and duplicate rows
                seen.add(key); confirmed.append(r)
        if not confirmed: raise ValueError("Confirm at least one job requirement before analysis.")
        profile_data = profile.get("data", profile)
        profile_id = profile.get("profile_id") or profile_data.get("profile_id")
        if not profile_id:
            raise ValueError("Profile record is missing its identifier. Save the profile again.")
        results=self.pipeline.match_skills(self.evidence_profile(user, profile_data),confirmed)
        score=self.pipeline.calculate_match_score(results)
        recs=self.pipeline.generate_recommendations(results)
        # Keep the status of actions the student already started, so a re-analysis does not reset them to Planned.
        latest={}
        for r in reversed(self.repo.list_progress(user["user_id"])): latest[(r.get("activity") or "").strip().lower()]=r["status"]
        for rec in recs:
            st_=latest.get(rec["title"].strip().lower())
            if st_ in ("In Progress","Completed"): rec["progress_status"]=st_
        aid=self.repo.save_analysis(user["user_id"],profile_id,job,confirmed,results,score,recs)
        for r in recs: r["analysis_id"]=aid
        return self.repo.get_analysis(aid,user["user_id"])

    def evidence_profile(self, user, profile_data):
        """Profile + learning actions the student has marked Completed (recommendations or logged activities)."""
        data = dict(profile_data or {})
        done = self.repo.completed_learning(user["user_id"])
        data["completed"] = [f"Completed: {d['activity']} — {', '.join(d['skills'])}" if d["skills"] else f"Completed: {d['activity']}" for d in done]
        return data

    def reanalyze_latest(self,user,profile):
        """Create a new immutable snapshot using the latest saved job and confirmed requirements."""
        history=self.repo.list_analyses(user["user_id"])
        if not history:
            return None
        previous=self.repo.get_analysis(history[0]["analysis_id"],user["user_id"])
        if not previous:
            return None
        return self.run_analysis(user,profile,previous["job"],previous["requirements"])

