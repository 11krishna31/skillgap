"""Builds seed_data/skills.json (the controlled skill taxonomy).

Each skill has:
  aliases  - words/phrases that count as a mention. Prefix "cs:" for a case-sensitive alias
             (e.g. "cs:R", "cs:React") so ordinary words like "react to incidents" are not counted.
  category - Programming, Data, AI/ML, Web, Cloud & DevOps, Database, Tools, Security, Business, Soft Skill
  implies  - more general skills that this skill fully evidences (PostgreSQL -> SQL).
  related  - neighbouring skills that give partial credit only (Power BI <-> Tableau).

Run:  python tools/build_taxonomy.py
"""
import json, os

S = {}
def add(name, category, aliases=(), implies=(), related=(), exclude=()):
    """exclude: phrases that must NOT count as a mention (e.g. "communication systems" is not the soft skill)."""
    S[name] = {"aliases": list(aliases), "category": category, "implies": list(implies), "related": list(related)}
    if exclude: S[name]["exclude"] = list(exclude)

# ---- Programming languages
add("Python", "Programming", ["python", "python3"])
add("R", "Programming", ["cs:R", "r programming", "rstudio", "tidyverse"], related=["Python"])
add("Java", "Programming", ["java", "java 8", "java 11", "java 17"], related=["Kotlin", "C#"])
add("JavaScript", "Programming", ["javascript", "cs:JS", "es6", "ecmascript"], related=["TypeScript"])
add("TypeScript", "Programming", ["typescript", "cs:TS"], implies=["JavaScript"])
add("C++", "Programming", ["c++", "cpp", "modern c++"], related=["C", "Rust"])
add("C", "Programming", ["cs:C", "c programming", "embedded c", "ansi c"], related=["C++"])
add("C#", "Programming", ["c#", "csharp"], related=["Java", ".NET"])
add("Go", "Programming", ["golang", "cs:Go", "go lang"])
add("Rust", "Programming", ["cs:Rust", "rust programming", "rust lang"], related=["C++"])
add("Kotlin", "Programming", ["kotlin"], related=["Java"])
add("Swift", "Programming", ["cs:Swift", "swiftui", "swift programming"])
add("Bash", "Programming", ["bash", "shell scripting", "shell script"], related=["Linux"])
add("Scala", "Programming", ["scala"], related=["Java", "Spark"])

# ---- Data
add("SQL", "Database", ["sql", "sql queries", "t-sql", "pl/sql"])
add("PostgreSQL", "Database", ["postgresql", "postgres"], implies=["SQL"], related=["MySQL"])
add("MySQL", "Database", ["mysql", "mariadb"], implies=["SQL"], related=["PostgreSQL"])
add("SQLite", "Database", ["sqlite"], implies=["SQL"])
add("MongoDB", "Database", ["mongodb", "mongo"], related=["NoSQL"])
add("NoSQL", "Database", ["nosql", "dynamodb", "cassandra"], related=["MongoDB"])
add("Redis", "Database", ["redis"])
add("Elasticsearch", "Database", ["elasticsearch", "opensearch", "elastic search"], related=["NoSQL"])
add("Database Design", "Database", ["database design", "data modeling", "data modelling", "schema design", "database management"],
    related=["SQL"])
add("Data Analysis", "Data", ["data analysis", "data analytics", "exploratory data analysis", "cs:EDA", "analyze data", "analysing data", "analyzing data"])
add("Data Cleaning", "Data", ["data cleaning", "data cleansing", "data wrangling", "data preprocessing", "data preparation"], related=["Pandas", "Data Analysis"])
add("Statistics", "Data", ["statistics", "statistical analysis", "statistical", "hypothesis testing", "regression analysis", "probability"])
add("A/B Testing", "Data", ["a/b testing", "a/b tests", "experimentation", "experiment design"], related=["Statistics"])
add("Pandas", "Data", ["pandas"], implies=["Python"], related=["Data Cleaning"])
add("NumPy", "Data", ["numpy"], implies=["Python"], related=["Pandas"])
add("Excel", "Data", ["cs:Excel", "ms excel", "microsoft excel", "spreadsheets", "spreadsheet", "pivot table", "pivot tables", "vlookup", "xlookup"],
    related=["Google Sheets"])
add("Google Sheets", "Data", ["google sheets"], related=["Excel"])
add("Data Visualization", "Data", ["data visualization", "data visualisation", "visualization", "visualisation", "dashboard", "dashboards", "dashboarding"])
add("Tableau", "Data", ["tableau"], implies=["Data Visualization"], related=["Power BI", "Looker"])
add("Power BI", "Data", ["power bi", "powerbi", "dax"], implies=["Data Visualization"], related=["Tableau", "Looker"])
add("Looker", "Data", ["looker", "looker studio", "google data studio"], implies=["Data Visualization"], related=["Tableau", "Power BI"])
add("Matplotlib", "Data", ["matplotlib", "seaborn", "plotly"], implies=["Data Visualization", "Python"])
add("ETL", "Data", ["etl", "elt", "data pipeline", "data pipelines", "data ingestion"], related=["Airflow", "SQL"])
add("Airflow", "Data", ["cs:Airflow", "apache airflow", "airflow dag", "airflow dags", "dagster"], implies=["ETL"])
add("Spark", "Data", ["apache spark", "pyspark", "cs:Spark", "spark sql"], related=["Hadoop", "Databricks"])
add("Hadoop", "Data", ["hadoop", "hdfs", "hive", "mapreduce"], related=["Spark"])
add("Kafka", "Data", ["kafka", "apache kafka", "event streaming"])
add("dbt", "Data", ["cs:dbt", "data build tool"], implies=["SQL"])
add("Snowflake", "Data", ["snowflake"], related=["BigQuery", "Data Warehousing"], implies=["SQL"])
add("BigQuery", "Data", ["bigquery"], related=["Snowflake", "Data Warehousing"], implies=["SQL", "GCP"])
add("Data Warehousing", "Data", ["data warehouse", "data warehousing", "data lake", "lakehouse", "dimensional modeling"], related=["Snowflake", "BigQuery"])
add("Databricks", "Data", ["databricks"], implies=["Spark"])

# ---- AI / ML
add("Machine Learning", "AI/ML", ["machine learning", "cs:ML", "supervised learning", "unsupervised learning", "predictive modeling", "predictive modelling", "classification models", "regression models"])
add("Deep Learning", "AI/ML", ["deep learning", "neural network", "neural networks", "cs:CNN", "cs:CNNs", "cs:RNN", "cs:LSTM"], implies=["Machine Learning"])
add("Scikit-learn", "AI/ML", ["scikit-learn", "sklearn", "scikit learn"], implies=["Machine Learning", "Python"])
add("PyTorch", "AI/ML", ["pytorch", "torch"], implies=["Deep Learning"], related=["TensorFlow"])
add("TensorFlow", "AI/ML", ["tensorflow", "keras"], implies=["Deep Learning"], related=["PyTorch"])
add("NLP", "AI/ML", ["natural language processing", "cs:NLP", "text processing", "text classification", "named entity recognition", "sentiment analysis"],
    related=["LLMs"])
add("Computer Vision", "AI/ML", ["computer vision", "image processing", "object detection", "image classification", "opencv", "image segmentation"],
    related=["Deep Learning"])
add("LLMs", "AI/ML", ["large language model", "large language models", "cs:LLM", "cs:LLMs", "generative ai", "genai", "gpt", "prompt engineering", "transformers", "hugging face", "huggingface"],
    related=["NLP"])
add("RAG", "AI/ML", ["retrieval augmented generation", "retrieval-augmented generation", "cs:RAG", "vector database", "vector databases", "embeddings", "langchain", "llamaindex"],
    implies=["LLMs"])
add("MLOps", "AI/ML", ["mlops", "mlflow", "model deployment", "model monitoring", "kubeflow", "model serving", "tensorrt", "onnx"], related=["Docker", "Machine Learning"])
add("Feature Engineering", "AI/ML", ["feature engineering", "feature selection"], related=["Machine Learning", "Data Cleaning"])
add("Model Evaluation", "AI/ML", ["model evaluation", "cross-validation", "cross validation", "precision and recall", "evaluation metrics"], related=["Machine Learning", "Statistics"])
add("Time Series", "AI/ML", ["time series", "time-series", "time series forecasting", "forecasting models", "cs:ARIMA"], related=["Statistics", "Machine Learning"])

