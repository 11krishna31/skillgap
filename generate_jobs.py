"""Generates seed_data/jobs.json: a LinkedIn-style SAMPLE job dataset for demos and testing.

All companies are fictional and every posting is labelled source_type="sample_dataset".
The postings use realistic structure (About the role / What you'll do / Requirements /
Nice to have / Benefits) so the section-aware extractor can be tested against them.
Replace or extend with real postings from an approved source (see README, "Job sources").

Run:  python tools/generate_jobs.py
"""
import json, os, random

random.seed(20261205)
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "seed_data", "jobs.json")

# The three original demo postings are kept with their IDs so earlier saved analyses still resolve.
ORIGINAL = [
    {"job_id": "JOB-001", "title": "Junior Data Analyst", "company": "Northstar Analytics", "location": "India (Remote)",
     "experience": "0–1 years", "education": "Bachelor's degree in engineering, statistics or related field",
     "source_url": "https://example.com/jobs/junior-data-analyst",
     "description": "We are looking for a Junior Data Analyst. Required: Python, SQL, Excel, statistics and data cleaning. Preferred: Tableau or Power BI, Git and clear communication. Responsibilities include exploratory data analysis, dashboards, reporting and presenting insights."},
    {"job_id": "JOB-002", "title": "Machine Learning Intern", "company": "Nova AI Labs", "location": "Seoul, South Korea",
     "experience": "Internship", "education": "Undergraduate student in AI, CS, data science or related field",
     "source_url": "https://example.com/jobs/ml-intern",
     "description": "Machine Learning Intern. Required skills: Python, machine learning fundamentals, NumPy, Pandas and Scikit-learn. Preferred: deep learning, NLP, Git and cloud computing. Work includes data preprocessing, model training, evaluation and communicating findings."},
    {"job_id": "JOB-003", "title": "AI / Data Science Intern", "company": "Bridge Insight", "location": "Daejeon, South Korea",
     "experience": "Internship", "education": "Undergraduate student",
     "source_url": "https://example.com/jobs/ai-data-science-intern",
     "description": "Required: Python, data analysis, statistics, SQL and problem solving. Preferred: machine learning, data visualization, REST APIs and Streamlit. Candidate should be able to document experiments and present results."},
]
for j, extra in zip(ORIGINAL, [("Remote", "Full-time", "Entry level", "Analytics"),
                               ("Hybrid", "Internship", "Internship", "Artificial Intelligence"),
                               ("On-site", "Internship", "Internship", "Research")]):
    j.update({"workplace_type": extra[0], "employment_type": extra[1], "seniority": extra[2], "industry": extra[3],
              "posted_days_ago": random.randint(1, 20), "applicants": random.randint(20, 180), "source_type": "sample_dataset"})

COMPANIES = [
    ("Bluefin Analytics", "Analytics"), ("Kestrelworks", "Software"), ("Saffron Pay", "Fintech"), ("Tidewater Health Tech", "Healthcare IT"),
    ("Lumenmart Retail", "E-commerce"), ("Orbitline Logistics", "Logistics"), ("Hanbit Mobility", "Automotive"), ("Quillstone Learning", "EdTech"),
    ("Monsoon Media", "Media"), ("Cedarbyte Cloud", "Cloud Services"), ("Pinecrest Insurance", "Insurance"), ("Vantaloop Games", "Gaming"),
    ("Greenleaf Energy Systems", "Energy"), ("Silvertide Bank", "Banking"), ("Arcadia Robotics", "Robotics"), ("Copperfield Telecom", "Telecom"),
    ("Mirae Bio Data", "Biotech"), ("Starling Travel", "Travel"), ("Indigo Agritech", "Agritech"), ("Brightpath HR", "HR Tech"),
    ("Cobalt Security Labs", "Cybersecurity"), ("Nimbus Foods", "FMCG"), ("Riverstone Consulting", "IT Services"), ("Yeonhwa Semiconductor", "Semiconductors"),
]
LOCATIONS = [("Bengaluru, Karnataka, India", "INR"), ("Hyderabad, Telangana, India", "INR"), ("Pune, Maharashtra, India", "INR"),
             ("Chennai, Tamil Nadu, India", "INR"), ("Gurugram, Haryana, India", "INR"), ("Mumbai, Maharashtra, India", "INR"),
             ("Noida, Uttar Pradesh, India", "INR"), ("Kolkata, West Bengal, India", "INR"), ("Seoul, South Korea", "KRW"),
             ("Daejeon, South Korea", "KRW"), ("Seongnam (Pangyo), South Korea", "KRW"), ("Singapore", "SGD"), ("India (Remote)", "INR"),
             ("Asia-Pacific (Remote)", "USD")]
LEVELS = {
    "Internship": dict(prefix="", suffix=" Intern", exp="Internship (final-year students welcome)", years=None, emp="Internship"),
    "Entry level": dict(prefix="Junior ", suffix="", exp="0–1 years", years=None, emp="Full-time"),
    "Associate": dict(prefix="", suffix="", exp="1–3 years", years=1, emp="Full-time"),
    "Mid-Senior level": dict(prefix="", suffix=" II", exp="3–5 years", years=3, emp="Full-time"),
}
EDU = ["Bachelor's degree in Computer Science, Engineering or a related field",
       "Bachelor's degree in a quantitative field (Statistics, Mathematics, Economics, CS)",
       "B.Tech / B.E. / B.Sc. in CS, IT, AI or related discipline", "Any bachelor's degree; equivalent practical experience accepted"]

