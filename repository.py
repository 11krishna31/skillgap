"""SQLite persistence layer. All SQL access is centralized here."""
import sqlite3, json, os, uuid, hashlib, secrets
from datetime import datetime, timezone
from contextlib import contextmanager

DB_PATH = os.environ.get("RAVEN_DB_PATH", os.path.join(os.path.dirname(__file__), "raven.db"))

def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0,tzinfo=None).isoformat() + "Z"

def _hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 180_000).hex()
    return f"{salt}${digest}"

def _verify_password(password, stored):
    try:
        salt, digest = stored.split("$", 1)
        return secrets.compare_digest(_hash_password(password, salt).split("$",1)[1], digest)
    except Exception:
        return False

class Repository:
    def __init__(self, path=DB_PATH):
        self.path = path
        self.initialize()

    @contextmanager
    def conn(self):
        c = sqlite3.connect(self.path, timeout=20)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        try:
            yield c
            c.commit()
        finally:
            c.close()

    def initialize(self):
        with self.conn() as c:
            try: c.execute("PRAGMA journal_mode=WAL")
            except sqlite3.DatabaseError: pass
            c.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE IF NOT EXISTS users(
              user_id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
              password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'Student',
              active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS profiles(
              profile_id TEXT PRIMARY KEY, user_id TEXT UNIQUE NOT NULL REFERENCES users(user_id),
              data_json TEXT NOT NULL, updated_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS resumes(
              resume_id TEXT PRIMARY KEY, profile_id TEXT NOT NULL REFERENCES profiles(profile_id),
              file_name TEXT NOT NULL, file_type TEXT NOT NULL, extracted_text TEXT, uploaded_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS jobs(
              job_id TEXT PRIMARY KEY, title TEXT NOT NULL, company TEXT, location TEXT,
              experience TEXT, education TEXT, source_url TEXT, description TEXT,
              source_type TEXT NOT NULL DEFAULT 'manual', retrieved_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS analyses(
              analysis_id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(user_id),
              profile_id TEXT NOT NULL, job_id TEXT NOT NULL, job_snapshot_json TEXT NOT NULL,
              requirements_json TEXT NOT NULL, results_json TEXT NOT NULL,
              score REAL NOT NULL, created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Completed');
            CREATE TABLE IF NOT EXISTS recommendations(
              recommendation_id TEXT PRIMARY KEY, analysis_id TEXT NOT NULL REFERENCES analyses(analysis_id),
              payload_json TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS progress_records(
              progress_id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(user_id),
              activity TEXT NOT NULL, skill TEXT, status TEXT NOT NULL, notes TEXT,
              previous_analysis_id TEXT, new_analysis_id TEXT, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS taxonomy(
              skill TEXT PRIMARY KEY, synonyms_json TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS resources(
              resource_id TEXT PRIMARY KEY, payload_json TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS quick_matches(
              qm_id TEXT PRIMARY KEY, user_id TEXT NOT NULL, job_key TEXT NOT NULL, title TEXT, company TEXT,
              score REAL NOT NULL, matched INTEGER, total INTEGER, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS meta(
              key TEXT PRIMARY KEY, value TEXT NOT NULL);
            """)
            # Lightweight migrations for databases created by earlier versions.
            self._add_column(c, "jobs", "extra_json", "TEXT NOT NULL DEFAULT '{}'")
            self._add_column(c, "taxonomy", "meta_json", "TEXT NOT NULL DEFAULT '{}'")
            c.execute("""CREATE TABLE IF NOT EXISTS login_attempts(email TEXT NOT NULL, ok INTEGER NOT NULL, at REAL NOT NULL)""")
            for idx in ("CREATE INDEX IF NOT EXISTS ix_an_user ON analyses(user_id, created_at)",
                        "CREATE INDEX IF NOT EXISTS ix_pr_user ON progress_records(user_id, created_at)",
                        "CREATE INDEX IF NOT EXISTS ix_qm_user ON quick_matches(user_id, job_key)",
                        "CREATE INDEX IF NOT EXISTS ix_rec_an ON recommendations(analysis_id)",
                        "CREATE INDEX IF NOT EXISTS ix_la ON login_attempts(email, at)"):
                c.execute(idx)
            # Administrator account: created once. The password comes from RAVEN_ADMIN_PASSWORD, or a random one is
            # generated and printed to the server console (never shown in the app).
            row = c.execute("SELECT user_id FROM users WHERE role='Administrator' LIMIT 1").fetchone()
            if not row:
                admin_email = os.environ.get("RAVEN_ADMIN_EMAIL", "admin@raven.local").strip().lower()
                admin_pw = os.environ.get("RAVEN_ADMIN_PASSWORD") or secrets.token_urlsafe(12)
                c.execute("INSERT INTO users VALUES(?,?,?,?,?,?,?)",
                    (str(uuid.uuid4()), "RAVEN Administrator", admin_email, _hash_password(admin_pw), "Administrator", 1, now_iso()))
                if not os.environ.get("RAVEN_ADMIN_PASSWORD"):
                    print(f"\n[RAVEN] Administrator account created: {admin_email} / {admin_pw}\n"
                          "[RAVEN] Sign in and change this password in Settings.\n", flush=True)

    @staticmethod
    def _add_column(c, table, column, ddl):
        cols = [r["name"] for r in c.execute(f"PRAGMA table_info({table})").fetchall()]
        if column not in cols:
            c.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")

    def register(self, name, email, password, role="Student"):
        user_id = str(uuid.uuid4())
        with self.conn() as c:
            c.execute("INSERT INTO users VALUES(?,?,?,?,?,?,?)",
                      (user_id, name.strip(), email.strip().lower(), _hash_password(password),
                       role, 1, now_iso()))
        return self.get_user(user_id)

    LOCK_AFTER, LOCK_SECONDS = 5, 300

    def login_locked_for(self, email):
        """Seconds until the account can be tried again (0 = not locked). 5 failures in 5 minutes lock it for 5 minutes."""
        import time
        email = (email or "").strip().lower(); now = time.time()
        with self.conn() as c:
            rows = c.execute("SELECT ok, at FROM login_attempts WHERE email=? AND at>? ORDER BY at DESC",
                             (email, now - self.LOCK_SECONDS)).fetchall()
        fails = []
        for r in rows:
            if r["ok"]: break
            fails.append(r["at"])
        if len(fails) >= self.LOCK_AFTER:
            return max(0, int(fails[self.LOCK_AFTER - 1] + self.LOCK_SECONDS - now))   # oldest failure in the window
        return 0

    def authenticate(self, email, password):
        import time
        email = (email or "").strip().lower()
        if not email or not password or self.login_locked_for(email): return None
        with self.conn() as c:
            row = c.execute("SELECT * FROM users WHERE email=? AND active=1", (email,)).fetchone()
            ok = bool(row and _verify_password(password, row["password_hash"]))
            c.execute("INSERT INTO login_attempts VALUES(?,?,?)", (email, int(ok), time.time()))
            c.execute("DELETE FROM login_attempts WHERE at<?", (time.time() - 86400,))
        if ok:
            u = dict(row); u.pop("password_hash", None)
            return u
        return None

    def email_exists(self, email):
        with self.conn() as c:
            return c.execute("SELECT 1 FROM users WHERE email=?", ((email or "").strip().lower(),)).fetchone() is not None

    def update_name(self, user_id, name):
        with self.conn() as c:
            c.execute("UPDATE users SET name=? WHERE user_id=?", (name.strip()[:80], user_id))

    def uses_default_admin_password(self):
        """True when an administrator still has the password that older versions shipped with."""
        with self.conn() as c:
            rows = c.execute("SELECT password_hash FROM users WHERE role='Administrator'").fetchall()
        return any(_verify_password("RavenAdmin123!", r["password_hash"]) for r in rows)

    def export_user_data(self, user_id):
        """Everything stored about one user, for the 'Download my data' button."""
        with self.conn() as c:
            q = lambda sql: [dict(r) for r in c.execute(sql, (user_id,)).fetchall()]
            data = {"user": self.get_user(user_id), "profile": q("SELECT * FROM profiles WHERE user_id=?"),
                    "resumes": q("SELECT r.* FROM resumes r JOIN profiles p ON p.profile_id=r.profile_id WHERE p.user_id=?"),
                    "analyses": q("SELECT * FROM analyses WHERE user_id=?"),
                    "recommendations": q("SELECT r.* FROM recommendations r JOIN analyses a ON a.analysis_id=r.analysis_id WHERE a.user_id=?"),
                    "progress": q("SELECT * FROM progress_records WHERE user_id=?"), "quick_matches": q("SELECT * FROM quick_matches WHERE user_id=?"),
                    "jobs_you_added": [dict(r) for r in c.execute("SELECT * FROM jobs WHERE json_extract(extra_json,'$.owner_user_id')=?", (user_id,)).fetchall()]}
        return data

    def delete_user(self, user_id):
        """Permanently delete a user and everything that belongs to them."""
        with self.conn() as c:
            c.execute("DELETE FROM recommendations WHERE analysis_id IN (SELECT analysis_id FROM analyses WHERE user_id=?)", (user_id,))
            c.execute("DELETE FROM analyses WHERE user_id=?", (user_id,))
            c.execute("DELETE FROM resumes WHERE profile_id IN (SELECT profile_id FROM profiles WHERE user_id=?)", (user_id,))
            c.execute("DELETE FROM profiles WHERE user_id=?", (user_id,))
            c.execute("DELETE FROM progress_records WHERE user_id=?", (user_id,))
            c.execute("DELETE FROM quick_matches WHERE user_id=?", (user_id,))
            c.execute("DELETE FROM jobs WHERE json_extract(extra_json,'$.owner_user_id')=?", (user_id,))
            row = c.execute("SELECT email FROM users WHERE user_id=?", (user_id,)).fetchone()
            if row: c.execute("DELETE FROM login_attempts WHERE email=?", (row["email"],))
            c.execute("DELETE FROM users WHERE user_id=?", (user_id,))

    def get_user(self, user_id):
        with self.conn() as c:
            row = c.execute("SELECT user_id,name,email,role,active,created_at FROM users WHERE user_id=?", (user_id,)).fetchone()
        return dict(row) if row else None

    def change_password(self, user_id, new_password):
        with self.conn() as c:
            c.execute("UPDATE users SET password_hash=? WHERE user_id=?", (_hash_password(new_password), user_id))

    def save_profile(self, user_id, data):
        with self.conn() as c:
            row = c.execute("SELECT profile_id FROM profiles WHERE user_id=?", (user_id,)).fetchone()
            pid = row["profile_id"] if row else str(uuid.uuid4())
            c.execute("""INSERT INTO profiles(profile_id,user_id,data_json,updated_at) VALUES(?,?,?,?)
                         ON CONFLICT(user_id) DO UPDATE SET data_json=excluded.data_json,updated_at=excluded.updated_at""",
                      (pid,user_id,json.dumps(data),now_iso()))
        return pid

    def get_profile(self, user_id):
        with self.conn() as c:
            row=c.execute("SELECT * FROM profiles WHERE user_id=?", (user_id,)).fetchone()
        if not row: return None
        return {"profile_id":row["profile_id"],"data":json.loads(row["data_json"]),"updated_at":row["updated_at"]}

    def save_resume(self, profile_id, filename, text):
        with self.conn() as c:
            c.execute("INSERT INTO resumes VALUES(?,?,?,?,?,?)",
                      (str(uuid.uuid4()),profile_id,filename,filename.rsplit(".",1)[-1].lower(),text,now_iso()))

    def completed_learning(self, user_id):
        """Learning actions whose latest status is Completed: from recommendations and logged progress."""
        latest = {}
        for r in reversed(self.list_progress(user_id)):           # oldest -> newest
            key = ((r.get("activity") or "").strip().lower(), (r.get("skill") or "").strip().lower())
            latest[key] = r
        return [{"activity": r["activity"], "skills": [x.strip() for x in (r.get("skill") or "").split(",") if x.strip()],
                 "completed_at": r["created_at"]} for r in latest.values() if r["status"] == "Completed"]

    def save_quick_match(self, user_id, job_key, title, company, score, matched, total):
        with self.conn() as c:
            c.execute("INSERT INTO quick_matches VALUES(?,?,?,?,?,?,?,?,?)",
                      (str(uuid.uuid4()), user_id, job_key, title, company, score, matched, total, now_iso()))

    def list_quick_matches(self, user_id, job_key=None):
        sql = "SELECT * FROM quick_matches WHERE user_id=?"; args = [user_id]
        if job_key: sql += " AND job_key=?"; args.append(job_key)
        with self.conn() as c:
            return [dict(r) for r in c.execute(sql + " ORDER BY created_at DESC, rowid DESC", args).fetchall()]

    def get_latest_resume(self, profile_id):
        with self.conn() as c:
            row=c.execute("SELECT * FROM resumes WHERE profile_id=? ORDER BY uploaded_at DESC, rowid DESC LIMIT 1",(profile_id,)).fetchone()
        return dict(row) if row else None

    JOB_COLUMNS = ("job_id","title","company","location","experience","education","source_url",
                   "description","source_type","retrieved_at")

    def save_job(self, job):
        extra={k:v for k,v in job.items() if k not in self.JOB_COLUMNS}
        with self.conn() as c:
            c.execute("""INSERT INTO jobs(job_id,title,company,location,experience,education,source_url,
                description,source_type,retrieved_at,extra_json) VALUES(?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(job_id) DO UPDATE SET title=excluded.title,company=excluded.company,
                location=excluded.location,experience=excluded.experience,education=excluded.education,
                source_url=excluded.source_url,description=excluded.description,source_type=excluded.source_type,
                extra_json=excluded.extra_json""",
                (job["job_id"],job["title"],job.get("company",""),job.get("location",""),
                 job.get("experience",""),job.get("education",""),job.get("source_url",""),
                 job.get("description",""),job.get("source_type","manual"),now_iso(),json.dumps(extra)))

    def purge_public_jobs_except(self, keep_ids):
        """Delete shared (not user-owned) sample/live postings that are not in keep_ids. Saved analyses keep
        their own job snapshot, so they are unaffected."""
        keep = list(keep_ids)
        with self.conn() as c:
            rows = c.execute("SELECT job_id FROM jobs WHERE json_extract(extra_json,'$.owner_user_id') IS NULL "
                             "AND source_type IN ('sample_dataset','prepared_dataset','adzuna_api')").fetchall()
            stale = [r["job_id"] for r in rows if r["job_id"] not in set(keep)]
            c.executemany("DELETE FROM jobs WHERE job_id=?", [(i,) for i in stale])
        return len(stale)

    @staticmethod
    def _job_row(row):
        d=dict(row)
        extra=json.loads(d.pop("extra_json",None) or "{}")
        for k,v in extra.items(): d.setdefault(k,v)
        return d

    def get_job(self, job_id, user_id=None):
        with self.conn() as c:
            row=c.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        if not row: return None
        job=self._job_row(row)
        if job.get("owner_user_id") and job["owner_user_id"] != user_id: return None
        return job

    def list_jobs(self, query="", user_id=None):
        """Every word of the query must appear in the title, company, location or description.
        Postings a student pasted are private: they are listed only for that student."""
        words=[w for w in str(query or "").lower().split() if w][:8]
        conds=["(json_extract(extra_json,'$.owner_user_id') IS NULL OR json_extract(extra_json,'$.owner_user_id')=?)"]; params=[user_id or ""]
        for w in words:
            conds.append("(lower(title) LIKE ? OR lower(company) LIKE ? OR lower(location) LIKE ? OR lower(description) LIKE ?)")
            params += [f"%{w}%"]*4
        sql="SELECT * FROM jobs WHERE "+" AND ".join(conds)
        with self.conn() as c:
            rows=c.execute(sql+" ORDER BY retrieved_at DESC, job_id",params).fetchall()
        jobs=[self._job_row(r) for r in rows]
        # Title hits first, then most recently posted.
        if words:
            jobs.sort(key=lambda j: -sum(w in j["title"].lower() for w in words))
        return jobs

    def save_analysis(self, user_id, profile_id, job, requirements, results, score, recommendations):
        aid=str(uuid.uuid4())
        with self.conn() as c:
            c.execute("INSERT INTO analyses VALUES(?,?,?,?,?,?,?,?,?,?)",
                (aid,user_id,profile_id,job["job_id"],json.dumps(job),json.dumps(requirements),
                 json.dumps(results),float(score),now_iso(),"Completed"))
            for rec in recommendations:
                saved_rec=dict(rec)
                saved_rec["analysis_id"]=aid
                c.execute("INSERT INTO recommendations VALUES(?,?,?)",
                          (saved_rec.setdefault("recommendation_id",str(uuid.uuid4())),aid,json.dumps(saved_rec)))
        return aid

    def get_analysis(self, analysis_id, user_id=None):
        with self.conn() as c:
            if user_id:
                row=c.execute("SELECT * FROM analyses WHERE analysis_id=? AND user_id=?",(analysis_id,user_id)).fetchone()
            else:
                row=c.execute("SELECT * FROM analyses WHERE analysis_id=?",(analysis_id,)).fetchone()
        if not row: return None
        d=dict(row)
        d["job"]=json.loads(d.pop("job_snapshot_json"))
        d["requirements"]=json.loads(d.pop("requirements_json"))
        d["results"]=json.loads(d.pop("results_json"))
        return d

    def list_analyses(self, user_id):
        with self.conn() as c:
            rows=c.execute("SELECT analysis_id,job_id,score,created_at,status,job_snapshot_json FROM analyses WHERE user_id=? ORDER BY created_at DESC, rowid DESC",(user_id,)).fetchall()
        out=[]
        for r in rows:
            x=dict(r); x["job"]=json.loads(x.pop("job_snapshot_json")); out.append(x)
        return out

    def list_recommendations(self,analysis_id,user_id):
        with self.conn() as c:
            rows=c.execute("""SELECT r.payload_json FROM recommendations r
                              JOIN analyses a ON a.analysis_id=r.analysis_id
                              WHERE r.analysis_id=? AND a.user_id=?""",(analysis_id,user_id)).fetchall()
        return [json.loads(x["payload_json"]) for x in rows]

    def update_recommendation_status(self,recommendation_id,analysis_id,user_id,status):
        with self.conn() as c:
            row=c.execute("""SELECT r.payload_json FROM recommendations r
                             JOIN analyses a ON a.analysis_id=r.analysis_id
                             WHERE r.recommendation_id=? AND r.analysis_id=? AND a.user_id=?""",
                          (recommendation_id,analysis_id,user_id)).fetchone()
            if not row: return False
            payload=json.loads(row["payload_json"])
            payload["progress_status"]=status
            c.execute("UPDATE recommendations SET payload_json=? WHERE recommendation_id=?",
                      (json.dumps(payload),recommendation_id))
            return True

    def save_progress(self,user_id,activity,skill,status,notes,previous=None,new=None):
        pid=str(uuid.uuid4())
        with self.conn() as c:
            c.execute("INSERT INTO progress_records VALUES(?,?,?,?,?,?,?,?,?)",
                (pid,user_id,activity,skill,status,notes,previous,new,now_iso()))
        return pid

    def list_progress(self,user_id):
        with self.conn() as c:
            rows=c.execute("SELECT * FROM progress_records WHERE user_id=? ORDER BY created_at DESC, rowid DESC",(user_id,)).fetchall()
        return [dict(r) for r in rows]

    def seed_catalogues(self, skills, resources):
        """Load the seed taxonomy and resources.
        Accepts {skill: [aliases]} or {skill: {"aliases":[...], "category":..., "implies":[...], "related":[...]}}.
        When the seed files change, their entries are refreshed; entries added by an administrator are kept."""
        fingerprint=hashlib.sha256(json.dumps([skills,resources],sort_keys=True).encode()).hexdigest()
        with self.conn() as c:
            row=c.execute("SELECT value FROM meta WHERE key='seed_fingerprint'").fetchone()
            refresh = not row or row["value"]!=fingerprint
            verb = "INSERT OR REPLACE" if refresh else "INSERT OR IGNORE"
            for skill,spec in skills.items():
                if isinstance(spec,dict):
                    aliases=spec.get("aliases",[]); meta={k:spec.get(k) for k in ("category","implies","related","exclude") if spec.get(k) is not None}
                else:
                    aliases=list(spec); meta={}
                c.execute(f"{verb} INTO taxonomy(skill,synonyms_json,meta_json) VALUES(?,?,?)",(skill,json.dumps(aliases),json.dumps(meta)))
            for res in resources:
                c.execute(f"{verb} INTO resources VALUES(?,?)",(res["resource_id"],json.dumps(res)))
            c.execute("INSERT OR REPLACE INTO meta VALUES('seed_fingerprint',?)",(fingerprint,))

    def get_taxonomy(self):
        with self.conn() as c:
            rows=c.execute("SELECT * FROM taxonomy ORDER BY skill").fetchall()
        return {r["skill"]:json.loads(r["synonyms_json"]) for r in rows}

    def get_skill_meta(self):
        """{skill: {"category":..., "implies":[...], "related":[...]}}"""
        with self.conn() as c:
            rows=c.execute("SELECT skill,meta_json FROM taxonomy").fetchall()
        return {r["skill"]:json.loads(r["meta_json"] or "{}") for r in rows}

    def save_taxonomy_item(self,skill,synonyms):
        with self.conn() as c:
            c.execute("""INSERT INTO taxonomy(skill,synonyms_json,meta_json) VALUES(?,?,'{}')
                         ON CONFLICT(skill) DO UPDATE SET synonyms_json=excluded.synonyms_json""",
                      (skill,json.dumps(synonyms)))

    def delete_taxonomy_item(self,skill):
        with self.conn() as c: c.execute("DELETE FROM taxonomy WHERE skill=?",(skill,))

    def get_resources(self):
        with self.conn() as c:
            rows=c.execute("SELECT payload_json FROM resources").fetchall()
        return [json.loads(r["payload_json"]) for r in rows]

    def save_resource(self,res):
        with self.conn() as c:
            c.execute("INSERT INTO resources VALUES(?,?) ON CONFLICT(resource_id) DO UPDATE SET payload_json=excluded.payload_json",
                      (res["resource_id"],json.dumps(res)))
    def delete_resource(self,rid):
        with self.conn() as c: c.execute("DELETE FROM resources WHERE resource_id=?",(rid,))