# ---- Web / software
add("HTML/CSS", "Web", ["html", "html5", "css", "css3", "sass", "tailwind", "tailwind css", "responsive design"])
add("React", "Web", ["cs:React", "react.js", "reactjs", "react native", "next.js", "nextjs"], implies=["JavaScript"], related=["Angular", "Vue"])
add("Angular", "Web", ["angular", "angularjs"], implies=["JavaScript"], related=["React", "Vue"])
add("Vue", "Web", ["vue", "vue.js", "vuejs", "nuxt"], implies=["JavaScript"], related=["React", "Angular"])
add("Node.js", "Web", ["node.js", "nodejs", "cs:Node", "express.js", "expressjs", "nestjs"], implies=["JavaScript"])
add("Django", "Web", ["django", "django rest framework"], implies=["Python"], related=["Flask", "FastAPI"])
add("Flask", "Web", ["flask"], implies=["Python"], related=["Django", "FastAPI"])
add("FastAPI", "Web", ["fastapi"], implies=["Python"], related=["Flask", "Django"])
add("Spring Boot", "Web", ["spring boot", "spring framework", "cs:Spring"], implies=["Java"])
add(".NET", "Web", [".net", "asp.net", ".net core", "dotnet"], related=["C#"])
add("REST APIs", "Web", ["rest api", "rest apis", "restful", "restful api", "restful apis", "api development", "api integration", "web services", "web apis"])
add("GraphQL", "Web", ["graphql"], related=["REST APIs"])
add("Microservices", "Web", ["microservices", "microservice", "service-oriented architecture", "distributed systems"], related=["REST APIs", "Docker"])
add("Streamlit", "Web", ["streamlit", "gradio"], implies=["Python"])
add("Android", "Web", ["android", "android sdk", "jetpack compose"], related=["Kotlin"])
add("iOS", "Web", ["cs:iOS", "xcode", "uikit"], related=["Swift"])
add("Firebase", "Web", ["firebase", "firestore"], related=["NoSQL"])
add("Accessibility", "Web", ["accessibility", "cs:WCAG", "cs:a11y"], related=["HTML/CSS"])
add("Flutter", "Web", ["flutter", "dart"], related=["React"])

# ---- Cloud / DevOps
add("Cloud Computing", "Cloud & DevOps", ["cloud computing", "cloud platform", "cloud platforms", "cloud services", "cloud infrastructure", "cloud-native", "cloud native"])
add("AWS", "Cloud & DevOps", ["aws", "amazon web services", "cs:EC2", "cs:S3", "aws lambda", "sagemaker"], implies=["Cloud Computing"], related=["Azure", "GCP"])
add("Azure", "Cloud & DevOps", ["azure", "microsoft azure"], implies=["Cloud Computing"], related=["AWS", "GCP"])
add("GCP", "Cloud & DevOps", ["gcp", "google cloud", "google cloud platform", "vertex ai"], implies=["Cloud Computing"], related=["AWS", "Azure"])
add("Docker", "Cloud & DevOps", ["docker", "containerization", "containerisation", "dockerfile", "docker-compose", "docker compose"])
add("Kubernetes", "Cloud & DevOps", ["kubernetes", "cs:K8s", "k8s", "helm", "eks", "aks", "gke"], related=["Docker"])
add("CI/CD", "Cloud & DevOps", ["ci/cd", "continuous integration", "continuous delivery", "continuous deployment", "github actions", "jenkins", "gitlab ci", "circleci"])
add("Terraform", "Cloud & DevOps", ["terraform", "infrastructure as code", "cs:IaC", "cloudformation", "pulumi", "ansible"], related=["Cloud Computing"])
add("Linux", "Cloud & DevOps", ["linux", "unix", "ubuntu", "centos", "red hat"], related=["Bash"])
add("Monitoring & Observability", "Cloud & DevOps", ["system monitoring", "infrastructure monitoring", "application monitoring", "monitoring and alerting", "observability", "prometheus", "grafana", "datadog", "new relic", "splunk", "elk stack"])
add("Computer Networking", "Cloud & DevOps", ["computer networking", "computer networks", "network administration", "tcp/ip", "cs:DNS", "load balancing", "load balancers", "vpn", "firewalls", "firewall", "routing and switching", "cs:CCNA", "lan/wan"])

# ---- Tools / practices
add("Git", "Tools", ["git", "github", "gitlab", "bitbucket", "version control"])
add("Agile", "Tools", ["agile", "scrum", "kanban", "sprint planning"])
add("Jira", "Tools", ["jira", "confluence"], related=["Agile"])
add("Software Testing", "Tools", ["unit testing", "unit tests", "test automation", "automated testing", "integration testing", "pytest", "junit", "jest", "tdd", "test-driven development"])
add("Selenium", "Tools", ["selenium", "cypress", "playwright", "appium"], implies=["Software Testing"])
add("Data Structures & Algorithms", "Tools", ["data structures", "algorithms", "cs:DSA", "data structures and algorithms"])
add("Object-Oriented Programming", "Tools", ["object-oriented programming", "object oriented programming", "cs:OOP", "object-oriented design", "design patterns"])
add("Concurrency", "Tools", ["multithreading", "multi-threading", "concurrency", "concurrent programming", "parallel programming"])
add("System Design", "Tools", ["system design", "software architecture", "scalable systems", "high availability"], related=["Microservices"])
add("Figma", "Tools", ["figma", "adobe xd", "wireframing", "wireframes", "ui prototyping", "interactive prototyping", "interactive prototypes"], related=["UX Design"])
add("UX Design", "Tools", ["ux design", "user experience", "ui/ux", "ux research", "user research", "usability testing", "interaction design"], related=["Figma"])

# ---- Security
add("Cybersecurity", "Security", ["cybersecurity", "cyber security", "information security", "infosec", "security operations", "cs:SOC", "incident response", "incident triage"])
add("Network Security", "Security", ["network security", "intrusion detection", "ids/ips", "siem", "threat detection"], implies=["Cybersecurity"], related=["Computer Networking"])
add("Penetration Testing", "Security", ["penetration testing", "pen testing", "ethical hacking", "vulnerability assessment", "burp suite", "metasploit", "owasp"],
    implies=["Cybersecurity"])
add("IAM", "Security", ["identity and access management", "cs:IAM", "oauth", "single sign-on", "cs:SSO", "active directory"], related=["Cybersecurity"])

# ---- Business / product
add("Business Analysis", "Business", ["business analysis", "requirements gathering", "business requirements", "process mapping", "gap analysis", "user stories"])
add("Product Management", "Business", ["product management", "product roadmap", "roadmap", "product strategy", "prioritization", "product requirements"],
    related=["Business Analysis"])
add("Project Management", "Business", ["project management", "project planning", "pmp", "stakeholder management", "timeline management"],
    related=["Agile"])
add("Financial Analysis", "Business", ["financial analysis", "financial modeling", "financial modelling", "budgeting", "variance analysis", "financial planning"],
    related=["Excel"])
add("Digital Marketing", "Business", ["digital marketing", "cs:SEO", "cs:SEM", "cs:PPC", "pay-per-click", "google ads", "email marketing", "google analytics", "content marketing", "campaign analytics"])
add("Product Analytics", "Business", ["product analytics", "amplitude", "mixpanel", "funnel analysis", "retention analysis", "funnels and retention"],
    related=["Data Analysis", "A/B Testing"])
add("CRM", "Business", ["crm", "salesforce", "hubspot"])

# ---- Education (matched against the Education section of the profile)
add("Bachelor's Degree", "Education", ["bachelor's degree", "bachelors degree", "bachelor’s degree", "bachelor of", "cs:B.Tech", "cs:B.E.", "cs:B.Sc.",
    "cs:B.Sc", "cs:BSc", "cs:B.S.", "cs:BS in", "undergraduate degree", "any graduate", "graduate degree in", "cs:B.Com", "cs:BCom", "cs:BBA",
    "cs:BCA", "cs:B.Pharm", "cs:B.Arch", "cs:B.Ed", "cs:BTech", "bachelor in", "graduation in", "graduate in"], related=[])

# ===================== Engineering (non-software) =====================
# ---- Degrees / disciplines (matched against Education)
add("Master's Degree", "Education", ["master's degree", "masters degree", "master’s degree", "master of", "cs:M.Tech", "cs:M.E.", "cs:M.Sc", "cs:MSc",
    "cs:M.S.", "postgraduate degree", "post-graduate degree", "cs:M.Com", "cs:MCA"], implies=["Bachelor's Degree"])