# role: (base title, about lines, responsibilities, required, preferred, soft)
ROLES = {
    "Data Analyst": ("Data Analyst",
        ["You will turn raw business data into clear answers for our operations and growth teams."],
        ["Write SQL queries to pull and join data from our warehouse", "Clean and prepare datasets for analysis",
         "Build and maintain dashboards that track weekly KPIs", "Run exploratory data analysis and present insights to stakeholders",
         "Support A/B testing and campaign measurement", "Automate recurring reports"],
        ["SQL", "Excel (pivot tables, VLOOKUP)", "Python or R for data analysis", "statistics", "Power BI or Tableau", "data cleaning"],
        ["Looker Studio", "Google Analytics", "dbt", "A/B testing", "BigQuery", "Git"],
        ["communication", "attention to detail", "problem-solving"]),
    "BI Analyst": ("Business Intelligence Analyst",
        ["Join our BI team to design reporting that leadership actually uses."],
        ["Design semantic models and dashboards in Power BI", "Gather reporting requirements from business teams",
         "Write and optimise SQL for reporting datasets", "Document metric definitions", "Monitor data quality issues"],
        ["Power BI (DAX)", "SQL", "Excel", "data modeling", "data visualization"],
        ["Tableau", "Snowflake", "Python", "Azure", "ETL"],
        ["stakeholder management", "communication"]),
    "Data Scientist": ("Data Scientist",
        ["Work on pricing, churn and demand problems with a small, senior-led data science team."],
        ["Frame business problems as machine learning tasks", "Build predictive models and evaluate them with appropriate metrics",
         "Do feature engineering on large, messy datasets", "Communicate results to non-technical stakeholders",
         "Partner with engineers to deploy models", "Design experiments and analyse results"],
        ["Python", "Pandas and NumPy", "scikit-learn", "statistics", "machine learning", "SQL", "model evaluation"],
        ["deep learning", "time series forecasting", "Spark", "AWS", "MLflow", "Docker"],
        ["communication", "problem-solving"]),
    "ML Engineer": ("Machine Learning Engineer",
        ["Help us move models from notebooks into reliable production services."],
        ["Train, tune and evaluate ML models", "Build feature pipelines and model serving endpoints", "Write clean, tested Python code",
         "Monitor model performance in production", "Collaborate with data scientists and backend engineers"],
        ["Python", "PyTorch or TensorFlow", "machine learning", "Docker", "REST APIs", "Git", "data structures and algorithms"],
        ["Kubernetes", "MLflow", "AWS SageMaker", "CI/CD", "FastAPI", "Spark"],
        ["collaboration", "problem-solving"]),
    "AI Engineer": ("AI Engineer (LLM Applications)",
        ["Build generative AI features for customer support and internal knowledge search."],
        ["Design retrieval-augmented generation pipelines", "Evaluate LLM outputs and build evaluation datasets",
         "Integrate LLM APIs into backend services", "Prototype quickly and ship to production", "Write prompt and tooling documentation"],
        ["Python", "large language models", "prompt engineering", "REST APIs", "Git", "NLP"],
        ["LangChain", "vector databases", "FastAPI", "Docker", "Azure", "Hugging Face"],
        ["communication", "self-starter"]),
    "NLP Engineer": ("NLP Engineer",
        ["Work on Korean and English text classification and search."],
        ["Build text classification and named entity recognition models", "Fine-tune transformer models",
         "Create labelled datasets with annotators", "Measure precision and recall on held-out data"],
        ["Python", "natural language processing", "PyTorch", "transformers", "machine learning"],
        ["Elasticsearch", "Docker", "GCP", "large language models", "Spark"],
        ["teamwork", "communication"]),
    "CV Engineer": ("Computer Vision Engineer",
        ["Ship vision models that run on factory-floor cameras."],
        ["Develop object detection and image segmentation models", "Optimise models for edge deployment", "Build data pipelines for image datasets",
         "Benchmark model accuracy and latency"],
        ["Python", "computer vision", "OpenCV", "PyTorch", "deep learning", "Linux"],
        ["C++", "Docker", "TensorRT", "AWS", "MLOps"],
        ["problem-solving", "attention to detail"]),
    "Data Engineer": ("Data Engineer",
        ["Own the pipelines that feed analytics and ML across the company."],
        ["Build batch and streaming data pipelines", "Model data in our warehouse", "Orchestrate workflows with Airflow",
         "Improve data quality checks and monitoring", "Work with analysts to define datasets"],
        ["Python", "SQL", "ETL", "Airflow", "data warehouse", "Spark"],
        ["Kafka", "dbt", "Snowflake", "AWS", "Terraform", "Docker"],
        ["collaboration", "problem-solving"]),
    "Analytics Engineer": ("Analytics Engineer",
        ["Sit between data engineering and analytics and make the warehouse a pleasure to use."],
        ["Build and test dbt models", "Define metrics with finance and product", "Write documentation for datasets", "Optimise SQL performance"],
        ["SQL", "dbt", "data modeling", "Git", "BigQuery or Snowflake"],
        ["Python", "Looker", "Airflow", "CI/CD"],
        ["communication", "attention to detail"]),
    "Backend Python": ("Backend Developer (Python)",
        ["Build the APIs behind our mobile and web apps."],
        ["Design and implement REST APIs", "Write unit tests and integration tests", "Work with PostgreSQL and Redis",
         "Participate in code reviews", "Improve performance and reliability of services"],
        ["Python", "Django or FastAPI", "REST APIs", "PostgreSQL", "Git", "unit testing"],
        ["Docker", "AWS", "Redis", "Celery", "microservices", "CI/CD"],
        ["teamwork", "problem-solving"]),
    "Backend Java": ("Backend Engineer (Java)",
        ["Join the payments platform team building high-throughput services."],
        ["Build microservices with Spring Boot", "Write clean, well-tested Java code", "Design database schemas",
         "Debug production issues", "Collaborate in an agile team"],
        ["Java", "Spring Boot", "SQL", "REST APIs", "object-oriented programming", "data structures and algorithms"],
        ["Kafka", "Kubernetes", "AWS", "Redis", "microservices", "JUnit"],
        ["collaboration", "communication"]),
    "Frontend": ("Frontend Developer",
        ["Craft fast, accessible interfaces used by millions of shoppers."],
        ["Build responsive UI components in React", "Work closely with designers in Figma", "Write unit tests with Jest",
         "Optimise page performance", "Integrate REST APIs"],
        ["JavaScript", "TypeScript", "React", "HTML and CSS", "Git"],
        ["Next.js", "GraphQL", "Figma", "Jest", "CI/CD", "accessibility"],
        ["attention to detail", "collaboration"]),
    "Full Stack": ("Full Stack Developer",
        ["Own features end to end in a small product team."],
        ["Build features across React frontend and Node.js backend", "Design MongoDB and PostgreSQL schemas", "Deploy to AWS",
         "Write tests and fix bugs", "Join sprint planning"],
        ["JavaScript", "React", "Node.js", "REST APIs", "SQL or MongoDB", "Git"],
        ["TypeScript", "Docker", "AWS", "GraphQL", "agile"],
        ["communication", "self-starter"]),
    "Android": ("Android Developer",
        ["Build our flagship Android app for daily commuters."],
        ["Develop features in Kotlin with Jetpack Compose", "Integrate REST APIs", "Write unit tests", "Fix crashes and improve performance"],
        ["Kotlin", "Android SDK", "REST APIs", "Git", "object-oriented programming"],
        ["Java", "Firebase", "CI/CD", "Flutter"],
        ["teamwork", "attention to detail"]),
    "iOS": ("iOS Developer",
        ["Help build a beautiful, reliable iOS banking experience."],
        ["Develop features in Swift and SwiftUI", "Write unit tests", "Work with designers on interaction details", "Integrate REST APIs"],
        ["Swift", "Xcode", "REST APIs", "Git"],
        ["UIKit", "CI/CD", "Figma", "Kotlin"],
        ["attention to detail", "communication"]),
    "DevOps": ("DevOps Engineer",
        ["Keep our platform fast, observable and boring in the best way."],
        ["Maintain CI/CD pipelines", "Manage infrastructure as code with Terraform", "Operate Kubernetes clusters",
         "Improve monitoring and alerting", "Automate routine operations with scripts"],
        ["Linux", "Docker", "Kubernetes", "CI/CD", "Bash scripting", "AWS or Azure"],
        ["Terraform", "Prometheus and Grafana", "Python", "Helm", "computer networking"],
        ["troubleshooting", "communication"]),
    "Cloud": ("Cloud Engineer",
        ["Help customers migrate workloads to the cloud."],
        ["Design cloud architectures for customer workloads", "Automate deployments", "Implement IAM and security best practices",
         "Troubleshoot networking and performance issues"],
        ["AWS", "cloud computing", "Linux", "computer networking (TCP/IP, DNS)", "Terraform"],
        ["Azure", "GCP", "Docker", "Python", "Kubernetes"],
        ["communication", "problem-solving"]),
    "SRE": ("Site Reliability Engineer",
        ["Own reliability for services handling millions of requests per day."],
        ["Define SLOs and improve observability", "Respond to incidents and write postmortems", "Automate toil with Python and Go",
         "Tune Kubernetes workloads"],
        ["Linux", "Kubernetes", "monitoring and alerting (Prometheus, Grafana)", "Python or Go", "computer networking"],
        ["Terraform", "AWS", "Kafka", "distributed systems"],
        ["troubleshooting", "collaboration"]),
    "QA": ("QA Automation Engineer",
        ["Raise the quality bar on our web and mobile releases."],
        ["Build automated UI tests with Selenium or Playwright", "Write API tests", "Maintain test suites in CI",
         "Report and track bugs in Jira"],
        ["test automation", "Selenium or Playwright", "Python or Java", "REST APIs", "Git"],
        ["Appium", "CI/CD", "Jira", "agile", "SQL"],
        ["attention to detail", "communication"]),
    "Security": ("Cybersecurity Analyst",
        ["Join a 24x7 security operations team protecting a regulated business."],
        ["Monitor alerts in our SIEM", "Investigate and triage security incidents", "Run vulnerability assessments",
         "Write incident reports", "Support identity and access management reviews"],
        ["cybersecurity", "networking", "SIEM", "Linux", "incident triage"],
        ["penetration testing", "Python", "cloud security on AWS", "OWASP", "active directory"],
        ["attention to detail", "communication"]),
    "Business Analyst": ("Business Analyst",
        ["Translate business needs into clear requirements for our engineering teams."],
        ["Run requirements gathering workshops", "Write user stories and acceptance criteria", "Map current and future processes",
         "Analyse data to support decisions", "Track delivery in Jira"],
        ["business analysis", "requirements gathering", "SQL", "Excel", "user stories"],
        ["Power BI", "agile", "Jira", "process mapping"],
        ["communication", "stakeholder management", "problem-solving"]),
    "Product Analyst": ("Product Analyst",
        ["Help product teams decide what to build next using data."],
        ["Define product metrics and dashboards", "Analyse funnels and retention", "Design and read A/B tests",
         "Present findings to product managers"],
        ["SQL", "A/B testing", "statistics", "data visualization", "Excel"],
        ["Python", "Looker", "Amplitude", "BigQuery"],
        ["communication", "problem-solving"]),
    "APM": ("Associate Product Manager",
        ["Own a slice of our product roadmap from discovery to launch."],
        ["Write product requirements", "Prioritise the backlog with engineering", "Talk to users and run user research",
         "Track launch metrics"],
        ["product management", "user research", "data analysis", "agile"],
        ["SQL", "Figma", "Jira", "A/B testing"],
        ["communication", "leadership", "cross-functional collaboration"]),
    "UX": ("UI/UX Designer",
        ["Design clear, friendly experiences for first-time investors."],
        ["Create wireframes and high-fidelity prototypes in Figma", "Run usability testing sessions", "Maintain the design system",
         "Work closely with frontend developers"],
        ["Figma", "UX design", "interactive prototyping", "user research"],
        ["HTML and CSS", "motion design", "accessibility"],
        ["communication", "collaboration"]),
    "MLOps": ("MLOps Engineer",
        ["Build the platform our data scientists use to train and deploy models."],
        ["Build model training and deployment pipelines", "Manage model registry and monitoring", "Containerise ML workloads",
         "Automate infrastructure"],
        ["Python", "MLOps", "Docker", "Kubernetes", "CI/CD", "machine learning"],
        ["Kubeflow", "Terraform", "GCP Vertex AI", "Airflow"],
        ["collaboration", "problem-solving"]),
    "Software Engineer": ("Software Engineer (C++)",
        ["Write performance-critical software for embedded and desktop platforms."],
        ["Develop and optimise C++ modules", "Write unit tests", "Debug on Linux", "Review code and contribute to design"],
        ["C++", "data structures and algorithms", "object-oriented programming", "Linux", "Git"],
        ["Python", "embedded C", "CI/CD", "multithreading"],
        ["problem-solving", "teamwork"]),
}

