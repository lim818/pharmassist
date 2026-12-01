# PharmAssist

A Flask and JSON prototype for exploring how an ordered set of rules explains its matches. It uses pharmacy-style examples as a software engineering exercise. Use synthetic inputs only and keep the app local.

## Problem and approach

When multiple rules match an input, a developer or reviewer needs to see which fields affected the outcome. PharmAssist splits the demonstration into an editable knowledge base, a deterministic inference engine and an interface for submitting inputs and inspecting results. This makes the input-to-output path visible and gives rule changes somewhere to be tested independently of the user interface.

![PharmAssist form running locally before any data is entered](docs/images/input-screen.png)

The screenshot shows the local entry form with no personal details or rule results.

```mermaid
flowchart LR
    FORM[Browser input form] --> API[Flask JSON routes]
    API --> ENGINE[Deterministic rule engine]
    RULES[(JSON knowledge base)] --> ENGINE
    ENGINE --> API
    API --> FORM
    API --> SESSION[Signed browser session]
    SESSION --> EXPORT[JSON export]
```

- [`app.py`](app.py) serves the browser pages and JSON endpoints. The app exposes categorized inputs and knowledge-base counts, accepts a submission and returns ranked matches with a report.
- [`inference_engine.py`](inference_engine.py) scores symptom overlap and applies rule-specific checks. This is deterministic logic implemented in Python.
- [`knowledge_base.json`](knowledge_base.json) keeps the rule data outside the engine. The checked-in file contains 20 rules. This count describes the fixture, and the repository contains no clinical validation results.
- `/api/export` returns the most recent report as JSON using Flask's signed browser session. A signed cookie protects integrity but does not encrypt its contents.

## Run locally

Use Python 3.11. From the repository root:

```sh
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m flask --app app run --host 127.0.0.1 --port 5000
```

Open `http://127.0.0.1:5000/`. The new environment uses the dependency manifest, since the tracked `venv/` directory is specific to the original Windows machine. Copy [`.env.example`](.env.example) to `.env` and set your own `FLASK_SECRET_KEY` if you want local sessions to survive restarts. A temporary signing key is generated when the variable is empty.

Run `python -m unittest discover -s tests -v` to check the home page, knowledge-base routes and JSON export with synthetic data.

## Scope and trade-offs

Using editable rules makes the output easier to trace. Rule coverage and quality are bounded by the hand-authored fixture. This is an educational prototype without clinical validation, production privacy controls or a clinical reviewer workflow. Further engineering work should cover request schemas and error cases, dependency updates, rule-case coverage and consent and retention requirements for any proposed handling of real data.