add("MBA", "Education", ["cs:MBA", "cs:PGDM", "master of business administration"], implies=["Master's Degree"])
add("Diploma", "Education", ["diploma in", "polytechnic diploma", "cs:ITI", "diploma engineering"], related=["Bachelor's Degree"])
for disc, extra, rel in [
    ("Mechanical Engineering", ["mechanical engg", "b.tech mechanical", "b.e. mechanical", "be mechanical", "btech mechanical"], ["Automobile Engineering", "Production Engineering", "Aerospace Engineering", "Mechatronics Engineering"]),
    ("Civil Engineering", ["civil engg", "b.tech civil", "b.e. civil", "be civil", "btech civil"], ["Structural Engineering"]),
    ("Structural Engineering", ["m.tech structural", "structural engineering degree"], ["Civil Engineering"]),
    ("Electrical Engineering", ["electrical and electronics engineering", "cs:EEE", "electrical engg", "b.tech electrical", "b.e. electrical"], ["Electronics Engineering"]),
    ("Electronics Engineering", ["electronics and communication engineering", "electronics & communication engineering", "cs:ECE", "electronics and telecommunication",
                                 "cs:EXTC", "electronics engg", "electronics and instrumentation"], ["Electrical Engineering", "Computer Science"]),
    ("Chemical Engineering", ["chemical engg", "b.tech chemical", "b.e. chemical"], ["Petroleum Engineering"]),
    ("Petroleum Engineering", ["petroleum engg"], ["Chemical Engineering"]),
    ("Automobile Engineering", ["automotive engineering", "automobile engg"], ["Mechanical Engineering"]),
    ("Production Engineering", ["industrial engineering", "manufacturing engineering", "industrial and production engineering"], ["Mechanical Engineering"]),
    ("Aerospace Engineering", ["aeronautical engineering", "aerospace engg"], ["Mechanical Engineering"]),
    ("Mechatronics Engineering", ["mechatronics engineering"], ["Mechanical Engineering", "Electronics Engineering"]),
    ("Biomedical Engineering", ["biomedical engg", "bioengineering"], ["Electronics Engineering"]),
    ("Biotechnology", ["biotechnology", "biotech degree"], ["Biomedical Engineering"]),
    ("Computer Science", ["computer science and engineering", "cs:CSE", "information technology degree", "computer engineering"], ["Electronics Engineering"]),
]:
    add(disc, "Discipline", [disc.lower()] + extra, related=rel)
add("Commerce Degree", "Discipline", ["cs:B.Com", "bachelor of commerce", "commerce graduate", "cs:M.Com"], related=["Bachelor's Degree"])
add("Nursing Degree", "Discipline", ["b.sc nursing", "bsc nursing", "cs:GNM", "general nursing and midwifery", "cs:ANM", "bachelor of nursing"], related=["Bachelor's Degree"])
add("Pharmacy Degree", "Discipline", ["cs:B.Pharm", "cs:M.Pharm", "cs:D.Pharm", "bachelor of pharmacy", "pharm.d"], related=["Bachelor's Degree"])

# ---- Professional certifications / licences
add("Chartered Accountant", "Finance & Accounting", ["chartered accountant", "ca inter", "ca final", "ca intermediate", "cs:ACA", "cs:FCA"], implies=["Accounting"])
add("CPA", "Finance & Accounting", ["cs:CPA", "certified public accountant"], implies=["Accounting"])
add("CFA", "Finance & Accounting", ["cs:CFA", "chartered financial analyst"], implies=["Investment Analysis"])
add("Nursing Licence", "Healthcare", ["nursing license", "korean nursing license", "registered nurse", "cs:RN", "nursing council registration", "nursing license", "nursing licence"], implies=["Nursing"])
add("Driving Licence", "General", ["driving licence", "driving license", "two-wheeler licence", "two wheeler license", "valid licence to drive", "own vehicle"])

# ---- Mechanical / design
add("CAD", "Engineering Tools", ["computer-aided design", "computer aided design", "3d modeling", "3d modelling", "2d drafting", "cad drafting", "cad modelling", "cad modeling", "cs:CAD"])
add("AutoCAD", "Engineering Tools", ["autocad", "auto cad", "autocad electrical", "autocad civil 3d", "civil 3d"], implies=["CAD"], related=["SolidWorks"])
add("SolidWorks", "Engineering Tools", ["solidworks", "solid works"], implies=["CAD"], related=["CATIA", "Creo", "Siemens NX", "Fusion 360", "AutoCAD"])
add("CATIA", "Engineering Tools", ["catia", "catia v5", "3dexperience"], implies=["CAD"], related=["SolidWorks", "Creo", "Siemens NX"])
add("Creo", "Engineering Tools", ["creo", "pro/e", "pro engineer", "pro-engineer", "ptc creo"], implies=["CAD"], related=["SolidWorks", "CATIA", "Siemens NX"])
add("Siemens NX", "Engineering Tools", ["siemens nx", "unigraphics", "cs:NX CAD", "nx cad"], implies=["CAD"], related=["SolidWorks", "CATIA", "Creo"])
add("Fusion 360", "Engineering Tools", ["fusion 360", "autodesk fusion", "autodesk inventor"], implies=["CAD"], related=["SolidWorks"])
add("Engineering Drawings", "Mechanical", ["engineering drawings", "engineering drawing", "technical drawings", "blueprint reading", "blueprints", "drawing interpretation",
    "read drawings", "reading drawings", "shop drawings", "fabrication drawings", "structural drawings", "architectural drawings", "2d drawings", "detail drawings", "drawing preparation"], related=["GD&T", "CAD"])
add("GD&T", "Mechanical", ["gd&t", "geometric dimensioning and tolerancing", "geometric dimensioning", "tolerance stack-up", "tolerance stack up", "tolerance analysis"],
    related=["Engineering Drawings"])
add("FEA", "Mechanical", ["finite element analysis", "cs:FEA", "finite element method", "cs:FEM", "abaqus", "hypermesh", "nastran", "stress analysis"], related=["ANSYS"])
add("ANSYS", "Engineering Tools", ["ansys", "ansys workbench", "ansys mechanical", "ansys fluent"], related=["FEA", "CFD"])
add("CFD", "Mechanical", ["computational fluid dynamics", "cs:CFD", "openfoam", "star-ccm+"], related=["ANSYS", "Fluid Mechanics"])
add("MATLAB", "Engineering Tools", ["matlab", "simulink"], related=["Python"])
add("Thermodynamics", "Mechanical", ["thermodynamics", "heat transfer", "thermal analysis", "thermal engineering", "thermal management"], related=["Fluid Mechanics", "HVAC"])
add("Fluid Mechanics", "Mechanical", ["fluid mechanics", "fluid dynamics", "hydraulics", "pneumatics", "hydraulic systems", "pneumatic systems"], related=["CFD"])
add("HVAC", "Mechanical", ["cs:HVAC", "heating, ventilation", "air conditioning", "refrigeration", "chillers", "heat load calculation", "duct design", "hap software"],
    related=["Thermodynamics"])
add("Machine Design", "Mechanical", ["machine design", "mechanical design", "design of machine elements", "product development", "design calculations", "mechanism design"],
    related=["CAD", "FEA"])
add("Manufacturing Processes", "Manufacturing", ["moulds", "molds", "press moulds", "press molds", "mould design", "mold design", "injection moulds", "injection molds", "manufacturing processes", "machining", "casting", "welding", "sheet metal", "injection molding", "injection moulding",
    "forging", "fabrication", "press tools", "tool and die", "jigs and fixtures"], related=["CNC"])
add("CNC", "Manufacturing", ["cs:CNC", "cnc programming", "cnc machining", "g-code", "cs:VMC", "mastercam", "cs:CAM", "cad/cam", "lathe"], implies=["Manufacturing Processes"])
add("DFM/DFA", "Mechanical", ["design for manufacturing", "design for manufacturability", "design for assembly", "cs:DFM", "cs:DFA", "cs:DFMA"], related=["Machine Design", "Manufacturing Processes"])
add("PLM", "Engineering Tools", ["cs:PLM", "product lifecycle management", "teamcenter", "windchill", "enovia"], related=["CAD"])
add("3D Printing", "Manufacturing", ["3d printing", "additive manufacturing", "rapid prototyping"], related=["CAD"])
add("Robotics", "Mechanical", ["robotics", "cs:ROS", "robot operating system", "robotic arm", "robotic arms", "industrial robots", "kinematics"], related=["Embedded Systems", "PLC"])
add("Automotive Systems", "Mechanical", ["powertrain", "ic engines", "internal combustion engines", "vehicle dynamics", "ev powertrain", "electric vehicles", "battery management system",
    "cs:BMS", "chassis design", "automotive systems"], related=["Mechanical Engineering"])
add("Aerodynamics", "Mechanical", ["aerodynamics", "aircraft structures", "propulsion", "flight mechanics", "avionics"], related=["CFD"])

# ---- Manufacturing / quality / safety
add("Lean Manufacturing", "Manufacturing", ["lean manufacturing", "cs:Lean", "kaizen", "cs:5S", "value stream mapping", "cs:VSM", "poka-yoke", "poka yoke", "cs:SMED", "continuous improvement"],
    related=["Six Sigma"])