# ---- Roles outside software (engineering disciplines and other professions).
# Each: (title, about, responsibilities, required, preferred, soft, options)
SECTOR_COMPANIES = {
    "manufacturing": [("Sahyadri Auto Components", "Automotive"), ("Ironleaf Machine Works", "Industrial Machinery"), ("Deccan Forge & Castings", "Manufacturing"),
                      ("Hanil Precision Parts", "Automotive"), ("Narmada Pumps & Valves", "Industrial Equipment"), ("Vayu Aero Structures", "Aerospace")],
    "construction": [("Bluestone Infra Projects", "Construction"), ("Kaveri Buildcon", "Real Estate"), ("Setu Structural Consultants", "Civil Engineering"),
                     ("Daehan Construction & Engineering", "Construction"), ("Greenline Highways", "Infrastructure")],
    "power": [("Suryodaya Power Solutions", "Renewable Energy"), ("Gridwise Electricals", "Electrical Contracting"), ("Ujjwal Switchgear", "Electrical Equipment"),
              ("Bright MEP Consultants", "MEP Services")],
    "electronics": [("Nandi Semiconductor Labs", "Semiconductors"), ("Circuitry Embedded Systems", "Electronics"), ("Yeonhwa Semiconductor", "Semiconductors"),
                    ("Pulse Medical Devices", "Medical Devices")],
    "process": [("Godavari Chemicals", "Chemicals"), ("Sanjeevani Pharma", "Pharmaceuticals"), ("Ocean Crest Refineries", "Oil & Gas"), ("Amrut Dairy Foods", "Food Processing")],
    "health": [("Sunrise Multispeciality Hospital", "Hospitals"), ("CarePlus Clinics", "Healthcare"), ("Medisync Clinical Research", "Clinical Research"),
               ("Seoul Global Medical Center", "Hospitals")],
    "business": [("Ledgerline Associates", "Accounting"), ("Saffron Pay", "Fintech"), ("Nimbus Foods", "FMCG"), ("Brightpath HR", "HR Services"),
                 ("Orbitline Logistics", "Logistics"), ("Lumenmart Retail", "Retail"), ("Silvertide Bank", "Banking")],
    "education": [("Quillstone Learning", "EdTech"), ("Greenfield Public School", "Education"), ("Vidya Coaching Centre", "Education")],
    "hospitality": [("Hotel Marigold Residency", "Hospitality"), ("Coastal Pearl Resorts", "Hospitality")],
    "media": [("Monsoon Media", "Media"), ("Inkwell Design Studio", "Design")],
    "legal": [("Mehra & Rao Legal Associates", "Legal Services"), ("Lexpoint Corporate Advisory", "Legal Services")],
}
ENG = lambda disc: [f"B.E. / B.Tech in {disc}", f"Diploma or B.E. in {disc}", f"Bachelor's degree in {disc} or a related discipline"]
ROLES.update({
    "Mech Design": ("Mechanical Design Engineer", ["Design sheet-metal and plastic parts for our pump and valve range."],
        ["Create 3D models and 2D drawings for new parts", "Run tolerance stack-up and design reviews", "Work with the shop floor on manufacturability",
         "Prepare BOMs and release drawings in PLM", "Support prototype builds and testing"],
        ["SolidWorks or CATIA", "GD&T", "engineering drawings", "machine design", "sheet metal design", "design for manufacturing"],
        ["ANSYS for FEA", "Teamcenter or Windchill", "injection moulding", "3D printing"], ["problem-solving", "teamwork"],
        {"edu": ENG("Mechanical Engineering"), "sector": "manufacturing", "trainee": True}),
    "Production": ("Production Engineer", ["Run safe, efficient shifts on our machining and assembly lines."],
        ["Plan daily production and manpower", "Improve cycle time and OEE", "Lead kaizen and 5S activities", "Coordinate with quality and maintenance",
         "Maintain production records"],
        ["production planning", "manufacturing processes such as machining and welding", "lean manufacturing", "CNC machines", "root cause analysis"],
        ["Six Sigma Green Belt", "SAP PP", "total productive maintenance", "AutoCAD"], ["leadership", "communication"],
        {"edu": ENG("Mechanical or Production Engineering"), "sector": "manufacturing", "trainee": True}),
    "Quality": ("Quality Engineer", ["Own supplier and in-process quality for automotive parts."],
        ["Handle customer complaints with 8D reports", "Prepare PPAP and control plans", "Run SPC and process capability studies",
         "Audit processes against IATF 16949", "Train operators on inspection standards"],
        ["quality control", "root cause analysis (8D)", "FMEA", "SPC", "ISO 9001 or IATF 16949", "measuring instruments such as vernier and micrometer"],
        ["Six Sigma", "APQP", "CMM programming", "MS Excel"], ["attention to detail", "communication"],
        {"edu": ENG("Mechanical Engineering"), "sector": "manufacturing", "trainee": True}),
    "HVAC": ("HVAC Design Engineer", ["Design HVAC systems for hospitals, offices and data centres."],
        ["Do heat load calculations", "Size ducts, pipes and equipment", "Prepare HVAC layouts in AutoCAD", "Coordinate with MEP and architects",
         "Review vendor submittals"],
        ["HVAC design", "heat load calculation", "duct design", "AutoCAD", "thermodynamics"],
        ["HAP software", "Revit MEP", "ASHRAE standards", "site visits"], ["communication", "teamwork"],
        {"edu": ENG("Mechanical Engineering"), "sector": "power", "trainee": True}),
    "Civil Site": ("Site Engineer (Civil)", ["Supervise execution of residential and commercial buildings."],
        ["Supervise RCC, masonry and finishing work", "Check reinforcement against drawings", "Prepare daily progress reports",
         "Coordinate with contractors and suppliers", "Ensure site safety"],
        ["site execution", "AutoCAD", "quantity estimation and BBS", "reading structural drawings", "concrete testing"],
        ["Primavera P6 or MS Project", "total station surveying", "contractor billing", "safety compliance"], ["leadership", "communication"],
        {"edu": ENG("Civil Engineering"), "sector": "construction", "trainee": True}),
    "Structural": ("Structural Design Engineer", ["Design RCC and steel structures for industrial and residential projects."],
        ["Model and analyse structures in ETABS and STAAD Pro", "Design foundations, beams, columns and slabs", "Check designs against IS codes",
         "Prepare design reports and drawings", "Coordinate with architects"],
        ["structural analysis", "ETABS or STAAD Pro", "RCC design", "IS 456 and IS 1893", "AutoCAD"],
        ["Tekla Structures", "steel design", "foundation design", "Revit"], ["attention to detail", "problem-solving"],
        {"edu": ["M.Tech in Structural Engineering", "B.E. / B.Tech in Civil Engineering; M.Tech Structural preferred"], "sector": "construction", "trainee": True}),
    "Electrical": ("Electrical Design Engineer", ["Design power distribution for commercial buildings and solar plants."],
        ["Prepare single line diagrams and cable schedules", "Do load calculations and cable sizing", "Design earthing and lighting systems",
         "Run studies in ETAP", "Support testing and commissioning"],
        ["electrical design", "power systems", "cable sizing", "AutoCAD Electrical", "earthing and lighting design"],
        ["ETAP", "solar PV design", "DIALux", "testing and commissioning"], ["communication", "teamwork"],
        {"edu": ENG("Electrical Engineering"), "sector": "power", "trainee": True}),
    "Embedded": ("Embedded Systems Engineer", ["Build firmware for connected medical and industrial devices."],
        ["Write firmware for ARM Cortex microcontrollers", "Bring up new boards with the hardware team", "Debug with oscilloscopes and logic analyzers",
         "Write drivers for sensors and communication interfaces", "Document designs and test results"],
        ["embedded C", "microcontrollers (STM32 or ARM Cortex)", "RTOS", "circuit analysis", "debugging with oscilloscope"],
        ["PCB design in Altium or KiCad", "IoT protocols such as MQTT", "Python", "Git"], ["problem-solving", "teamwork"],
        {"edu": ENG("Electronics and Communication Engineering"), "sector": "electronics", "trainee": True}),
    "VLSI": ("VLSI Design Engineer", ["Join our RTL design and verification team."],
        ["Write RTL in Verilog", "Build testbenches in SystemVerilog and UVM", "Run synthesis and static timing analysis", "Debug simulation failures"],
        ["Verilog", "digital circuits", "SystemVerilog", "static timing analysis"], ["UVM", "FPGA prototyping", "Python or Perl scripting", "Cadence or Synopsys tools"],
        ["attention to detail", "problem-solving"], {"edu": ENG("Electronics Engineering"), "sector": "electronics", "trainee": True}),
    "Process": ("Process Engineer (Chemical)", ["Improve yield and safety in our continuous process plant."],
        ["Monitor plant performance and mass balances", "Prepare and update PFDs and P&IDs", "Support HAZOP studies", "Troubleshoot distillation and heat exchangers",
         "Run process simulations"],
        ["process engineering", "mass and energy balance", "P&ID", "HAZOP", "heat exchangers and distillation"],
        ["Aspen Plus or HYSYS", "Six Sigma", "SAP PM", "GMP"], ["problem-solving", "communication"],
        {"edu": ENG("Chemical Engineering"), "sector": "process", "trainee": True}),
    "Nurse": ("Staff Nurse", ["Care for patients in our critical care and medical wards."],
        ["Assess and monitor patients", "Administer medication and IV therapy", "Maintain nursing documentation", "Educate patients and families",
         "Follow infection control protocols"],
        ["patient care", "medication administration", "IV cannulation", "BLS certification", "registered nurse with state nursing council"],
        ["ACLS", "ICU nursing experience", "electronic medical records", "Korean language (TOPIK)"], ["communication", "teamwork"],
        {"edu": ["B.Sc Nursing or GNM", "GNM / B.Sc Nursing with valid registration"], "sector": "health", "trainee": True, "level_titles": {"Mid-Senior level": "Senior Staff Nurse"}}),
    "CRC": ("Clinical Research Coordinator", ["Coordinate phase II–III trials at our partner hospitals."],
        ["Screen and enrol participants", "Collect informed consent", "Complete case report forms", "Report adverse events", "Prepare for monitoring visits"],
        ["clinical research", "ICH-GCP", "informed consent", "case report forms", "medical terminology"],
        ["pharmacovigilance", "EDC systems", "MS Excel"], ["attention to detail", "communication"],
        {"edu": ["B.Pharm, M.Pharm or life sciences degree", "Bachelor's degree in life sciences, pharmacy or nursing"], "sector": "health", "trainee": True}),
    "Accountant": ("Accounts Executive", ["Handle day-to-day accounting and compliance for our group companies."],
        ["Record journal entries and maintain ledgers", "Process vendor payments", "Prepare bank reconciliations", "File GST and TDS returns", "Support audits"],
        ["accounting", "Tally Prime", "GST and TDS", "bank reconciliation", "MS Excel"], ["SAP FICO", "Ind AS", "statutory audit"],
        ["attention to detail", "time management"], {"edu": ["B.Com / M.Com", "B.Com, M.Com or CA Inter"], "sector": "business", "trainee": True}),
    "Fin Analyst": ("Financial Analyst", ["Support budgeting, forecasting and business reviews."],
        ["Build and maintain financial models", "Prepare monthly MIS and variance analysis", "Support annual budgeting", "Analyse investment proposals"],
        ["financial modeling", "Excel (advanced)", "variance analysis", "budgeting", "accounting fundamentals"], ["Power BI", "SAP", "CFA Level 1", "valuation"],
        ["communication", "attention to detail"], {"edu": ["MBA Finance, CA or B.Com", "Bachelor's degree in commerce or finance; MBA preferred"], "sector": "business"}),
    "Marketing": ("Digital Marketing Executive", ["Grow our online channels and campaigns."],
        ["Plan and run paid campaigns on Google and Meta", "Manage social media calendars", "Track campaign performance in Google Analytics",
         "Write content for blogs and emails", "Do SEO for our website"],
        ["digital marketing", "SEO", "Google Ads", "social media marketing", "Google Analytics"], ["content writing", "Canva or Photoshop", "email marketing", "HubSpot"],
        ["communication", "self-starter"], {"edu": ["Any bachelor's degree; MBA Marketing preferred", "BBA / BMS / MBA in Marketing"], "sector": "business"}),
    "Sales": ("Sales Executive", ["Win and grow accounts across the territory."],
        ["Generate leads and meet prospective clients", "Give product demonstrations", "Negotiate and close deals", "Maintain records in CRM",
         "Achieve monthly sales targets"],
        ["B2B sales", "lead generation", "negotiation", "customer relationship management", "MS Excel"], ["Salesforce or Zoho CRM", "two-wheeler with driving licence",
         "regional language", "key account management"], ["communication", "self-starter"],
        {"edu": ["Any graduate; MBA preferred", "Bachelor's degree in any discipline"], "sector": "business"}),
    "HR": ("HR Recruiter", ["Hire great people for our plants and offices."],
        ["Source candidates through job portals and referrals", "Screen resumes and schedule interviews", "Coordinate offers and onboarding",
         "Maintain recruitment trackers", "Support employee engagement activities"],
        ["end-to-end recruitment", "sourcing candidates", "screening resumes", "MS Excel", "HR operations"], ["Naukri RMS", "HRMS tools", "labour laws", "campus hiring"],
        ["communication", "time management"], {"edu": ["MBA HR or BBA", "Bachelor's degree; MBA / PGDM in HR preferred"], "sector": "business"}),
    "Supply Chain": ("Supply Chain Analyst", ["Keep stock flowing from suppliers to stores."],
        ["Forecast demand for key SKUs", "Plan replenishment and inventory levels", "Track supplier performance", "Prepare MIS reports",
         "Coordinate with logistics partners"],
        ["supply chain management", "demand forecasting", "inventory management", "Excel (advanced)", "SAP MM or another ERP"],
        ["Power BI", "SQL", "logistics operations", "procurement"], ["problem-solving", "communication"],
        {"edu": ["B.E. / B.Tech or MBA in Operations", "Bachelor's degree; MBA in Operations or Supply Chain preferred"], "sector": "business"}),
    "Procurement": ("Procurement Executive", ["Buy the right materials at the right cost."],
        ["Float RFQs and compare quotations", "Raise purchase orders in SAP", "Develop and evaluate vendors", "Negotiate prices and payment terms",
         "Track deliveries"],
        ["procurement", "vendor development", "negotiation", "purchase orders in SAP", "MS Excel"], ["cost estimation", "inventory management", "import procurement"],
        ["communication", "attention to detail"], {"edu": ENG("Mechanical Engineering") + ["Any graduate with procurement experience"], "sector": "manufacturing", "trainee": True}),
    "Teacher": ("Mathematics Teacher", ["Teach mathematics to grades 8–10 (CBSE)."],
        ["Plan and deliver lessons", "Assess students and give feedback", "Run remedial classes", "Communicate with parents", "Use digital tools in class"],
        ["teaching", "lesson planning", "classroom management", "student assessment", "subject knowledge in mathematics"],
        ["CBSE curriculum", "Google Classroom or another LMS", "olympiad coaching"], ["communication", "time management"],
        {"edu": ["B.Sc / M.Sc Mathematics with B.Ed", "Bachelor's or master's degree in mathematics; B.Ed required"], "sector": "education", "trainee": True,
         "level_titles": {"Internship": "Teaching Intern (Mathematics)", "Mid-Senior level": "Senior Mathematics Teacher"}}),
    "Front Office": ("Front Office Executive", ["Welcome guests and run the front desk of a 120-room hotel."],
        ["Handle check-in and check-out", "Manage reservations", "Resolve guest complaints", "Coordinate with housekeeping", "Handle billing"],
        ["front office operations", "guest relations", "reservations", "customer service", "MS Office"], ["Opera PMS", "foreign language", "upselling"],
        ["communication", "attention to detail"], {"edu": ["Degree or diploma in hotel management", "Bachelor's degree in hospitality"], "sector": "hospitality", "trainee": True}),
    "Graphic": ("Graphic Designer", ["Design social, print and packaging creatives for consumer brands."],
        ["Design social media creatives", "Create print and packaging layouts", "Edit short videos", "Maintain brand guidelines"],
        ["graphic design", "Adobe Photoshop", "Adobe Illustrator", "typography", "layout design"], ["video editing in Premiere Pro", "motion graphics", "Figma", "Canva"],
        ["communication", "time management"], {"edu": ["Degree or diploma in design or fine arts", "Bachelor's degree in design; portfolio required"], "sector": "media", "trainee": True}),
    "Legal": ("Legal Associate", ["Support the corporate and commercial practice."],
        ["Draft and review commercial contracts", "Do legal research", "Prepare legal notices and opinions", "Support due diligence", "Track compliance deadlines"],
        ["contract drafting", "legal research", "corporate law", "regulatory compliance", "MS Word"], ["litigation", "intellectual property", "SCC Online or Manupatra"],
        ["communication", "attention to detail"], {"edu": ["LLB from a recognised university", "LLB / BA LLB; enrolled with the Bar Council"], "sector": "legal", "trainee": True}),
})

