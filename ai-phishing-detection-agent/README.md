
# PhishShield AI

**AI-Assisted Phishing Detection and Threat Analysis Platform**

PhishShield AI is a local-first cybersecurity application designed to identify, analyze and explain potential phishing threats across emails, URLs and suspicious messages.

It combines rule-based detection, machine learning, risk assessment, optional external threat intelligence and locally hosted AI explanations to support evidence-driven phishing investigations.

Developed by **bradxiao02**.

---

## 1. Project Overview

Phishing attacks continue to exploit social engineering, impersonation, malicious URLs and credential theft.

Traditional detection approaches may struggle with unfamiliar or modified phishing campaigns.

PhishShield AI addresses this challenge through a layered detection architecture that combines multiple analytical techniques to provide explainable security assessments.

### Core Objectives

- Analyze suspicious emails, URLs and messages.
- Identify suspicious indicators and patterns.
- Classify potential phishing threats using machine learning.
- Calculate explainable risk scores.
- Generate contextual AI-assisted explanations.
- Integrate optional external threat intelligence.
- Maintain investigation history and evidence.
- Generate PDF and JSON investigation reports.

---

## 2. Key Features

| Feature | Description |
|---|---|
| Email Analysis | Analyze email content, headers, sender information and embedded URLs. |
| URL Analysis | Inspect URL structures and suspicious characteristics. |
| Message Analysis | Identify social engineering and impersonation patterns. |
| Bulk Analysis | Process multiple records through CSV uploads. |
| Rule Engine | Detect suspicious patterns using security rules. |
| ML Engine | Classify potential phishing content. |
| AI Explanations | Explain findings using a locally hosted language model. |
| Risk Assessment | Aggregate detection evidence into a risk score. |
| Threat Intelligence | Optional URLhaus and VirusTotal integrations. |
| IOC Library | Review indicators collected during investigations. |
| Analysis History | Retrieve previous investigations and findings. |
| Saved Reports | Access generated PDF and JSON reports. |
| Dashboard | Monitor investigations, findings and engine availability. |

---

## 3. System Architecture

PhishShield AI follows a modular layered architecture.

```text
Presentation Layer
        |
        v
Application Layer
        |
        v
Input Processing and Validation
        |
        v
Feature Extraction
        |
        v
Parallel Detection
   |       |       |
   v       v       v
 Rules     ML    Threat Intel
   |       |       |
   +-------+-------+
           |
           v
Evidence Aggregation
           |
           v
Risk Assessment
           |
           v
AI Explanation
           |
           v
Report Generation
           |
           v
SQLite Persistence
           |
           v
Dashboard and Results
```

The rule engine and machine learning engine drive detection. Threat intelligence is optional. AI provides contextual explanations and does not determine or override the final risk score.

---

## 4. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| Frontend | Streamlit |
| Database | SQLite |
| ORM | SQLAlchemy |
| Data Validation | Pydantic |
| Machine Learning | scikit-learn |
| Data Processing | Pandas |
| Local AI | Ollama |
| Language Model | Qwen 2.5 |
| HTTP Requests | Requests |
| PDF Reports | ReportLab |
| Model Serialization | Joblib |
| Testing | pytest |

---

## 5. Project Structure