add("Six Sigma", "Manufacturing", ["six sigma", "cs:DMAIC", "green belt", "black belt", "yellow belt"], related=["Lean Manufacturing", "Statistics"])
add("Quality Control", "Manufacturing", ["quality control", "quality inspection", "incoming inspection", "final inspection", "cs:QC", "quality assurance", "cs:QA/QC", "qa/qc",
    "quality management system", "cs:QMS", "first article inspection", "cs:PPAP", "cs:APQP"], related=["ISO Standards", "SPC"])
add("ISO Standards", "Manufacturing", ["iso 9001", "iso 14001", "iso 45001", "iatf 16949", "iso 13485", "iso standards", "iso certification", "as9100"], related=["Quality Control"])
add("Root Cause Analysis", "Manufacturing", ["root cause analysis", "cs:RCA", "cs:8D", "fishbone", "5 why", "5 whys", "ishikawa", "cs:CAPA", "corrective and preventive action"],
    related=["Quality Control", "FMEA"])
add("FMEA", "Manufacturing", ["cs:FMEA", "cs:PFMEA", "cs:DFMEA", "failure mode and effects analysis", "failure modes and effects analysis"], related=["Root Cause Analysis"])
add("SPC", "Manufacturing", ["statistical process control", "cs:SPC", "control charts", "process capability", "cs:Cpk", "cs:MSA", "measurement system analysis", "gauge r&r"],
    related=["Statistics", "Quality Control"])
add("Production Planning", "Manufacturing", ["production planning", "production planning and control", "capacity planning", "cs:MRP", "shop floor management",
    "production scheduling", "shift management", "line balancing"], related=["Inventory Management"])
add("Maintenance Engineering", "Manufacturing", ["preventive maintenance", "predictive maintenance", "breakdown maintenance", "total productive maintenance",
    "maintenance planning", "condition monitoring", "cs:CMMS", "reliability engineering"], related=["Root Cause Analysis"])
add("Health & Safety", "Manufacturing", ["cs:HSE", "cs:EHS", "occupational health and safety", "health and safety", "safety compliance", "cs:OSHA", "cs:NEBOSH", "hazard identification",
    "cs:HIRA", "job safety analysis", "permit to work", "safety audits", "safety audit"], related=["Regulatory Compliance"])

# ---- Automation / electrical
add("PLC", "Electrical", ["cs:PLC", "plc programming", "ladder logic", "siemens s7", "allen-bradley", "allen bradley", "tia portal", "rslogix", "industrial automation"],
    related=["SCADA", "Robotics"])
add("SCADA", "Electrical", ["cs:SCADA", "cs:HMI", "cs:DCS", "distributed control system", "wincc", "ignition scada"], related=["PLC"])
add("Circuit Design", "Electronics", ["circuit design", "circuit analysis", "analog circuits", "digital circuits", "analog design", "schematic design", "schematics",
    "spice simulation", "ltspice", "multisim"], related=["PCB Design"])
add("Power Systems", "Electrical", ["power systems", "power system", "power distribution", "transmission and distribution", "cs:T&D", "substation", "substations", "switchgear",
    "load flow", "protection relays", "relay coordination", "short circuit analysis", "high voltage", "cs:HT/LT", "ht/lt"], related=["Electrical Design", "ETAP"])
add("Electrical Design", "Electrical", ["electrical design", "panel design", "cable sizing", "earthing", "lighting design", "single line diagram", "single-line diagram",
    "cs:SLD", "electrical layouts", "load calculation", "dialux"], related=["Power Systems", "AutoCAD"])
add("ETAP", "Engineering Tools", ["cs:ETAP", "etap software", "powerworld", "pscad", "digsilent"], implies=["Power Systems"])
add("Electrical Machines", "Electrical", ["electrical machines", "electric machines", "electric motors", "induction motors", "power transformers", "distribution transformers", "transformer testing", "diesel generators", "dg sets", "alternators", "motor control",
    "variable frequency drives", "cs:VFD", "cs:VFDs", "motor drives"], related=["Power Electronics"])
add("Power Electronics", "Electrical", ["power electronics", "solar inverters", "inverter design", "cs:SMPS", "dc-dc converters", "motor drives design"], related=["Electrical Machines", "Circuit Design"])
add("Renewable Energy", "Electrical", ["renewable energy", "solar pv", "solar energy", "solar power", "photovoltaic", "wind energy", "wind turbines", "pvsyst", "energy storage"],
    related=["Power Systems"])
add("Testing & Commissioning", "Electrical", ["testing and commissioning", "commissioning", "megger", "insulation resistance test", "pre-commissioning", "site acceptance test",
    "cs:FAT", "factory acceptance test"], related=["Electrical Design"])
add("Instrumentation", "Electrical", ["instrumentation", "control valves", "calibration", "transmitters", "process control", "pid tuning", "pid controllers", "field instruments",
    "loop checking"], related=["PLC", "SCADA"])

# ---- Electronics
add("Embedded Systems", "Electronics", ["embedded systems", "embedded software", "microcontrollers", "microcontroller", "arduino", "raspberry pi", "stm32", "arm cortex",
    "firmware", "cs:RTOS", "freertos", "bare-metal"], related=["C", "Circuit Design", "IoT"])
add("PCB Design", "Electronics", ["pcb design", "pcb layout", "altium", "altium designer", "kicad", "orcad", "eagle pcb", "cs:PCB"], related=["Circuit Design"])
add("VLSI", "Electronics", ["cs:VLSI", "cs:ASIC", "rtl design", "physical design", "logic synthesis", "static timing analysis", "cs:STA", "design verification",
    "cs:UVM", "cadence", "synopsys"], related=["Verilog", "FPGA"])
add("Verilog", "Electronics", ["verilog", "systemverilog", "system verilog", "cs:VHDL", "vhdl"], related=["VLSI", "FPGA"])
add("FPGA", "Electronics", ["cs:FPGA", "xilinx", "vivado", "quartus", "intel fpga"], related=["Verilog", "VLSI"])
add("Signal Processing", "Electronics", ["signal processing", "digital signal processing", "cs:DSP", "filter design", "fourier analysis"], related=["MATLAB"])
add("RF & Communication Systems", "Electronics", ["rf design", "cs:RF", "antenna design", "wireless communication", "communication systems", "communication system", "cs:5G", "cs:LTE", "microwave engineering",
    "telecommunication", "telecom networks"], related=["Signal Processing"])
add("Lab Test Equipment", "Electronics", ["oscilloscope", "oscilloscopes", "multimeter", "spectrum analyzer", "logic analyzer", "function generator", "soldering"],
    related=["Circuit Design"])
add("IoT", "Electronics", ["cs:IoT", "internet of things", "cs:MQTT", "iot devices", "sensor integration"], related=["Embedded Systems"])

# ---- Civil / construction
add("Structural Design", "Civil & Construction", ["structural design", "structural analysis", "rcc design", "steel design", "reinforced concrete", "steel structures",
    "concrete design", "design of rcc", "seismic design"], related=["STAAD Pro", "ETABS"])
add("STAAD Pro", "Engineering Tools", ["staad pro", "staad.pro", "cs:STAAD"], implies=["Structural Design"], related=["ETABS"])
add("ETABS", "Engineering Tools", ["cs:ETABS", "etabs", "sap2000", "cs:SAFE", "tekla", "tekla structures"], implies=["Structural Design"], related=["STAAD Pro"])
add("BIM", "Civil & Construction", ["cs:BIM", "building information modeling", "building information modelling", "revit", "navisworks", "autodesk revit"], related=["AutoCAD"])
add("Surveying", "Civil & Construction", ["surveying", "total station", "land survey", "levelling", "leveling", "topographic survey", "gps survey", "auto level", "dgps"])
add("Quantity Estimation", "Civil & Construction", ["quantity estimation", "estimation and costing", "bill of quantities", "cs:BOQ", "boq", "quantity surveying", "rate analysis",
    "cost estimation", "quantity take-off", "bar bending schedule", "cs:BBS"], related=["Construction Management"])
add("Construction Management", "Civil & Construction", ["construction management", "site supervision", "site execution", "site management", "construction planning",
    "construction site", "contractor management", "subcontractor management", "building construction", "billing of contractors"], related=["Project Scheduling", "Quantity Estimation"])
add("Project Scheduling", "Civil & Construction", ["primavera", "primavera p6", "ms project", "microsoft project", "project scheduling", "critical path method",
    "gantt charts"], related=["Construction Management", "Project Management"])
add("Geotechnical Engineering", "Civil & Construction", ["geotechnical", "soil mechanics", "foundation design", "soil testing", "soil investigation", "pile foundation"],
    related=["Structural Design"])
add("Transportation Engineering", "Civil & Construction", ["highway design", "pavement design", "traffic engineering", "transportation engineering", "road construction",
    "highway engineering"], related=["Surveying"])