REQ_HEADS = ["Requirements", "What you'll bring", "Qualifications", "Must have", "What we're looking for", "Basic qualifications"]
PREF_HEADS = ["Nice to have", "Preferred qualifications", "Bonus points", "Good to have"]
DO_HEADS = ["What you'll do", "Responsibilities", "Key responsibilities", "In this role you will"]
REQ_FMT = ["Strong proficiency in {s}", "Hands-on experience with {s}", "Working knowledge of {s}", "Solid understanding of {s}", "Good command of {s}", "{s}"]
PREF_FMT = ["Experience with {s}", "Exposure to {s}", "Familiarity with {s}", "{s}", "Any experience with {s}"]
BENEFITS = ["Health insurance for you and your family", "Learning budget and paid certifications", "Flexible working hours",
            "Hybrid work with a home-office allowance", "Mentorship from senior engineers", "Annual team offsite"]


def salary(currency, level):
    if currency == "INR":
        if level == "Internship": return f"₹{random.choice([15, 20, 25, 30, 40])}K/month stipend"
        lo = {"Entry level": 4, "Associate": 7, "Mid-Senior level": 14}[level] + random.randint(0, 3)
        return f"₹{lo}–{lo + random.randint(3, 8)} LPA"
    if currency == "KRW":
        if level == "Internship": return f"₩{random.choice([2.0, 2.2, 2.5])}M/month"
        lo = {"Entry level": 34, "Associate": 42, "Mid-Senior level": 55}[level] + random.randint(0, 6)
        return f"₩{lo}M–₩{lo + random.randint(6, 15)}M/yr"
    if currency == "SGD":
        if level == "Internship": return "S$1,500–2,000/month"
        lo = {"Entry level": 4.5, "Associate": 5.5, "Mid-Senior level": 7.5}[level]
        return f"S${lo:.1f}K–{lo + 2:.1f}K/month"
    if level == "Internship": return "$800–1,200/month"
    lo = {"Entry level": 18, "Associate": 26, "Mid-Senior level": 40}[level]
    return f"${lo}K–{lo + 12}K/yr"


