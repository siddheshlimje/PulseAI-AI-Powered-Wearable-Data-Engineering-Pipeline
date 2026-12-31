**Open START_SIDDHESH.bat for the three demo profiles at http://127.0.0.1:8766.** The separate demo folder leaves previous databases untouched.

# Pulse Health | Local conversational AI and wearable analytics

## Start here on Windows

1. Close any old Pulse server with Ctrl+C. Extract the whole ZIP into a fresh folder. Keep the original folder as a backup. The demo regenerates automatically. To reuse previous data, copy only your own state/csv and inbox folders while both apps are stopped.
2. Install Python 3.10+ and [Ollama for Windows](https://ollama.com/download/windows). Open Ollama.
3. Double-click **setup_ai.bat** once. It downloads [Qwen2.5 3B](https://ollama.com/library/qwen2.5:3b) (about 1.9 GB), then launches Pulse. The model runs on your computer. No paid API or credit card is required. Leave space for Ollama and runtime memory as well.
4. Look for **Local AI connected** under Ask Pulse. Try “How does caffeine affect sleep?” followed by “Can you simplify that into a two-step evening routine?” Check that the reply label reads **qwen2.5:3b**. The connection badge checks model availability. Only the reply label confirms that a generation succeeded.
5. Next time, open Ollama and double-click **start.bat**. The app uses http://127.0.0.1:8766. Stop it with Ctrl+C.

### Manual setup or troubleshooting

Run these commands from the extracted Pulse folder in a new terminal after installing Ollama.

```powershell
ollama pull qwen2.5:3b
ollama list
python app.py
```

If the model is missing, check the exact tag and use Check connection. If Ollama is not running, start the desktop app or run `ollama serve` in another terminal. A port-in-use error on 11434 may mean Ollama is already running. First responses may be slow on a CPU. If generation fails or times out, try closing other large applications or disabling readings. For a direct check, run `ollama run qwen2.5:3b "Explain sleep in one sentence."` The same pull and Python commands work with a local Ollama server on Linux or macOS.

### How to use the chat

- Examples are shortcuts. Type a new question, press Enter to send, or Shift+Enter for a line break. Ask follow-ups. The model sees the last three exchanges. New chat, refresh, a wearer change or changing the readings checkbox resets the thread. A reset discards pending answers in the UI. Inference already sent may still finish locally.
- The readings checkbox is on by default for synthetic profiles and off for imported CSVs. When enabled, up to 28 completed days and four weekly means go to the local model. Expand Check the readings to verify values. Demo data is fictional. Turn off readings for general questions.
- Pulse sends text to the Ollama service at 127.0.0.1:11434. The app stores chat in browser memory and does not write messages to the chat database. Avoid entering private details. Local services can log requests. External reading links open only if clicked.
- The health-only prompt and filters are best-effort. They can misunderstand requests or miss dangerous symptoms. No clinical validation or live medical search. Further reading links match topics, not every generated sentence. Check claims against trusted sources. Do not use Pulse for emergencies, diagnosis or treatment decisions.
- Limited mode works without Ollama. It offers SQL-backed reports and short topic notes. It cannot generate conversational answers.

## Start the dashboard alone

1. Extract the entire ZIP to a writable folder. Open the Pulse folder.
2. Double-click **start.bat**. Alternatively open PowerShell in this folder and run `py -3 app.py`. If you installed Python without the py launcher, use `python app.py`. If both commands fail, install Python 3.12 from https://www.python.org/downloads/ and reopen the terminal.
3. Use the browser tab that opens, or visit http://127.0.0.1:8766 while the terminal stays open. Stop with Ctrl+C. If the port is busy, close the earlier instance.
4. Before 07:00 the morning brief may be empty. Run `python app.py --once` in another terminal and click Refresh for an immediate report. This command also ingests new input.

On macOS or Linux use `python3 app.py`. Replace python with your system's Python 3 command throughout this guide.

## Five-minute demo

- Select Aditya, then click Daily steps and 28 days. Hover over a bar for the exact date and value. Open View daily readings to check the raw numbers behind the chart.
- Ask “Why was my sleep bad this week?” Check the readings and compare shorter nights with stress scores. The response cannot establish why someone slept badly.
- Ask “How did my resting heart rate change over the last seven days?”, “Which days had the worst recovery?” and “Did my activity levels affect my sleep?”
- Run `python app.py --once` twice. The first demo load produces 270 rows, three users over 90 completed days. Same-day reruns keep the row count unchanged. Tomorrow adds three records. A missed run catches up through yesterday.
- Run `python -m unittest discover -s tests -v`. These tests use temporary databases.
- Read **LEARNING.md** for the data flow, practice SQL, interview questions and résumé wording.

## Daily automation

The app checks the computer’s local clock every minute. At or after 07:00 it loads data and delivers one report per wearer into the dashboard inbox. Reopening after 07:00 catches up for today. Refresh the browser to see new results. A report requires yesterday’s row. No email, Slack, push service or internet access is involved. The messages table keeps previous reports. Only today's appears in the UI.

For automatic delivery with the dashboard closed, optionally run `.\schedule.ps1` from PowerShell once, or `.\schedule.ps1 -Csv` for CSV mode. This registers a Windows task under your user account. If script execution is restricted, use Task Scheduler's Create Basic Task instead. Select Daily at 07:00, Start a program, choose the full path to python.exe and enter `"C:\path to\Pulse\morning.py" demo` as arguments, adjusting the path. Use csv in place of demo if needed. Check the task's last run result. Remove PulseMorning-demo or PulseMorning-csv in Task Scheduler to uninstall. The PC must be available and you may need to be signed in. The built-in scheduler alone works while the app is open.

## Import your own data

Demo and CSV modes use separate databases. Start with a copy of samples/demo.csv to learn the format. It is a fixed October–December 2026 snapshot. Replace dates with recent completed days for a current dashboard. The default app generates rolling dates independently.

1. Map your export into UTF-8 comma-separated files with exactly the header below. Use pseudonyms. One row represents one user’s activity day and the sleep that follows. Use yesterday’s date for last night. If a device labels sleep by wake date, shift that sleep date back one day before joining.
2. Place complete files in inbox, such as 001.csv. Stop any running demo server. In PowerShell run the following commands from the project folder.

```powershell
$env:PULSE_MODE = "csv"
python app.py --once
python app.py
```

To return to the demo, stop the server, set `$env:PULSE_MODE = "demo"` and launch again. On Linux or macOS use `export PULSE_MODE=csv` before starting.

```csv
user_id,day_key,device,hours,sleep,rhr,steps,minutes_active,activity,recovery,stress
Sam,2026-12-29,Band1,7.4,81,62,8200,45,Walk,76,32
```

User IDs allow letters A–Z, digits, underscores and hyphens, up to 40 characters. Date must be YYYY-MM-DD before today. Device is required. Leave missing metrics empty. Include at least one numeric measurement. Hours allow decimals from 0 to 24. Other metrics are integers. Score, recovery and stress use 0–100, resting HR 1–250 bpm, steps 0–200000, active minutes 0–1440. These are import rules only. Activity is optional text.

New files load in filename order. Previously loaded bytes are skipped. To correct a row, add a new file with a later name and the complete replacement row. Each accepted row replaces that user-day, including blank values. Deleting a file does not remove database records. Invalid headers stop the run. Fix the file and rerun. Bad rows are recorded in raw_events.problem. Resubmit rejected rows in a new batch with changed content. Avoid submitting today's data early. Dashboard Refresh rereads the database. Use --once to import immediately.

## Repository map

| Path | Responsibility |
| --- | --- |
| pipeline.py | Synthetic data, CSV ingestion, validation and upserts |
| sql/schema.sql, sql/views.sql | Tables and five reusable metric views |
| health.py, setup_ai.bat | Local chat, context, topic notes and model setup |
| tests/test_health.py | Model interface and fallback tests |
| insights.py | Text classifier, comparisons, correlation and morning reports |
| app.py, web/index.html | Scheduler, local HTTP API and responsive dashboard |
| morning.py, schedule.ps1, start.bat | One-shot job and Windows helpers |
| samples/demo.csv, inbox/ | Example dataset and your input folder |
| tests/test_pulse.py | Unit and integration checks |
| snowflake_demo.py, sql/snowflake_demo.sql | Optional offline SQL export and sample worksheet |
| state/ | Generated SQLite files and demo landing files, excluded from Git |

## Privacy and scope

Use on a trusted personal computer. Anyone with local access can select any user. The server listens on loopback only. Files are unencrypted. Do not publish state, inbox data, logs or personal health screenshots. The included .gitignore helps keep data out of Git. The example scores, flags and correlations are educational only. They do not support diagnosis or treatment.

## Optional Snowflake exercise

The working warehouse is SQLite. No Snowflake account is needed. Read sql/snowflake_demo.sql to see a MERGE and the same five analytical SQL views on synthetic records. Run `python snowflake_demo.py` in demo mode to regenerate the worksheet under state/profiles_v3. Generation is offline. The worksheet is separate from the live app, has not been executed on Snowflake and assumes an empty practice schema. No hosted resources have been provisioned. Execution on Snowflake can consume credits. Skip cloud execution to keep everything free.