add("Water Resources", "Civil & Construction", ["water resources", "hydrology", "irrigation", "water supply", "wastewater treatment", "sewage treatment", "cs:STP", "cs:ETP",
    "drainage design", "plumbing design"], related=["Environmental Engineering"])
add("Building Codes", "Civil & Construction", ["building codes", "is 456", "is 800", "is 1893", "national building code", "cs:NBC", "eurocode", "aci 318", "cs:IS codes",
    "indian standard codes"], related=["Structural Design"])
add("GIS", "Civil & Construction", ["cs:GIS", "arcgis", "qgis", "remote sensing", "geospatial analysis"], related=["Surveying"])
add("Concrete Technology", "Civil & Construction", ["concrete technology", "mix design", "concrete testing", "cube testing", "material testing"], related=["Quality Control"])

# ---- Chemical / process / environment
add("Process Engineering", "Chemical & Process", ["process engineering", "process design", "process optimization", "process optimisation", "unit operations", "mass transfer",
    "heat exchangers", "distillation", "reaction engineering", "mass and energy balance", "material balance"], related=["Process Simulation"])
add("Process Simulation", "Engineering Tools", ["aspen plus", "aspen hysys", "hysys", "process simulation", "chemcad", "dwsim", "cs:Aspen"], related=["Process Engineering"])
add("P&ID", "Chemical & Process", ["p&id", "p&ids", "piping and instrumentation diagram", "process flow diagram", "cs:PFD", "cs:PFDs"], related=["Process Engineering", "Piping Design"])
add("Process Safety", "Chemical & Process", ["cs:HAZOP", "hazop", "process safety", "cs:PSM", "process safety management", "cs:HAZID", "cs:SIL", "cs:LOPA"],
    related=["Health & Safety"])
add("Piping Design", "Chemical & Process", ["piping design", "pipe stress analysis", "caesar ii", "piping layout", "asme b31", "cs:PDMS", "smartplant 3d", "cs:E3D"],
    related=["P&ID"])
add("Laboratory Techniques", "Chemical & Process", ["laboratory techniques", "lab techniques", "cs:HPLC", "gc-ms", "cs:GC", "spectroscopy", "titration", "analytical chemistry",
    "wet chemistry", "uv-vis", "ftir", "sample preparation", "laboratory testing", "lab testing"], related=["Quality Control"])
add("GMP", "Chemical & Process", ["cs:GMP", "cs:cGMP", "good manufacturing practice", "good manufacturing practices", "good documentation practice"], related=["Quality Control", "Regulatory Compliance"])
add("Environmental Engineering", "Chemical & Process", ["environmental impact assessment", "cs:EIA", "environmental compliance", "pollution control", "waste management",
    "air quality", "environmental monitoring", "solid waste management", "environmental engineering"], related=["Water Resources", "Sustainability"])
add("Sustainability", "Chemical & Process", ["sustainability", "cs:ESG", "carbon footprint", "life cycle assessment", "cs:LCA", "energy audit", "energy efficiency"],
    related=["Environmental Engineering", "Renewable Energy"])

# ===================== Healthcare =====================
add("Patient Care", "Healthcare", ["patient care", "patient assessment", "bedside care", "vital signs", "wound care", "wound dressing", "medication administration",
    "iv cannulation", "iv therapy", "patient triage", "emergency triage", "patient monitoring", "catheterization", "infection control"], related=["Nursing"])
add("Nursing", "Healthcare", ["icu experience", "intensive care", "ward nursing", "nursing care", "staff nurse", "nursing procedures", "nursing documentation", "cs:ICU nursing", "critical care nursing", "ward management"],
    related=["Patient Care"])
add("BLS/ACLS", "Healthcare", ["cs:BLS", "cs:ACLS", "cs:PALS", "cs:CPR", "basic life support", "advanced cardiac life support", "first aid"])
add("Clinical Research", "Healthcare", ["clinical research", "clinical trials", "clinical trial", "good clinical practice", "ich-gcp", "ich gcp", "case report forms", "cs:CRF",
    "site monitoring", "informed consent", "clinical data management", "cs:CDM"], related=["Pharmacovigilance"])
add("Pharmacovigilance", "Healthcare", ["pharmacovigilance", "adverse event reporting", "drug safety", "argus safety", "cs:ICSR"], related=["Clinical Research"])
add("Medical Devices", "Healthcare", ["medical devices", "medical device", "biomedical equipment", "medical equipment", "equipment maintenance", "fda 510(k)", "cs:MDR",
    "device validation"], related=["Biomedical Engineering", "ISO Standards"])
add("EHR", "Healthcare", ["cs:EHR", "cs:EMR", "electronic health records", "electronic medical records", "cs:HIS", "hospital information system", "cerner", "cs:Epic"])
add("Medical Coding", "Healthcare", ["medical coding", "icd-10", "cs:ICD-10", "cs:CPT", "cpt coding", "medical billing", "medical terminology", "anatomy and physiology"])
add("Pharmacy Practice", "Healthcare", ["dispensing", "pharmacology", "drug interactions", "prescription verification", "pharmacy operations", "drug inventory"],
    related=["Pharmacy Degree"])

# ===================== Business functions =====================
add("Accounting", "Finance & Accounting", ["accounting", "bookkeeping", "book keeping", "general ledger", "journal entries", "accounts payable", "accounts receivable",
    "account reconciliation", "ledger reconciliation", "vendor reconciliation", "bank reconciliation", "financial statements", "month-end close", "month end closing", "finalization of accounts", "trial balance"],
    related=["Financial Analysis"])
add("Tally", "Finance & Accounting", ["tally", "tally erp", "tally prime", "tally erp 9"], implies=["Accounting"], related=["SAP", "ERP"])
add("ERP", "Tools", ["cs:ERP", "erp systems", "oracle erp", "oracle financials", "netsuite", "microsoft dynamics", "dynamics 365", "odoo", "zoho books"], related=["SAP"])
add("SAP", "Tools", ["cs:SAP", "sap fico", "sap mm", "sap sd", "sap pp", "sap erp", "s/4hana", "sap hana", "sap abap"], implies=["ERP"])
add("Taxation", "Finance & Accounting", ["taxation", "cs:GST", "gst filing", "gst returns", "income tax", "cs:TDS", "tax filing", "indirect tax", "direct tax", "tax compliance",
    "tax returns", "transfer pricing"], related=["Accounting"])
add("Auditing", "Finance & Accounting", ["auditing", "internal audit", "statutory audit", "external audit", "internal controls", "cs:SOX", "audit planning", "tax audit",
    "audit procedures"], related=["Accounting", "Regulatory Compliance"])
add("Accounting Standards", "Finance & Accounting", ["cs:IFRS", "ind as", "cs:US GAAP", "cs:GAAP", "accounting standards"], related=["Accounting"])
add("Investment Analysis", "Finance & Accounting", ["equity research", "investment analysis", "portfolio management", "valuation", "cs:DCF", "discounted cash flow",
    "financial markets", "capital markets", "asset management", "comparable company analysis"], related=["Financial Analysis"])
add("Risk Management", "Finance & Accounting", ["risk management", "credit risk", "market risk", "operational risk", "risk assessment", "risk analysis", "risk mitigation"],
    related=["Regulatory Compliance"])
add("Banking Operations", "Finance & Accounting", ["cs:KYC", "cs:AML", "anti-money laundering", "banking operations", "loan processing", "credit appraisal",
    "branch banking", "trade finance", "cash management"], related=["Risk Management"])
add("Sales & Business Development", "Sales & Marketing", ["overseas sales", "export sales", "b2b sales", "b2c sales", "inside sales", "field sales", "lead generation", "cold calling", "business development",
    "closing deals", "sales targets", "sales pipeline", "prospecting", "client acquisition", "sales experience", "account management", "key account management",
    "channel sales", "direct sales", "upselling", "cross-selling"], related=["Negotiation", "CRM"])
add("Negotiation", "Sales & Marketing", ["negotiation", "negotiating", "negotiation skills"], related=["Sales & Business Development"])
add("Customer Service", "Sales & Marketing", ["customer service", "customer support", "client handling", "customer satisfaction", "call handling", "customer handling",
    "customer relationship", "complaint handling", "customer experience", "client servicing"], related=["Communication"])
add("Market Research", "Sales & Marketing", ["market research", "competitor analysis", "competitive analysis", "consumer insights", "market analysis", "survey design"],
    related=["Data Analysis"])
add("Brand Management", "Sales & Marketing", ["brand management", "branding", "brand strategy", "brand building", "product marketing", "go-to-market", "go to market"],
    related=["Digital Marketing"])
add("Content Writing", "Sales & Marketing", ["content writing", "copywriting", "copy writing", "blog writing", "content creation", "scriptwriting", "proofreading", "editing content"],
    related=["Digital Marketing"])