```text
ai-phishing-detection-agent/
│
├── ai/
│   ├── integration/
│   ├── prompts/
│   ├── schemas/
│   ├── services/
│   ├── evidence.py
│   └── ollama_client.py
│
├── application/
│   ├── models.py
│   ├── orchestrator.py
│   ├── persistence.py
│   ├── service.py
│   └── indicator_extractor.py
│
├── config/
│
├── database/
│   ├── repositories/
│   ├── models.py
│   ├── connection.py
│   ├── init_db.py
│   └── retention.py
│
├── detection/
│   └── rules/
│
├── ml/
│   ├── datasets/
│   ├── features/
│   ├── inference/
│   ├── integration/
│   ├── training/
│   └── artifacts/
│
├── reports/
│
├── risk/
│
├── storage/
│   ├── cache/
│   ├── models/
│   └── reports/
│
├── threat_intel/
│   └── providers/
│
├── ui/
│   ├── components/
│   ├── pages/
│   └── styles/
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 6. Installation and Setup

### Prerequisites

- Python 3.12
- Git
- Ollama
- Qwen 2.5 model
- Windows or Linux

### Step 1: Clone the repository

```bash
git clone https://github.com/bradxiao02/AI-Agents.git
cd AI-Agents/ai-phishing-detection-agent
```

### Step 2: Create a virtual environment

Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Step 4: Configure environment variables

Copy `.env.example` to `.env`.

Windows:

```powershell
Copy-Item .env.example .env
```

Linux:

```bash
cp .env.example .env
```

Configure optional API credentials inside `.env` when required.

Never commit `.env` or expose API credentials.

### Step 5: Configure Ollama

Install Ollama and download the configured model:

```bash
ollama pull qwen2.5:1.5b
```

Ensure Ollama is running before using AI explanations.

### Step 6: Initialize the database

```bash
python -c "from database.init_db import initialize_database; initialize_database()"
```

### Step 7: Launch PhishShield AI

```bash
streamlit run app.py
```

The application should open in your browser.

---

## 7. Machine Learning

PhishShield AI includes separate machine learning pipelines for URL and text classification.

### URL Classification

The URL feature extractor examines characteristics including:

- URL length.
- Hostname and path structure.
- Number of subdomains.
- HTTPS usage.
- IP-based hostnames.
- Suspicious keywords.
- URL encoding.
- Unusual ports and executable extensions.

### Text Classification

The text classifier uses TF-IDF and Logistic Regression to identify potentially suspicious messages.

### Training

Training scripts are located in:

```text
ml/training/
```

Model artifacts are stored in:

```text
ml/artifacts/
```

Training datasets must be appropriately labelled and evaluated before production use.

**Important:** Placeholder datasets are not suitable for meaningful model performance claims. No accuracy or F1-score should be reported until proper evaluation has been completed.

---

## 8. Risk Assessment

The initial risk assessment policy uses a 0–100 scale.

| Score | Classification |
|---|---|
| 0–29 | Safe |
| 30–69 | Suspicious |
| 70–100 | High Risk |

Risk scores combine findings from the rule engine, machine learning and optional threat intelligence.

These are provisional thresholds and weights that must be calibrated using labelled evaluation data.

A Safe classification does not guarantee that a URL, email or message is harmless.

---

## 9. Database and Data Retention

PhishShield AI uses SQLite and SQLAlchemy.

The database maintains:

- Analyses
- Findings
- Indicators
- Threat intelligence cache
- Reports
- Application settings
- Analysis events

The default original-content retention period is 30 days.

Retention is configurable. Investigation metadata and derived evidence are retained separately from the original submitted content.

---

## 10. Security and Privacy

PhishShield AI follows several security principles:

- Local-first analysis.
- No automatic opening of suspicious URLs.
- No automatic execution of attachments.
- Optional external threat intelligence.
- API credentials stored in environment variables.
- Input validation and structured output validation.
- AI explanations grounded in detection evidence.
- Separation of AI explanations from risk scoring.
- Configurable content retention.
- Restricted trust of downloaded model artifacts.

External intelligence providers may receive queried indicators. Review their privacy policies before submitting sensitive internal infrastructure.

---

## 11. Testing and Evaluation

The project uses pytest for automated testing.

Run the test suite using:

```bash
python -m pytest -v
```

Evaluation should include:

- Rule detection performance.
- Machine learning precision.
- Recall.
- F1-score.
- False positive rate.
- False negative rate.
- Processing time.
- AI explanation reliability.
- Database persistence.
- Input validation and security testing.

Actual evaluation results will be documented after testing.

---

## 12. Current Development Status

PhishShield AI is under active development.

The backend architecture, detection components, persistence services, reporting and frontend modules have been drafted.

Integration testing, model training, performance evaluation and security validation remain necessary before production deployment.

---

## 13. Future Improvements

Potential future enhancements include:

- Advanced phishing datasets and model evaluation.
- More sophisticated email authentication analysis.
- Improved threat intelligence integrations.
- Concurrent bulk processing.
- Investigation case management.
- Advanced IOC correlation.
- Model performance monitoring.
- Automated security testing.
- Additional report formats and analytics.

---

## 14. Disclaimer

PhishShield AI is a cybersecurity research and educational project.

Detection results are indicators for investigation and decision support. They are not absolute proof that content is malicious or legitimate.

Always verify security findings before taking action.

---

**PhishShield AI v1.0.0**

Developed by **bradxiao02**

Repository: https://github.com/bradxiao02/AI-Agents
```
