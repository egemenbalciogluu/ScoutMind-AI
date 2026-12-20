# ScoutMind AI
Football Recruitment Intelligence

## 1. Project Overview

ScoutMind AI is an AI-powered football scouting and
transfer consultancy company developed as part of the
YBS316 Object-Oriented Programming course.

The system uses seven specialized AI agents to
understand recruitment requirements, analyze real
football data, evaluate transfer candidates, and
automatically generate professional scouting reports.

## 2. Company Organization

| Agent | Language Model | Responsibility |
|---|---|---|
| CEO | Gemini 3.1 Flash-Lite | Executive decision-making |
| B2B Sales | Gemini 3.1 Flash-Lite | Client communication |
| Business Analyst | Gemini 3.1 Flash-Lite | Requirements analysis |
| Data Analyst | GPT-OSS 20B | Performance and tactical analysis |
| Data Scientist | GPT-OSS 20B | Player development analysis |
| CFO | GPT-OSS 20B | Financial assessment |
| Risk Manager | GPT-OSS 20B | Recruitment risk assessment |

## 3. Installation

Open a terminal in the project directory.

Install the required Python libraries:

    python -m pip install -r requirements.txt

Copy the .env.example file and rename the copy
to apikeys.env.

Enter your own API keys into the file:

    GEMINI_API_KEY=
    GROQ_API_KEY=

API keys can be obtained from:

- Google AI Studio: https://aistudio.google.com/apikey
- Groq Console: https://console.groq.com/keys

Never share your API keys or include the apikeys.env
file in a public repository or submission archive.

The included synthetic test database is available at:

    data/scoutmind.db

## 4. Running the Application

Execute the following command from the project directory:

    python main.py

Enter a recruitment request when prompted.

The system automatically coordinates the AI agents,
queries the database, evaluates suitable players,
and generates recruitment reports.

## 5. Example Recruitment Scenario

Find 10 centre-forwards aged 23 or younger, with a
maximum estimated market value of 10 million euros,
at least 900 minutes of playing time in the 2025/26
season, and suitability for a high-pressing tactical
system.

Generate individual PDF scouting reports for the
top 3 candidates.

## 6. Object-Oriented Programming

The project implements the following OOP principles:

- Class and Object: AI agents and service classes.
- Encapsulation: Protected model configurations,
  API clients, and budget information.
- Inheritance: Specialized agents inherit from
  the base Agent class.
- Polymorphism: Each agent implements its own
  act() method according to its responsibilities.
- Abstraction: Abstract Agent and LLMClient classes.
- Composition: Agents use database, scoring,
  financial, and reporting services.

The ScoutMindCompany class implements the Facade
and Orchestrator approaches to coordinate agents
through a single entry point.

## 7. Project Structure

- agents/: Specialized AI agent classes
- prompts/: Individual system prompts
- services/: Database, analytical and reporting services
- data/: Synthetic SQLite test database
- reports/: Automatically generated recruitment reports
- logs/: System execution logs
- company.py: Agent orchestration
- main.py: Application entry point
- config.py: Language model configuration
- requirements.txt: Python dependencies
- .env.example: API configuration template
- .gitignore: Private file protection

## 8. Data Sources

The original research run used historical player performance data
from FBref, Understat, and SofaScore, together with
estimated market values from Transfermarkt.

Performance dataset:

https://github.com/m-mahadi/top5-football-dataset

Financial and player profile dataset:

https://github.com/dcaribou/transfermarkt-datasets

The original research data covered the 2024/25 and 2025/26 seasons. The historical database is not included; see Section 14.

## 9. System Outputs

- Ranked player shortlist
- Departmental analysis reports
- CEO executive recruitment report
- Individual player scouting PDFs
- Structured recruitment criteria
- System execution logs

The generated outputs are stored in the reports/
and logs/ directories.

## 10. System Limitations

Market values are estimates rather than confirmed
transfer fees. Salary and injury history information
is not available.

ScoutMind scores are internally designed heuristic
indicators rather than scientifically validated
prediction models.

API rate limits may increase the processing time.

## 11. AI Usage Declaration

ChatGPT was used as a supporting tool throughout
project planning, software development, debugging,
documentation, and testing.

The student executed the code, inspected the
application outputs, and verified the functionality
of the developed system.

## 12. Tested Environment

- Python: 3.11.18
- Operating System: Windows

## 13. API Rate Limit Management

A 20-second delay is implemented between designated
API operations to reduce the likelihood of rate limit
errors (HTTP 429). Execution time may vary depending
on API availability and model response times.

## 14. Database Availability

The historical database is not redistributed due to data-source usage conditions.
The included data/scoutmind.db is an independently generated synthetic test
database: 60 fictional players, 120 player-season records, and 240 fictional
market-value observations. It supports FW, MF, DF, and GK for 2024/25 and
2025/26. All player names begin with TEST, and the league is named
Synthetic Test League. No real player records or photos are included in this
database. It is intended solely to test the application workflow.

The scenario in Section 5 can be run using this database with valid API keys.
New rankings and reports describe fictional players and will differ from the
historical example. The existing files in reports/20261219_145632_c46f25e4/
are archived outputs from the earlier historical research run; they are not
outputs of the synthetic database. The synthetic database does not establish
real-world scouting accuracy.