add("Social Media Marketing", "Sales & Marketing", ["social media marketing", "social media management", "instagram marketing", "linkedin marketing", "community management",
    "influencer marketing", "meta ads", "facebook ads"], implies=["Digital Marketing"])
add("Public Relations", "Sales & Marketing", ["public relations", "media relations", "press releases", "corporate communications"], related=["Content Writing"])
add("Technical Writing", "General", ["technical writing", "technical documentation", "user manuals", "report writing", "technical reports", "documentation skills"],
    related=["Content Writing"])
add("Graphic Design", "Design & Media", ["graphic design", "photoshop", "adobe photoshop", "illustrator", "adobe illustrator", "indesign", "canva", "coreldraw", "corel draw",
    "adobe creative suite", "typography", "layout design", "visual design"], related=["Figma", "Video Editing"])
add("Video Editing", "Design & Media", ["video editing", "premiere pro", "adobe premiere", "final cut pro", "after effects", "davinci resolve", "motion graphics"],
    related=["Graphic Design"])
add("Recruitment", "HR & Operations", ["recruitment", "recruiting", "talent acquisition", "sourcing candidates", "candidate sourcing", "screening resumes", "resume screening",
    "interview scheduling", "end-to-end recruitment", "campus hiring", "onboarding"], related=["HR Operations"])
add("HR Operations", "HR & Operations", ["hr operations", "payroll", "payroll processing", "employee relations", "cs:HRMS", "hris", "performance management",
    "compensation and benefits", "labour laws", "labor laws", "statutory compliance", "cs:PF", "cs:ESIC", "employee engagement", "exit formalities", "attendance management"],
    related=["Recruitment"])
add("Training & Development", "HR & Operations", ["training and development", "cs:L&D", "learning and development", "training delivery", "facilitation", "training needs analysis",
    "conducting training", "train the trainer"], related=["Teaching"])
add("MS Office", "Tools", ["ms office", "microsoft office", "microsoft word", "ms word", "powerpoint", "ms powerpoint", "outlook", "google workspace", "google docs"],
    related=["Excel"])
add("Data Entry", "HR & Operations", ["data entry", "typing speed", "record keeping", "records management", "back office", "mis reporting", "cs:MIS"], related=["Excel"])
add("Operations Management", "HR & Operations", ["operations management", "process improvement", "kpi tracking", "sop development", "business operations", "workflow optimization",
    "vendor coordination", "facility management"], related=["Project Management"])
add("Supply Chain Management", "Supply Chain", ["supply chain", "supply chain management", "cs:SCM", "demand planning", "cs:S&OP", "supply planning", "demand forecasting"],
    related=["Procurement", "Inventory Management", "Logistics Operations"])
add("Procurement", "Supply Chain", ["procurement", "purchasing", "vendor management", "supplier management", "purchase orders", "cs:RFQ", "vendor development",
    "strategic sourcing", "supplier evaluation", "tendering", "e-procurement"], related=["Supply Chain Management", "Negotiation"])
add("Inventory Management", "Supply Chain", ["inventory management", "inventory control", "stock management", "warehouse management", "cs:WMS", "stock reconciliation",
    "cycle counting", "warehouse operations", "material management", "stores management"], related=["Supply Chain Management"])
add("Logistics Operations", "Supply Chain", ["logistics operations", "logistics management", "logistics coordination", "freight", "transportation management", "dispatch",
    "fleet management", "import export", "export import", "cs:EXIM", "customs clearance", "last-mile delivery", "cs:3PL", "shipment tracking", "shipping documentation"],
    related=["Supply Chain Management"])
add("Contract Drafting", "Legal", ["contract drafting", "contract management", "legal drafting", "drafting agreements", "contract review", "drafting of agreements",
    "vetting agreements", "contract negotiation"], related=["Legal Research"])
add("Legal Research", "Legal", ["legal research", "case law", "case laws", "legal analysis", "legal opinions", "legal documentation"], related=["Litigation"])
add("Litigation", "Legal", ["litigation", "court proceedings", "legal notices", "drafting pleadings", "pleadings", "arbitration", "dispute resolution"], related=["Legal Research"])
add("Regulatory Compliance", "Legal", ["regulatory compliance", "compliance management", "corporate governance", "statutory compliances", "regulatory requirements",
    "regulatory affairs", "data privacy", "cs:GDPR"], related=["Auditing"])
add("Intellectual Property", "Legal", ["intellectual property", "patents", "patent drafting", "trademarks", "trademark", "copyright law", "cs:IPR", "patent search"])
add("Teaching", "Education & Training", ["teaching", "lesson planning", "lesson plans", "classroom management", "curriculum development", "student assessment", "tutoring",
    "pedagogy", "subject teaching", "cs:CBSE", "cs:ICSE", "teaching experience"], related=["Training & Development"])
add("Instructional Design", "Education & Training", ["instructional design", "e-learning", "elearning", "articulate storyline", "articulate 360", "cs:LMS", "moodle",
    "learning management system"], related=["Teaching"])
add("Food Safety", "Hospitality", ["food safety", "cs:HACCP", "cs:FSSAI", "food hygiene", "food handling"], related=["Culinary"])
add("Culinary", "Hospitality", ["culinary", "cooking", "food preparation", "menu planning", "kitchen operations", "continental cuisine", "bakery", "food production"],
    related=["Food Safety"])
add("Front Office", "Hospitality", ["front office", "guest relations", "reservations", "hotel operations", "check-in", "check-out", "front desk", "concierge",
    "guest services", "property management system", "opera pms"], related=["Customer Service"])
add("Event Management", "Hospitality", ["event management", "event planning", "event coordination", "banquet operations"], related=["Project Management"])
add("Foreign Languages", "Languages", ["german language", "french language", "spanish language", "vietnamese language", "bilingual", "multilingual",
    "독일어", "프랑스어", "스페인어", "베트남어", "제2외국어"])
add("Field & Shift Work", "General", ["rotating shifts", "rotating shift", "3 shifts", "three shifts", "shift work", "3-shift", "2-shift", "field work", "fieldwork", "willing to travel", "travel to sites", "site visits", "on-site work", "rotational shifts", "night shifts"])

# ---- Soft skills
add("Communication", "Soft Skill", ["communication skills", "clear communication", "verbal communication", "written communication", "communicator", "communicated", "interpersonal skills", "communicate", "communicating", "presenting", "presentation skills", "presented", "public speaking", "written and verbal", "verbal and written"],
    exclude=["communication systems", "communication system", "communication protocols", "communication protocol", "communication engineering",
             "communication networks", "wireless communication", "data communication", "digital communication", "analog communication",
             "serial communication", "satellite communication", "optical communication"])
add("Teamwork", "Soft Skill", ["teamwork", "collaboration", "collaborate", "collaborative", "team player", "cross-functional", "cross functional"])
add("Problem Solving", "Soft Skill", ["problem solving", "problem-solving", "analytical thinking", "analytical skills", "critical thinking", "troubleshooting"])
add("Leadership", "Soft Skill", ["leadership", "mentoring", "mentor", "led a team", "team lead"])
add("Attention to Detail", "Soft Skill", ["attention to detail", "detail-oriented", "detail oriented"])
add("Time Management", "Soft Skill", ["time management", "manage multiple priorities", "meet deadlines", "self-motivated", "self-starter"])


# ===================== South Korean job market =====================
# Language tests and Korean proficiency (important for international students applying in Korea)
add("English Proficiency", "Languages", ["cs:English", "english language", "english proficiency", "business english", "fluent english", "english communication", "cs:TOEIC", "cs:TOEFL", "cs:IELTS",
    "cs:OPIc", "cs:OPIC", "cs:TEPS", "영어", "비즈니스 영어", "영어 회화", "영어회화", "토익", "오픽", "토플", "텝스", "영어 가능", "영어 능통"])
add("Korean Proficiency", "Languages", ["korean language", "korean proficiency", "fluent korean", "business korean", "cs:TOPIK", "한국어", "토픽", "한국어능력시험",
    "한국어 능통", "한국어 가능"])
add("Japanese", "Languages", ["japanese language", "business japanese", "cs:JLPT", "cs:JPT", "일본어", "일어", "일본어 가능", "일본어 능통"])
add("Chinese", "Languages", ["chinese language", "mandarin", "business chinese", "cs:HSK", "중국어", "중국어 가능", "중국어 능통"])

# Korean national certificates (국가기술자격) and common private certificates
add("Engineer Information Processing", "Certification (KR)", ["information processing engineer", "engineer information processing certificate", "engineer information processing", "정보처리기사", "정보처리산업기사"],
    related=["Data Structures & Algorithms", "Database Design"])