def soft_line(x):
    if x in ("attention to detail", "self-starter", "troubleshooting", "leadership"):
        return f"- {x[0].upper() + x[1:]}"
    return f"- {random.choice(['Strong', 'Clear', 'Good'])} {x} skills"


def build(role_key, n, level, company, loc):
    base, about, todo, req, pref, soft = ROLES[role_key][:6]
    opt = ROLES[role_key][6] if len(ROLES[role_key]) > 6 else {}
    L = LEVELS[level]
    title = base
    if level in opt.get("level_titles", {}):
        title = opt["level_titles"][level]
    elif level == "Internship":
        word = "Trainee" if opt.get("trainee") else "Intern"
        title = base.replace(" (", f" {word} (") if "(" in base else f"{base} {word}"
    elif level == "Entry level" and not opt:
        title = "Junior " + base if not base.startswith(("Associate", "Junior")) else base
    elif level == "Entry level":
        title = base
    elif level == "Mid-Senior level":
        title = base.replace(" (", " II (") if "(" in base else base + " II"
    workplace = "Remote" if "Remote" in loc[0] else random.choice(["On-site", "Hybrid", "Hybrid", "On-site"])
    k_req = random.randint(max(3, len(req) - 2), len(req))
    req_items = random.sample(req, k_req)
    pref_items = random.sample(pref, random.randint(2, min(4, len(pref))))
    lines = [f"About the role", f"{company[0]} ({company[1]}) is hiring a {title} in {loc[0]}. " + random.choice(about), ""]
    lines += [random.choice(DO_HEADS)] + [f"- {t}" for t in random.sample(todo, min(len(todo), random.randint(4, 5)))] + [""]
    lines.append(random.choice(REQ_HEADS))
    if L["years"]:
        lines.append(f"- {L['years']}+ years of professional experience in a similar role")
    for s in req_items:
        lines.append("- " + random.choice(REQ_FMT).format(s=s))
    lines.append(soft_line(soft[0]))
    edu = random.choice(opt.get("edu", EDU))
    lines.append(f"- {edu}")
    lines += ["", random.choice(PREF_HEADS)] + ["- " + random.choice(PREF_FMT).format(s=s) for s in pref_items]
    if len(soft) > 1:
        lines.append(soft_line(soft[1]))
    lines += ["", "Benefits"] + [f"- {b}" for b in random.sample(BENEFITS, 3)]
    lines += ["", f"About {company[0]}", f"{company[0]} is a fictional {company[1].lower()} company used for this sample posting."]
    return {"job_id": f"LI-{n:04d}", "title": title, "company": company[0], "location": loc[0], "workplace_type": workplace,
            "employment_type": L["emp"], "seniority": level, "experience": L["exp"], "education": edu,
            "industry": company[1], "salary": salary(loc[1], level), "posted_days_ago": random.randint(0, 29),
            "applicants": random.randint(8, 400), "source_url": "", "source_type": "sample_dataset",
            "description": "\n".join(lines)}


