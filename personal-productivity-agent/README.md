# Personal Productivity Agent

An intelligent, local-first productivity management application built with Python, Streamlit, SQLite, and Ollama.

Personal Productivity Agent brings task management, scheduling, goal tracking, productivity analytics, and AI-powered planning into one workspace.

## Features

### Task Management
- Create, edit, delete, and organize tasks.
- Set task priorities: Low, Medium, High, and Critical.
- Track task statuses.
- Manage deadlines and categories.

### AI Productivity Planner
- Generate daily and weekly productivity plans.
- Prioritize tasks intelligently.
- Break large tasks into manageable steps.
- Generate productivity insights.

### AI Assistant
- Interact with a locally hosted AI model.
- Ask questions about your productivity and tasks.
- Maintain conversations and access chat history.

### Calendar and Scheduling
- Create and manage scheduled activities.
- View daily and weekly schedules.
- Link activities to tasks.
- Detect scheduling conflicts.

### Goals and Milestones
- Create and manage personal goals.
- Break goals into milestones.
- Track progress automatically.

### Productivity Analytics
- Monitor task completion.
- Analyze task priorities and statuses.
- Review category performance.
- Track goal progress and scheduling statistics.

### Smart Reminders
- Identify overdue tasks.
- Track tasks due today.
- Monitor upcoming deadlines.
- Identify ongoing and upcoming scheduled activities.
- Filter reminders by category.

Reminders are displayed within the application.

### Workspace Customization
- Light and dark themes.
- Sidebar navigation.
- Local SQLite database.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Core application |
| Streamlit | User interface |
| SQLite | Local database |
| Ollama | Local AI inference |
| Qwen 2.5 1.5B | Language model |
| Pandas | Data processing |
| Plotly | Analytics and charts |
| Pytest | Automated testing |

## Project Structure

```text
personal-productivity-agent/
│
├── app.py
├── config/
├── database/
├── src/
│   ├── ai/
│   ├── tasks/
│   ├── scheduling/
│   ├── goals/
│   ├── analytics/
│   └── utils/
│
├── ui/
├── tests/
├── assets/
├── data/
│
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/bradxiao02/AI-Agents.git
cd AI-Agents/personal-productivity-agent
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install and configure Ollama

Download Ollama from:

https://ollama.com/

Pull the required model:

```bash
ollama pull qwen2.5:1.5b
```

Ensure Ollama is running before using AI-powered features.

### 5. Run the application

```bash
streamlit run app.py
```

The application will open in your browser.

## Running Tests

Run the complete test suite:

```bash
pytest -v
```

The project currently has **93 passing automated tests**.

## Database

The application uses SQLite for local data storage.

The database is initialized automatically when the application starts. Tasks, schedules, goals, milestones, and conversation history are stored locally.

## Design Philosophy

The project focuses on:

- Local-first data management.
- Practical AI integration.
- Productivity automation.
- Modular application architecture.
- Maintainable and testable code.
- A clean, user-friendly interface.

## Author

**GitHub:** [bradxiao02](https://github.com/bradxiao02)

Part of the AI-Agents project collection.