add("SQLD", "Certification (KR)", ["cs:SQLD", "cs:SQLP", "sql 개발자", "sql개발자", "sql 전문가"], implies=["SQL"])
add("ADsP", "Certification (KR)", ["cs:ADsP", "cs:ADSP", "cs:ADP", "데이터분석 준전문가", "데이터 분석 준전문가", "데이터분석 전문가"], implies=["Data Analysis"])
add("Big Data Analysis Engineer", "Certification (KR)", ["big data analysis engineer certificate", "빅데이터분석기사", "빅데이터 분석기사", "big data analysis engineer"], implies=["Data Analysis", "Statistics"])
add("Computer Specialist in Spreadsheet", "Certification (KR)", ["컴퓨터활용능력", "컴활", "컴활 1급", "컴활 2급", "computer specialist in spreadsheet"], implies=["Excel"])
add("Electrical Engineer License (KR)", "Certification (KR)", ["electrical engineer license", "electrical engineer licence", "electrical engineer certificate", "전기기사", "전기산업기사", "전기공사기사", "전기공사산업기사"], related=["Power Systems", "Electrical Design"])
add("General Machinery Engineer", "Certification (KR)", ["general machinery engineer certificate", "mechanical design engineer certificate", "일반기계기사", "기계설계기사", "기계설계산업기사", "기계정비산업기사"], related=["Machine Design"])
add("Construction Engineer License (KR)", "Certification (KR)", ["architectural engineer", "civil engineer license", "architectural engineer license", "civil engineer license", "construction safety engineer", "건축기사", "토목기사", "건설안전기사", "건축산업기사", "토목산업기사"], related=["Construction Management"])
add("Quality Management Engineer", "Certification (KR)", ["quality management engineer certificate", "품질경영기사", "품질경영산업기사"], implies=["Quality Control"])
add("Industrial Safety Engineer", "Certification (KR)", ["industrial safety engineer certificate", "산업안전기사", "산업안전산업기사", "건설안전산업기사"], implies=["Health & Safety"])
add("Computerized Accounting", "Certification (KR)", ["computerized accounting certificate", "computerised accounting", "전산회계", "전산세무", "재경관리사", "회계관리 1급", "회계관리 2급", "fat 1급", "tat 2급"], implies=["Accounting"])
add("Semiconductor Processes", "Electronics", ["semiconductor process", "semiconductor processes", "semiconductor manufacturing", "wafer", "photolithography",
    "etching", "thin film deposition", "cs:CVD", "cs:PVD", "cs:CMP", "cs:ALD", "fab operations", "반도체 공정", "반도체공정", "포토 공정", "포토공정", "식각",
    "증착", "웨이퍼", "8대 공정", "8대공정"], related=["Electronics Engineering", "Quality Control"])