jobs = list(ORIGINAL)
n = 1
level_cycle = ["Internship", "Entry level", "Associate", "Mid-Senior level"]
for role_key in ROLES:
    # 4 postings per role, one per seniority level, at different companies/cities
    opt = ROLES[role_key][6] if len(ROLES[role_key]) > 6 else {}
    pool = SECTOR_COMPANIES.get(opt.get("sector"), COMPANIES)
    companies = [random.choice(pool) for _ in range(4)] if len(pool) < 4 else random.sample(pool, 4)
    for i, level in enumerate(level_cycle):
        locs = [l for l in LOCATIONS if "Remote" not in l[0]] if opt.get("sector") else LOCATIONS
        jobs.append(build(role_key, n, level, companies[i], random.choice(locs)))
        n += 1

# ===================== South Korean job market (English text, Korea-specific details) =====================
# Locations, KRW pay, Korean employment types (permanent / contract-to-permanent / conversion-type internship),
# shift patterns, Korean certificates and language tests, typical Korean benefits and hiring steps.
# Separate random generator so adding these never changes the postings above.
kr = random.Random(82)
KR_COMPANIES = {
    "it": [("Nuri Commerce", "E-commerce"), ("Daon Soft", "Software"), ("Hanbit Pay", "Fintech"), ("Saeum Health IT", "Healthcare IT"),
           ("Ongil Mobility", "Mobility"), ("Bareun DataLab", "Data analytics"), ("Ieum Games", "Games")],
    "mfg": [("Daon Precision", "Automotive parts"), ("Hangyeol Machinery", "Industrial machinery"), ("Saebit Semiconductor", "Semiconductors"),
            ("Onnuri Battery", "Secondary batteries"), ("Garam Display", "Displays"), ("Mirae Auto Electronics", "Automotive electronics")],
    "build": [("Hangyeol E&C", "Construction"), ("Saeteo Engineering", "Architecture & engineering"), ("Nuri Plant", "Plant EPC")],
    "power": [("Onnuri Energy", "Renewable energy"), ("Bitgoeul Electric", "Electrical contracting")],
    "health": [("Haneulbit General Hospital", "Hospitals"), ("Saebom Medical", "Medical devices"), ("Dasom CRO", "Clinical research")],
    "biz": [("Bareun Accounting", "Accounting & tax"), ("Nuri Trading", "Trading"), ("Hanul Foods", "Food manufacturing"), ("Daon Logistics", "Logistics"),
            ("Ieum Fashion", "Fashion retail"), ("Hanbit Pay", "Fintech")],
}
KR_LOC = {"it": ["Gangnam-gu, Seoul", "Mapo-gu, Seoul", "Pangyo, Seongnam (Gyeonggi)", "Seongdong-gu, Seoul", "Yeongdeungpo-gu, Seoul", "Guro Digital Complex, Seoul"],
          "mfg": ["Hwaseong, Gyeonggi", "Pyeongtaek, Gyeonggi", "Cheongju, Chungbuk", "Nam-gu, Ulsan", "Gumi, Gyeongbuk", "Asan, Chungnam", "Suwon, Gyeonggi", "Changwon, Gyeongnam"],
          "build": ["Songpa-gu, Seoul", "Songdo, Incheon", "Haeundae-gu, Busan", "Sejong City"],
          "power": ["Naju, Jeonnam", "Yuseong-gu, Daejeon", "Gwangsan-gu, Gwangju"],
          "health": ["Seocho-gu, Seoul", "Seo-gu, Daejeon", "Busanjin-gu, Busan", "Ilsan, Goyang (Gyeonggi)"],
          "biz": ["Jung-gu, Seoul", "Gangseo-gu, Seoul (Magok)", "Jung-gu, Incheon", "Icheon, Gyeonggi", "Yuseong-gu, Daejeon", "Gangseo-gu, Busan"]}
# (filter seniority, title suffix, experience text, years)
KR_LEVELS = [("Entry level", "New Graduate", "New graduate (0 years; graduating students welcome)", None),
             ("Associate", "Experienced", "Experienced, 2+ years", 2),
             ("Mid-Senior level", "Experienced", "Experienced, 5+ years", 5),
             ("Internship", "Conversion-type Intern", "Internship, 6 months — conversion to permanent after evaluation", None)]
KR_SCHEDULE = {"it": ["Mon–Fri 10:00–19:00, flexible hours (core 11:00–16:00)", "Mon–Fri, selective working hours", "Hybrid: 2 days work-from-home per week"],
               "mfg": ["3-shift rotation (4 crews)", "2-shift (day / night)", "Mon–Fri 08:30–17:30 (day shift)"],
               "build": ["Mon–Sat site schedule, 52-hour week compliant", "Mon–Fri 08:00–17:00, site-based"],
               "power": ["Mon–Fri 09:00–18:00, site visits required"], "health": ["3-shift rotation (Day / Evening / Night)", "Mon–Fri 08:30–17:30"],
               "biz": ["Mon–Fri 09:00–18:00", "Mon–Fri 09:00–18:00, flexible start (08:00–10:00)"]}
