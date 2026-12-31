# How Pulse works

## 1. Follow a single day

Open samples/demo.csv and find Aditya for 2026-12-29. Trace that record through these steps.

1. **Extract** — pipeline.sample uses a repeatable random seed per wearer and date. Higher synthetic stress tends to shorten sleep. Lower simulated recovery tends to raise resting pulse. Weekends have extra steps. Some active-minute values are intentionally absent.
2. **Land** — generate writes a temporary file before renaming it. CSV mode picks up completed files from inbox instead.
3. **Validate** — load checks the header, computes a file digest and opens a transaction. The batches table tracks filenames, timestamps and row counts. raw_events keeps the parsed original fields and any rejection reason. A bad schema stops the file. A bad measurement rejects one row.
4. **Merge** — daily has a composite primary key of user_id and day_key. A corrected record replaces the prior version. The batch ID links it back to the source. Replaying the exact same file skips it, even under a different name.
5. **Model** — sleep_daily computes a rolling mean and flags a score below 70. sleep_weekly groups by calendar week beginning Monday. heart_trend computes adjacent seven-day means. activity_recovery exposes movement and recovery fields. overview joins the daily views by user and day. Both the API and the reporting agent read overview.
6. **Serve** — app.py returns the last 28 calendar days through /data. The browser computes cards over the last seven completed days and compares them with the preceding seven. A gap stays empty. A zero is measured. Averages ignore missing values.
7. **Deliver** — deliver compares the latest reading with up to seven preceding days, flags relative differences of at least 15% from a nonzero baseline and stores the message by wearer and report date. Repeating a run updates the existing message.

## 2. Query your warehouse

Run `python` in the project folder after starting the demo once. Paste these lines to inspect actual results.

```python
from pipeline import connect
db = connect()
def query(sql):
    for row in db.execute(sql):
        print(dict(row))

query("SELECT user_id, COUNT(*) AS days, MAX(day_key) AS latest FROM daily GROUP BY user_id")
query("SELECT * FROM sleep_weekly WHERE user_id='Aditya' ORDER BY week_start DESC LIMIT 3")
query("SELECT day_key, rhr, bpm_7d, bpm_prior FROM heart_trend WHERE user_id='Aditya' ORDER BY day_key DESC LIMIT 1")
query("SELECT source, accepted, rejected, loaded_at FROM batches ORDER BY id DESC LIMIT 5")
query("SELECT batch_id, line_no, problem FROM raw_events WHERE problem IS NOT NULL")
query("SELECT user_id, day_key, COUNT(*) FROM daily GROUP BY user_id, day_key HAVING COUNT(*) > 1")
db.close()
```

The duplicate query should return no rows. A partial Monday–Sunday calendar week can differ from the dashboard's rolling week. A SQL RANGE on day_num uses elapsed calendar days, so a missing Tuesday cannot cause an eighth day to enter a seven-day window.

## 3. Follow a conversation through the application

1. In web/index.html, find the POST to /chat. Notice the wearer, sharing toggle and recent turns. The browser only sends the latest three pairs.
2. In app.py, do_POST validates the origin, role order and body size. In health.py, chat checks for several high-risk or unrelated patterns before contacting the model.
3. evidence reads a fixed SQL view with a bound wearer ID. The model receives dates and numeric values without account or device fields. No model-generated SQL is executed. The current implementation uses structured data and keyword-matched notes. It has no vector database.
4. ollama sends a request to /api/chat with a JSON schema for category and answer. The server handles declined categories and renders plain text. Schema validation alone cannot establish medical accuracy or prevent every off-topic answer.
5. Trace the exception handler to see the limited mode. Temporarily quit Ollama and compare the same question. Record generation time, whether each value matches SQL and whether the model admits uncertainty when a measurement is absent.

**Interview exercise** — Ask about the same wearer's recovery twice, then change the wearer. Why should chat history be cleared? Explain how a previous reply could leak one person's data into another person's context. Explain why loopback and a dropdown still do not provide user authentication.

**After testing on your own PC**, you can describe the integration as “Connected a local Qwen model through Ollama to SQL-backed wearable summaries, with optional 28-day context, conversational follow-ups and a fallback for model outages.”

### How the original classifier supports limited mode

Read EXAMPLES, vector, intent and answer in insights.py in that order. This is supervised nearest-neighbor text classification with TF-IDF, a small classical machine-learning model. It runs locally and uses no generative model.

- Labelled questions represent seven intents. The model tokenizes English text, removes common words and gives more weight to distinctive words. It normalizes each vector to length one.
- The dot product of normalized vectors is cosine similarity. The closest labelled example supplies the predicted intent. A score below 0.32 triggers a fallback. That threshold is a heuristic, not a probability.
- A question such as “Which days had the worst recovery?” selects recovery. The app fetches only that wearer's recent rows using bound SQL parameters, sorts the latest seven days by recovery, and returns up to two low readings with dates. The classifier never generates SQL.
- The wording comes from templates. Numeric evidence comes from the database. The relationship analysis uses Pearson correlation between daily steps and the sleep score that follows. It requires at least three paired observations and nonzero variation. Even seven observations give very limited evidence.
- Short, ambiguous, multi-part or unfamiliar questions can be misclassified. The fallback classifier considers one question at a time. All supported questions use fixed rolling weeks. A request for a specific month or arbitrary historical period is outside scope.

**Practice** — Write ten new paraphrases before changing the examples. Record predicted and expected labels. Add training examples for a weak intent, then evaluate on separate unseen prompts. Report the number correct and the test set size. The included tests check known behaviors and do not measure general accuracy.

## 4. Prepare for interviews

**Why track both a file digest and a business key?** A digest avoids reprocessing identical input. A business key handles the same user-day appearing in a new file with corrected values.

**What happens if a batch fails halfway through?** The transaction rolls back that file's batch row, raw rows and curated changes on an unhandled error. Earlier committed files remain loaded. Validation errors follow the separate rejection path.

**What would change at larger scale?** The current implementation reads a whole CSV into memory and scans the inbox. For large volumes, stream input, maintain a file manifest, use staged bulk loads and choose a conflict rule based on source update timestamps. A real multi-user deployment also needs authentication and user-specific authorization.

**How do you prevent unsupported claims?** Restrict the intent set, show measurement counts and dates, keep missing readings distinct from zero and avoid causal conclusions. A small intent classifier can still select the wrong metric.

## 5. Résumé wording after running the project

**Pulse — Fitness Wearables Analytics | Python, SQLite, SQL, TF-IDF, JavaScript**

- Implemented incremental CSV ingestion for 270 synthetic user-day records with schema checks, row-level rejection logging and idempotent upserts.
- Built five reusable SQL views and a dashboard for rolling sleep, resting heart rate, activity and recovery comparisons.
- Integrated a local seven-intent classifier with SQL-backed answers and scheduled daily reports delivered to an in-app inbox.

Describe your own modifications and explain each design decision. Keep the synthetic dataset and local deployment explicit. Only claim cloud deployment, model accuracy or performance gains after measuring them yourself.