# Korean names for existing skills: {skill: [aliases]}
KO = {
    "Python": ["파이썬"], "Java": ["자바"], "JavaScript": ["자바스크립트"], "TypeScript": ["타입스크립트"], "C++": ["씨쁠쁠"],
    "React": ["리액트"], "Vue": ["뷰js", "뷰.js"], "Node.js": ["노드js", "노드제이에스"], "Spring Boot": ["스프링 부트", "스프링부트", "스프링 프레임워크"],
    "Django": ["장고"], "Kotlin": ["코틀린"], "Swift": ["스위프트"], "Flutter": ["플러터"], "Android": ["안드로이드"],
    "SQL": ["쿼리 작성"], "Database Design": ["db 설계", "데이터베이스 설계", "데이터 모델링", "데이터모델링"],
    "Data Analysis": ["데이터 분석", "데이터분석", "탐색적 데이터 분석", "데이터 분석 경험"], "Data Visualization": ["데이터 시각화", "데이터시각화", "시각화", "대시보드"],
    "Statistics": ["통계", "통계학", "통계 분석", "통계분석"], "A/B Testing": ["a/b 테스트", "ab 테스트", "에이비 테스트"],
    "Excel": ["엑셀", "엑셀 활용", "ms 엑셀"], "Tableau": ["태블로"], "Power BI": ["파워 bi", "파워bi"],
    "Machine Learning": ["머신러닝", "머신 러닝", "기계학습", "기계 학습"], "Deep Learning": ["딥러닝", "딥 러닝", "인공신경망"],
    "NLP": ["자연어처리", "자연어 처리"], "Computer Vision": ["컴퓨터 비전", "컴퓨터비전", "영상처리", "영상 처리", "이미지 처리"],
    "LLMs": ["생성형 ai", "생성형ai", "거대언어모델", "대규모 언어 모델", "프롬프트 엔지니어링"], "ETL": ["데이터 파이프라인", "데이터파이프라인"],
    "Data Warehousing": ["데이터 웨어하우스", "데이터웨어하우스", "데이터 레이크"], "Spark": ["스파크"], "Kafka": ["카프카"],
    "Docker": ["도커"], "Kubernetes": ["쿠버네티스"], "Linux": ["리눅스"], "Git": ["깃허브", "깃랩"], "CI/CD": ["배포 자동화"],
    "Cloud Computing": ["클라우드 환경", "클라우드 플랫폼", "클라우드 인프라", "클라우드 서비스"], "AWS": ["아마존 웹 서비스"],
    "Computer Networking": ["네트워크 구축", "네트워크 관리", "네트워크 운영", "네트워크 설계"],
    "Cybersecurity": ["정보보안", "정보 보안", "보안 관제", "보안관제", "사이버 보안", "침해 대응"],
    "REST APIs": ["api 개발", "api 연동", "rest api 설계"], "Microservices": ["마이크로서비스"], "Software Testing": ["테스트 코드", "단위 테스트", "테스트 자동화"],
    "Agile": ["애자일", "스크럼"], "Jira": ["지라", "컨플루언스"],
    "Communication": ["커뮤니케이션", "의사소통", "원활한 소통", "소통 능력", "커뮤니케이션 능력"], "Teamwork": ["협업", "팀워크", "협업 능력"],
    "Problem Solving": ["문제 해결", "문제해결", "문제 해결 능력", "논리적 사고"], "Leadership": ["리더십", "팀 리딩", "팀리딩"],
    "Attention to Detail": ["꼼꼼", "꼼꼼한", "꼼꼼하신", "세심한"], "Time Management": ["일정 관리"],
    "Figma": ["피그마"], "UX Design": ["ux 디자인", "ui/ux 디자인", "사용자 경험", "사용성 테스트", "ux 리서치"],
    "Graphic Design": ["포토샵", "일러스트레이터", "그래픽 디자인", "편집 디자인"], "Video Editing": ["영상 편집", "영상편집", "프리미어 프로", "애프터이펙트"],
    "Product Management": ["서비스 기획", "서비스기획", "프로덕트 매니저", "프로덕트 오너", "기획 업무"], "Project Management": ["프로젝트 관리", "프로젝트 매니지먼트", "일정 및 리소스 관리"],
    "Business Analysis": ["요구사항 분석", "요구사항 정의", "업무 분석"], "MS Office": ["ms 오피스", "파워포인트", "cs:PPT", "한글 문서", "한컴오피스", "오피스 활용"],
    "Digital Marketing": ["디지털 마케팅", "퍼포먼스 마케팅", "퍼포먼스마케팅", "검색광고", "검색 광고", "온라인 마케팅", "구글 애널리틱스", "cs:GA4", "광고 운영"],
    "Social Media Marketing": ["sns 마케팅", "sns마케팅", "인스타그램 마케팅", "인플루언서 마케팅"], "Content Writing": ["콘텐츠 기획", "콘텐츠 제작", "카피라이팅", "블로그 운영"],
    "Brand Management": ["브랜드 마케팅", "브랜딩", "브랜드 관리"], "Market Research": ["시장 조사", "시장조사", "경쟁사 분석", "트렌드 분석"],
    "Sales & Business Development": ["영업 관리", "영업관리", "b2b 영업", "기술영업", "기술 영업", "해외영업", "해외 영업", "신규 고객 발굴", "거래처 관리", "영업 경험", "사업 개발", "사업개발"],
    "Negotiation": ["협상", "협상 능력"], "Customer Service": ["고객 응대", "고객응대", "고객 상담", "cs 업무", "고객 관리", "민원 처리"], "CRM": ["고객관계관리"],
    "Recruitment": ["채용 업무", "인재 채용", "채용 담당", "채용 프로세스", "면접 진행", "온보딩"],
    "HR Operations": ["인사 업무", "인사업무", "인사 관리", "인사관리", "급여 정산", "급여 계산", "급여 업무", "4대보험", "4대 보험", "노무 관리", "노무관리", "근태 관리", "근태관리", "평가 보상"],
    "Training & Development": ["교육 운영", "사내 교육", "교육 기획"],
    "Accounting": ["회계", "회계 업무", "전표 처리", "전표처리", "결산", "월 결산", "재무제표", "회계 처리", "세금계산서"],
    "Taxation": ["세무", "부가세 신고", "부가가치세", "원천세", "법인세", "종합소득세", "세무 신고"], "Auditing": ["회계감사", "내부감사", "내부 감사", "외부감사"],
    "Financial Analysis": ["재무 분석", "재무분석", "예산 관리", "손익 분석", "재무 모델링", "자금 관리"], "ERP": ["더존", "douzone", "더존 icube", "더존 smart a", "얼마에요"],
    "Investment Analysis": ["투자 분석", "기업 가치 평가", "밸류에이션"],
    "Supply Chain Management": ["공급망 관리", "공급망", "수요예측", "수요 예측", "s&op 운영"], "Procurement": ["구매 업무", "구매업무", "구매 관리", "구매관리", "발주 관리", "협력사 관리", "협력업체 관리", "자재 구매", "원가 절감"],
    "Inventory Management": ["재고 관리", "재고관리", "자재 관리", "자재관리", "입출고 관리", "창고 관리"],
    "Logistics Operations": ["물류 관리", "물류관리", "물류 운영", "수출입", "수출입 업무", "통관", "무역 실무", "무역실무", "포워딩", "배송 관리"],
    "Regulatory Compliance": ["컴플라이언스", "법규 준수", "인허가"], "Contract Drafting": ["계약서 검토", "계약서 작성", "계약 검토", "계약 관리"],
    "Legal Research": ["법률 검토", "법률 자문", "판례 검토"], "Intellectual Property": ["특허", "지식재산", "상표 출원", "특허 출원"],
    "Teaching": ["수업 진행", "교수 경험", "학습 지도", "수업 설계"],
    # engineering
    "AutoCAD": ["오토캐드", "오토 캐드"], "CAD": ["캐드", "2d 도면 작성", "3d 모델링"], "SolidWorks": ["솔리드웍스", "솔리드 웍스"], "CATIA": ["카티아"],
    "Creo": ["크레오"], "Siemens NX": ["유니그래픽스"], "Engineering Drawings": ["도면 해독", "도면해독", "도면 이해", "도면 작성", "도면 검토", "도면 관리", "설계 도면"],
    "GD&T": ["기하공차"], "FEA": ["구조해석", "구조 해석", "유한요소해석", "유한요소 해석", "강도 해석"], "CFD": ["유동해석", "유동 해석", "전산유체역학"],
    "Thermodynamics": ["열역학", "열전달", "열해석", "열 해석"], "Fluid Mechanics": ["유체역학", "유공압", "유압 시스템"],
    "HVAC": ["공조", "공조설비", "공조 설비", "냉동공조", "냉난방", "열부하 계산"], "Machine Design": ["기계설계", "기계 설계", "기구설계", "기구 설계", "제품 설계", "설계 검증"],
    "Manufacturing Processes": ["금형", "사출", "사출 성형", "프레스", "용접", "판금", "주조", "단조", "기계가공", "기계 가공"],
    "CNC": ["cnc 가공", "mct", "선반 가공"], "Lean Manufacturing": ["린 생산", "린생산", "개선 활동", "현장 개선"], "Six Sigma": ["6시그마", "식스시그마", "6 시그마"],
    "Quality Control": ["품질관리", "품질 관리", "품질보증", "품질 보증", "수입검사", "출하검사", "공정검사", "품질 개선"],
    "Root Cause Analysis": ["원인 분석", "불량 분석", "불량분석", "8d 리포트"], "FMEA": ["고장 모드"], "SPC": ["통계적 공정관리", "공정능력"],
    "Production Planning": ["생산관리", "생산 관리", "생산계획", "생산 계획", "생산 일정"], "Maintenance Engineering": ["설비보전", "설비 보전", "설비 유지보수", "설비 관리", "설비관리", "예방보전"],
    "Health & Safety": ["안전관리", "안전 관리", "산업안전", "산업 안전", "중대재해", "위험성 평가"], "ISO Standards": ["iso 인증"],
    "PLC": ["plc 프로그래밍", "자동화 제어"], "Electrical Design": ["전기설계", "전기 설계", "배선 설계", "조명 설계"],
    "Power Systems": ["전력계통", "전력 계통", "수배전", "수변전", "변전설비", "배전반"], "Renewable Energy": ["태양광", "신재생에너지", "신재생 에너지", "풍력", "에너지저장장치", "cs:ESS"],
    "Circuit Design": ["회로설계", "회로 설계", "회로 분석", "아날로그 회로", "디지털 회로"], "Embedded Systems": ["임베디드", "펌웨어", "마이크로컨트롤러"],
    "PCB Design": ["pcb 설계", "아트웍"], "Signal Processing": ["신호처리", "신호 처리"], "Instrumentation": ["계측 제어", "계측", "계측기"],
    "Testing & Commissioning": ["시운전"], "Robotics": ["로봇", "로보틱스"], "Automotive Systems": ["자동차 부품", "전기차", "파워트레인"],
    "Structural Design": ["구조설계", "구조 설계", "구조 계산"], "BIM": ["레빗"], "Surveying": ["측량"],
    "Quantity Estimation": ["적산", "물량 산출", "물량산출", "내역서", "견적 산출"], "Construction Management": ["현장관리", "현장 관리", "시공관리", "시공 관리", "공무 업무", "공사 관리"],
    "Project Scheduling": ["공정표", "공정 관리 프로그램"], "Process Engineering": ["공정설계", "공정 설계", "공정 개선", "공정개선", "공정 최적화"],
    "P&ID": ["배관계장도"], "Process Safety": ["공정안전", "psm 관리"], "Laboratory Techniques": ["분석 장비", "기기분석", "실험 분석"],
    "GMP": ["의약품 제조 및 품질관리기준"], "Environmental Engineering": ["환경 관리", "대기 환경", "수질 관리", "폐기물 관리"],
    # healthcare
    "Nursing": ["간호", "간호 업무", "병동 간호", "중환자실"], "Patient Care": ["환자 간호", "환자 케어", "환자 관리", "활력징후"],
    "Nursing Licence": ["간호사 면허", "간호사면허", "간호사 자격"], "Clinical Research": ["임상시험", "임상 시험", "임상연구", "임상 연구"],
    "Medical Devices": ["의료기기"], "EHR": ["전자의무기록", "의무기록"], "Pharmacovigilance": ["약물감시"],
    # degrees and disciplines
    "Bachelor's Degree": ["학사", "학사 학위", "4년제", "4년제 대학", "대졸", "대학교 졸업", "학사 이상"], "Master's Degree": ["석사", "석사 학위", "석사 이상", "석사 졸업"],
    "Diploma": ["전문학사", "초대졸", "2,3년제", "전문대"], "Mechanical Engineering": ["기계공학", "기계공학과", "기계 관련 전공", "기계공학 전공"],
    "Civil Engineering": ["토목공학", "건축공학", "토목 관련 전공", "건축 관련 전공"], "Electrical Engineering": ["전기공학", "전기전자공학", "전기 관련 전공"],
    "Electronics Engineering": ["전자공학", "전자공학과", "전자 관련 전공", "반도체공학", "정보통신공학"], "Chemical Engineering": ["화학공학", "화공", "화학 관련 전공"],
    "Production Engineering": ["산업공학", "산업경영공학"], "Computer Science": ["컴퓨터공학", "컴퓨터공학과", "컴퓨터 관련 전공", "소프트웨어학과", "소프트웨어 전공", "전산학"],
    "Nursing Degree": ["간호학과", "간호학", "간호대학"], "Commerce Degree": ["경영학", "경영학과", "회계학", "상경계열", "경상계열"], "Pharmacy Degree": ["약학", "약학과"],
    "Biotechnology": ["생명공학"], "Field & Shift Work": ["교대 근무", "교대근무", "3교대", "2교대", "주야 교대", "출장 가능", "지방 근무 가능"], "Driving Licence": ["운전면허", "운전 면허", "1종 보통", "2종 보통", "운전 가능자"],
}
for k, al in KO.items():
    assert k in S, f"Korean aliases for unknown skill {k}"
    S[k]["aliases"] += [a for a in al if a not in S[k]["aliases"]]
# "자바" must not fire inside "자바스크립트"; "스프링" alone is too ambiguous (스프링클러), so it is not an alias.
S["Java"].setdefault("exclude", []).append("자바스크립트")

# sanity: every referenced skill exists
for k, v in S.items():
    for ref in v["implies"] + v["related"]:
        assert ref in S, f"{k} references unknown skill {ref}"

out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "seed_data", "skills.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(S, f, indent=1, ensure_ascii=False)
print(f"wrote {len(S)} skills -> {out}")