KR_BENEFITS = ["4 major social insurances", "Retirement pension (DC)", "Refresh leave on top of annual leave", "Self-development allowance",
               "Lunch and dinner provided", "Commuter shuttle bus", "Company dormitory", "Holiday bonuses (Seollal, Chuseok)", "Annual health check-up",
               "Housing loan support", "Children's tuition support", "Long-service awards"]
KR_PROCESS = ["Document screening → Online aptitude test → Job interview → Executive interview → Health check → Offer",
              "Document screening → Coding test → Technical interview → Culture-fit interview → Offer",
              "Document screening → Assignment → Job interview → Salary negotiation → Offer",
              "Document screening → Interview → Reference check → Offer"]
KR_OTHER = ["3-month probation period at 100% pay", "Male applicants: military service completed or exempt", "Overseas travel must be possible",
            "Veterans and persons with disabilities are given preference under the relevant laws", "Résumé and self-introduction letter in free format"]

# role: (title, sector, about, duties, required, preferred, education)
KR_ROLES = [
    ("Backend Developer (Python)", "it", "Build the order and payment APIs of a commerce platform used by millions in Korea.",
     ["Develop REST APIs with Django or FastAPI", "Design PostgreSQL schemas and tune queries", "Operate AWS infrastructure and automate deployments", "Write tests and review code"],
     ["Python development experience", "Experience with Django or FastAPI", "Understanding of SQL and database design", "Collaboration with Git"],
     ["AWS and Docker experience", "Experience with high-traffic services", "Engineer Information Processing certificate", "Good communication skills"],
     "Bachelor's degree in Computer Science or a related field"),
    ("Backend Developer (Java / Spring)", "it", "Develop the core servers of a payment service.",
     ["Develop payment APIs with Spring Boot", "Migrate services to microservices", "Handle incidents and monitoring"],
     ["Java development experience", "Spring Boot experience", "MySQL or PostgreSQL experience", "REST API design"],
     ["Kafka experience", "Kubernetes operations", "Habit of writing tests", "Fintech domain experience"], "Bachelor's degree in Computer Science or related field"),
    ("Frontend Developer", "it", "Build the web views and admin pages people use every day.",
     ["Develop web services with React", "Implement UI together with designers", "Optimise web performance"],
     ["Strong JavaScript and TypeScript", "React development experience", "HTML/CSS", "Git"],
     ["Next.js experience", "Figma", "Test automation"], "Any degree (portfolio required)"),
    ("Data Analyst", "it", "Turn service data into growth decisions.",
     ["Build KPI dashboards", "Design and analyse A/B tests", "Report data-driven improvement ideas"],
     ["Proficient in SQL for data extraction", "Data analysis with Python or R", "Knowledge of statistics", "Good communication skills"],
     ["Tableau or Power BI", "ADsP or SQLD certificate", "Machine learning modelling", "GA4"], "Bachelor's degree in Statistics, Industrial Engineering, Computer Science or related"),
    ("Data Engineer", "it", "Build and run the company-wide data platform.",
     ["Build batch and streaming data pipelines", "Model the data warehouse", "Operate Airflow workflows"],
     ["Strong Python and SQL", "Experience building data pipelines", "Spark experience", "Cloud experience (AWS or GCP)"],
     ["Kafka", "dbt", "Big Data Analysis Engineer certificate"], "Bachelor's degree in Computer Science or related"),
    ("Machine Learning Engineer", "it", "Develop and serve recommendation and search models.",
     ["Develop and improve recommendation models", "Serve and monitor models", "Design experiments"],
     ["Strong Python", "Understanding of machine learning and deep learning", "PyTorch or TensorFlow", "Docker"],
     ["NLP project experience", "MLOps", "Master's degree", "Paper implementation experience"], "Bachelor's degree in Computer Science, Industrial Engineering or Statistics"),
    ("Mechanical Design Engineer", "mfg", "Design mechanical parts for automotive components supplied to Korean OEMs.",
     ["3D modelling of new parts", "Prepare and manage 2D drawings", "Support prototype builds and tests", "Technical support for suppliers"],
     ["Bachelor's degree in Mechanical Engineering", "SolidWorks or CATIA", "Reading engineering drawings and GD&T", "Understanding of injection or press moulds"],
     ["General Machinery Engineer certificate", "ANSYS structural analysis", "OPIc IM2 or higher", "Automotive parts industry experience"], "Bachelor's degree in Mechanical Engineering"),
    ("Quality Control Engineer", "mfg", "Own incoming, in-process and outgoing quality for automotive electronics.",
     ["Manage incoming and outgoing inspection", "Handle customer claims with 8D reports", "Prepare process FMEA and control plans", "Support IATF 16949 audits"],
     ["Quality control experience", "Root cause analysis of defects", "Excel", "Attention to detail"],
     ["Quality Management Engineer certificate", "Six Sigma belt", "SPC", "TOEIC 750 or higher"], "Bachelor's degree in an engineering discipline"),
    ("Production Engineer", "mfg", "Improve the cell production line of a secondary-battery plant.",
     ["Set up production equipment and improve processes", "Plan production and track output", "Plan preventive maintenance", "Site safety management"],
     ["Production planning or process improvement experience", "Equipment maintenance experience", "AutoCAD", "Able to work rotating shifts"],
     ["Industrial Safety Engineer certificate", "PLC programming", "Lean manufacturing activities", "Battery industry experience"], "Bachelor's degree in Mechanical, Chemical or Industrial Engineering"),
    ("Semiconductor Process Engineer", "mfg", "Own etch and deposition processes in a memory fab.",
     ["Optimise etch and deposition recipes", "Analyse and improve yield", "Root-cause equipment issues", "Statistical analysis of process data"],
     ["Bachelor's degree in Electronics, Materials or Chemical Engineering", "Understanding of semiconductor processes", "Statistical analysis", "Able to work rotating shifts"],
     ["Master's degree", "SPC", "Python for data analysis", "TOEIC 800 or higher"], "Bachelor's degree in a related major"),
    ("Electrical Design Engineer", "power", "Design electrical systems for solar plants and factories.",
     ["Design substations and single line diagrams", "Cable sizing and load calculation", "Electrical design of solar plants", "Support commissioning"],
     ["Bachelor's degree in Electrical Engineering", "Electrical design experience", "AutoCAD", "Electrical Engineer license"],
     ["ETAP", "Solar PV design", "Site commissioning experience"], "Bachelor's degree in Electrical Engineering"),
    ("Embedded Software Engineer", "mfg", "Develop firmware for automotive controllers.",
     ["Develop MCU firmware", "Verify and debug circuits", "Develop CAN communication drivers"],
     ["Strong C programming", "Embedded development (e.g. STM32)", "RTOS", "Reading schematics"],
     ["Oscilloscope debugging", "PCB design", "Python scripting"], "Bachelor's degree in Electronics or Computer Engineering"),
    ("Construction Site Manager", "build", "Manage construction and site administration for a new apartment complex.",
     ["Construction and schedule management on site", "Quantity take-off and progress billing", "Subcontractor management", "Site safety management"],
     ["Degree in Architectural or Civil Engineering", "Site management experience", "AutoCAD", "Reading drawings"],
     ["Architectural Engineer or Civil Engineer license", "Quantity estimation experience", "Driving licence"], "Associate degree or higher in Architecture or Civil Engineering"),
    ("Staff Nurse (Ward / ICU)", "health", "Provide safe, patient-centred nursing care at a general hospital.",
     ["Ward patient care and medication administration", "Measure and record vital signs", "Electronic medical records", "Patient and family education"],
     ["Korean nursing license (RN)", "Nursing degree", "BLS certification", "Able to work 3 shifts", "Korean Proficiency (TOPIK level 5 or higher)"],
     ["ICU experience", "ACLS", "English or Chinese (international clinic)"], "Bachelor's or associate degree in Nursing"),
    ("Clinical Research Coordinator", "health", "Support clinical trials for pharmaceutical sponsors.",
     ["Screen participants and obtain informed consent", "Complete case report forms", "Report adverse events"],
     ["Degree in nursing, pharmacy or health sciences", "Understanding of ICH-GCP", "Attention to detail"],
     ["Clinical trial experience", "Nursing license", "Reading English documents"], "Bachelor's degree in a health-related major"),
    ("Accountant", "biz", "Handle accounting from vouchers to closing.",
     ["Process vouchers and manage evidence", "Monthly closing and financial statements", "VAT and withholding tax filing", "Support external audits"],
     ["Accounting experience", "Douzone ERP", "Strong Excel", "Degree in Business Administration or Accounting"],
     ["Computerized Accounting certificate", "SAP", "Korean Proficiency (business level)"], "Bachelor's degree in business or economics"),
    ("Performance Marketer", "biz", "Grow brand revenue through online advertising on Naver, Kakao and Meta.",
     ["Run search and social ads", "Analyse campaign performance and report", "A/B test landing pages"],
     ["Digital marketing experience", "GA4", "Data analysis in Excel"], ["SQL", "Content planning", "Fashion industry experience"], "Any degree"),
    ("B2B Sales Manager", "biz", "Supply food ingredients to Korean manufacturers.",
     ["Find new clients and manage accounts", "Quote and negotiate contracts", "Manage sales targets", "Keep CRM records"],
     ["B2B sales experience", "Negotiation skills", "Excel and PowerPoint", "Driving licence", "Korean Proficiency (business level)"],
     ["Overseas sales experience", "English", "Food industry experience"], "Bachelor's degree (any major)"),
    ("Overseas Sales Specialist (English / Japanese)", "biz", "Find overseas buyers and manage exports from Korea.",
     ["Find and manage overseas buyers", "Prepare export documents and customs clearance", "Attend overseas trade fairs"],
     ["Fluent business English", "Overseas sales or trade experience", "Excel"],
     ["Japanese (JLPT N2 or higher)", "International trade certificate", "Manufacturing experience"], "Bachelor's degree"),
    ("HR Generalist", "biz", "Run HR from recruitment to payroll.",
     ["Post jobs and run interviews", "Payroll and 4 major insurances", "Attendance and labour relations", "Run in-house training"],
     ["HR operations experience", "Strong Excel", "Good communication skills", "Korean Proficiency (business level)"],
     ["Certified labour attorney or related certificate", "HRMS", "Employer branding"], "Bachelor's degree"),
    ("SCM & Procurement Specialist", "biz", "Buy raw materials and manage inventory.",
     ["Order raw materials and manage suppliers", "Inventory management and demand forecasting", "Cost reduction"],
     ["Procurement experience", "SAP or another ERP", "Strong Excel", "Negotiation skills"],
     ["Logistics management", "English", "Supply chain projects"], "Bachelor's degree"),
    ("UX/UI Designer", "it", "Design the user experience of a fintech app.",
     ["Design app screens", "Maintain the design system", "Run usability tests"],
     ["Strong Figma", "UX design experience", "Portfolio required"], ["Interactive prototyping", "HTML/CSS", "Fintech service experience"], "Any degree"),
    ("Product Manager", "it", "Plan new features for a mobility service.",
     ["Service planning and requirements definition", "Coordinate with engineers and designers", "Analyse data after launch"],
     ["Product management experience", "Requirements gathering and wireframes", "SQL for checking data"],
     ["Agile", "Figma", "Mobility industry experience"], "Bachelor's degree"),
    ("Global Marketing Specialist", "biz", "Grow a K-beauty brand in English-speaking markets.",
     ["Plan global social media campaigns", "Work with overseas distributors", "Report campaign performance"],
     ["Native or fluent English", "Digital marketing experience", "Social media marketing", "Korean Proficiency (TOPIK level 4 or higher)"],
     ["Google Analytics", "Content writing", "Excel"], "Bachelor's degree in marketing or a related field"),
]

