# Fog Mode 🌫️

**Know before winter fog makes you miss your connecting train.**

Every winter, fog delays trains across North India by hours, and passengers with a connecting train miss it. Fog Mode watches the first train of your trip, works out whether you'll still make the second one, and messages you on Telegram **before** the connection is lost. An AI assistant explains the risk in plain language and answers "what if" questions.

Built for **AWS Bharat Builds: Winter Hacks** (Dec 17–20, 2026).

---

## Features

- **Connection risk check:** each trip is labelled **SAFE**, **TIGHT** or **MISSED** from the live delay, the gap between trains and the platform-change time
- **Alerts only on change:** a Telegram message is sent when the risk level changes, not on every check
- **Scheduled monitoring:** EventBridge runs the checker automatically (every 15 minutes in the SAM template)
- **Web page:** add a trip and check its risk through API Gateway
- **AI assistant:** a Strands agent answers questions like *"Will I make my connection?"* or *"What if my train is 40 minutes later?"*. All numbers come from the project's own tools, so the model never guesses delays
- **Replay mode:** if live train data is unavailable, Fog Mode falls back to saved data so it keeps working

## How the risk is calculated

```
spare time = (connecting train departure − first train arrival) − platform change time − current delay

spare > 30 min   → SAFE   ✅
0 to 30 min      → TIGHT  ⚠️
spare < 0        → MISSED ❌
```

## Architecture

```
                         ┌──────────────────────────────┐
  web/index.html ──────► │ API Gateway                  │
  (add / check trips)    │   GET  /trips                │
                         │   POST /trips                │──► ApiFunction (Lambda) ──┐
                         │   GET  /trips/{id}/check     │                           │
                         └──────────────────────────────┘                           ▼
                                                                          DynamoDB: FogModeTrips
  EventBridge schedule ──► CheckTripsFunction (Lambda) ──────────────────────────────┤
  (rate 15 minutes)              │                                                  │
                                 ├──► Train status (TrainTrack/NTES, or replay data)│
                                 └──► Telegram alert when the risk level changes    │
                                                                                    │
  Strands agent (Ollama, qwen2.5:7b) ── tools: get_trip, check_connection, what_if_delay
```

### AWS services and tools used

| AWS | Role in Fog Mode |
|---|---|
| **AWS Lambda** | `CheckTripsFunction` checks every trip; `ApiFunction` serves the web page |
| **Amazon API Gateway** | REST routes for listing, adding and checking trips |
| **Amazon DynamoDB** | Stores trips and the last risk level of each one |
| **Amazon EventBridge** | Runs the checker on a schedule |
| **AWS SAM** | Defines the app (`template.yaml`) and runs it locally |
| **Strands Agents** | AWS's open-source agent SDK, used for the AI assistant |

The project was developed and demoed fully on a laptop at no cost, using **LocalStack** to emulate DynamoDB, Lambda and EventBridge and **SAM CLI** to run the Lambda functions and API locally. The same code runs on real AWS: when `DYNAMODB_ENDPOINT` is empty, it connects to real DynamoDB.

## Project structure

```
fog-mode-hack/
├── src/
│   ├── app.py              # Scheduled Lambda: check all trips, alert on change
│   ├── api.py              # API Gateway Lambda: list / add / check trips
│   ├── risk.py             # SAFE / TIGHT / MISSED logic
│   ├── train_status.py     # Live status (TrainTrack) with replay fallback
│   ├── telegram_alert.py   # Telegram messages
│   └── data/sample_16535.json   # Replay data (demo values, not real timings)
├── web/index.html          # Web page
├── agent.py                # Strands AI assistant
├── setup_tables.py         # Creates the DynamoDB table + demo trip in LocalStack
├── deploy_local.py         # Deploys the Lambda + EventBridge rule into LocalStack
└── template.yaml           # AWS SAM template
```

## Running it locally

**Requirements:** Python 3.11+, Docker Desktop, LocalStack (free Hobby plan), AWS SAM CLI, Ollama, a Telegram bot.

1. **Clone and install**
   ```
   git clone https://github.com/sourav1465/fog-mode.git
   cd fog-mode
   python -m venv .venv
   .venv\Scripts\activate
   pip install "strands-agents[ollama]" boto3 requests python-dotenv
   ```
2. **Secrets.** Create `.env`:
   ```
   TELEGRAM_BOT_TOKEN=your-token
   TELEGRAM_CHAT_ID=your-chat-id
   ```
   Create `env.json` for SAM with `CheckTripsFunction` and `ApiFunction` blocks (DynamoDB endpoint `http://host.docker.internal:4566`, plus the Telegram values). Both files are in `.gitignore`.
3. **Start LocalStack and create the table**
   ```
   localstack start -d
   python setup_tables.py
   ```
4. **Scheduled checker (Lambda + EventBridge)**
   ```
   python deploy_local.py
   ```
   Uses a 1-minute schedule for the demo.
5. **API and web page**
   ```
   sam local start-api --env-vars env.json
   ```
   Then open `web/index.html` in a browser.
6. **AI assistant**
   ```
   ollama pull qwen2.5:7b
   python agent.py
   ```

## Live data and replay mode

Live running status comes from Indian Railways' **NTES** through [TrainTrack](https://github.com/Arkapravo-Ghosh/TrainTrack), an open-source wrapper run locally. During the hackathon, NTES rejected TrainTrack's requests (`CSRF token not found`), so the demo uses **replay mode**: saved data in the same format, labelled `source: replay` everywhere it's shown. When TrainTrack returns data again, Fog Mode switches to live data with no code changes.

The replay file contains **demo values, not real timings** for train 16535.

## Limitations and next steps

- Live data depends on an unofficial NTES wrapper; a stable licensed data source would be needed in production
- One train leg per trip is checked; next step is checking both legs
- Agent tool to **suggest the next available train** when a connection is MISSED
- Deploy to real AWS (`sam deploy`) with the 15-minute schedule

## Credits

- [TrainTrack](https://github.com/Arkapravo-Ghosh/TrainTrack) by Arkapravo Ghosh: NTES running-status wrapper (used as an external service, not copied into this repo)
- [Strands Agents](https://strandsagents.com): AWS open-source agent SDK
- [LocalStack](https://localstack.cloud): local AWS emulation
- [Ollama](https://ollama.com) with the Qwen2.5 7B model
- Telegram Bot API

### AI tools used
- **AWS Quick**: used as a coding tutor and pair programmer for planning, code and debugging
- **Qwen2.5 7B (via Ollama)**: the model inside the Fog Mode assistant

## License

MIT