def kr_salary(level):
    if level == "Internship": return f"KRW {kr.choice([2.0, 2.2, 2.5])} million / month"
    if kr.random() < 0.25: return kr.choice(["Per company policy", "Negotiable after interview"])
    lo = {"Entry level": 32, "Associate": 40, "Mid-Senior level": 55}[level] + kr.choice([0, 2, 4, 6])
    return f"KRW {lo}–{lo + kr.choice([6, 8, 10, 15])} million / year"

n_kr = 1
for title, sector, about, duties, req, pref, edu in KR_ROLES:
    for level, word, exp_text, years in kr.sample(KR_LEVELS, 3):
        comp = kr.choice(KR_COMPANIES[sector]); loc = kr.choice(KR_LOC[sector]) + ", South Korea"
        t = f"{title} ({word})"
        emp = "Internship" if level == "Internship" else ("Contract" if kr.random() < .12 else "Full-time")
        emp_text = {"Internship": "Conversion-type internship (6 months)", "Contract": "Contract, 1 year — conversion to permanent possible",
                    "Full-time": "Permanent, full-time"}[emp]
        schedule = kr.choice(KR_SCHEDULE[sector])
        lines = ["About the company", f"{comp[0]} is a fictional {comp[1].lower()} company in {loc.split(',')[-2].strip()} used for this sample posting.", "",
                 "What you'll do", about] + [f"• {d}" for d in kr.sample(duties, min(len(duties), kr.randint(3, 4)))] + [""]
        lines += ["Requirements"]
        if years: lines.append(f"• {years}+ years of relevant experience")
        lines += [f"• {r}" for r in kr.sample(req, len(req))] + ([f"• {edu}"] if edu not in req else [])
        lines += ["", "Preferred qualifications"] + [f"• {p}" for p in kr.sample(pref, min(len(pref), kr.randint(2, 4)))]
        lines += ["", "Working conditions", f"• Employment type: {emp_text}", f"• Working hours: {schedule}", f"• Location: {loc}"]
        lines += [f"• {o}" for o in kr.sample(KR_OTHER, 2)]
        lines += ["", "Benefits"] + [f"• {b}" for b in kr.sample(KR_BENEFITS, 4)]
        lines += ["", "Hiring process", kr.choice(KR_PROCESS)]
        jobs.append({"job_id": f"KR-{n_kr:04d}", "title": t, "company": comp[0], "location": loc, "country": "South Korea",
                     "workplace_type": "Hybrid" if "work-from-home" in schedule else "On-site", "employment_type": emp, "work_schedule": schedule,
                     "seniority": level, "experience": exp_text, "education": edu, "industry": comp[1], "salary": kr_salary(level),
                     "deadline": kr.choice(["Rolling", f"D-{kr.randint(3, 28)}", "Until filled"]), "posted_days_ago": kr.randint(0, 29),
                     "applicants": kr.randint(5, 260), "source_url": "", "source_type": "sample_dataset", "description": "\n".join(lines)})
        n_kr += 1

# country for every posting (job-board filter)
for j in jobs:
    if "country" not in j:
        loc = j.get("location", "")
        j["country"] = ("South Korea" if ("Korea" in loc or "Seoul" in loc or "Daejeon" in loc) else "India" if "India" in loc
                        else "Singapore" if "Singapore" in loc else "Remote / APAC" if "Remote" in loc else "Other")

# RAVEN is Korea-only: keep South Korean postings and drop the placeholder example.com links
jobs = [j for j in jobs if j["country"] == "South Korea"]
for j in jobs:
    if "example.com" in j.get("source_url", ""): j["source_url"] = ""

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(jobs, f, indent=1, ensure_ascii=False)
print(f"wrote {len(jobs)} postings -> {OUT}")
