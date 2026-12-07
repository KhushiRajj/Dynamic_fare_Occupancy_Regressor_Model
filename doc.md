# Dynamic Fare & Occupancy Regressor: Project Explanation

**Presented by:** Person A (Data & ML Engineering) and Person B (Serving, Streaming & Dashboard)
*(Replace "Person A" and "Person B" with your names.)*

---

## 1. Project Summary

This project predicts three things for public transit:

- **Fare:** the dynamic price.
- **Occupancy:** how crowded the vehicle is.
- **Delay:** how late the vehicle is.

It uses a dataset of about 570,000 hourly records from 6 cities (London, New York, Berlin, Tokyo, Paris, Singapore). The dataset has 88 columns.

The system works in two halves:

1. **Offline half:** process the data and train the models.
2. **Online half:** serve the models, feed them live events and show the results on a dashboard.

Person A built the first half. Person B built the second half. The saved models are the handover point between them.

```
CSV data -> Parquet -> Features -> Trained models  ==>  API <- Kafka/Spark stream
 (Person A, offline)                                      |
                                                          v
                                                  SQLite -> Dashboard
                                                  (Person B, online)
```

---

## 2. Technology Stack

| Area | Tools |
|---|---|
| Language | Python |
| Big data | Apache Spark (PySpark 3.5.3), Spark MLlib, Spark Structured Streaming |
| Storage | HDFS (or local Parquet), SQLite |
| Messaging | Apache Kafka (`kafka-python`) |
| ML tracking | MLflow |
| Backend | FastAPI, Uvicorn, WebSockets |
| Frontend | Streamlit, Plotly |
| Data libraries | Pandas, NumPy, Faker |
| Testing | Pytest, httpx |
| Runtime | Java 11 or 17 (needed by Spark) |

---

## 3. Person A: Data & ML Engineering (the offline pipeline)

**Folders owned:** `archive/`, `spark/`, `infra/`, `mlruns/`, `scripts/`

### What Person A did

**Data acquisition and setup**
- Took the Kaggle *Public Transportation Usage Dataset* in `archive/`.
- Split it chronologically into 80% train, 10% validation and 10% test.
- Chronological means the model is tested on future data, not shuffled data.
- Wrote `infra/setup_hadoop.sh`, `infra/setup_kafka.sh` and `infra/check_infra.py`.
- These set up HDFS and Kafka, and check they're ready before the pipeline runs.

**Step 1: Ingestion (`spark/ingest.py`)**
- Reads the raw CSV.
- Writes it as partitioned Parquet, which is faster and smaller than CSV.
- This is the "map" phase of the pipeline.

**Step 2: Feature engineering (`spark/feature_engineering.py`)**
- Built rolling-window features over 1, 6 and 24 hours.
- The windows use only past rows, so there is no data leakage.
- Added sin/cos encodings for hour, weekday, day of year and month. This lets the model see time as a cycle (23:00 is close to 00:00).
- Added per-city normalisation (z-scores).
- This is the "reduce" phase.

**Step 3: Model training (`spark/train_pipeline.py`)**
- Trained three Spark MLlib regressors:
  - **Fare:** Gradient-Boosted Trees. README target: test RMSE below 1.40.
  - **Occupancy:** Gradient-Boosted Trees. README target: test R² above 0.99.
  - **Delay:** Random Forest.
- Logged all parameters and metrics to **MLflow**, so every experiment can be compared.

**Step 4: Evaluation (`spark/batch_evaluate.py`)**
- Scores the saved models on the held-out test split.
- Writes the results to `evaluation_report.json`.

**Tests written:** `test_ingest.py`, `test_feature_engineering.py`, `test_train_pipeline.py`, `test_check_infra.py`.

### Key points Person A can explain to the professor
- Why time-based splitting and no-leakage windows matter. Without them the scores would look better than real performance.
- Why Spark is used: the data is large, and Spark scales to a cluster.
- Why GBT for fare and occupancy but Random Forest for delay.
- How MLflow makes experiments reproducible.

---

## 4. Person B: Serving, Streaming & Dashboard (the online system)

**Folders and files owned:** `api/`, `stream/`, `dashboard/`, `run.py`, `start.sh`, `start.bat`, `Makefile`

### What Person B did

**Prediction API (`api/`)**
- `predictor.py` loads the trained models once, on first use (lazy loading). It aligns the incoming features with what the model expects.
- `server.py` is a FastAPI app with three endpoints:
  - `POST /predict` for a single prediction.
  - `WS /ws/stream` for a continuous stream of predictions.
  - `GET /health` for a status check.
- Every prediction is saved to SQLite (`predictions.db`). Each row is tagged `real` or `synthetic`, which gives an audit log.

**Live data stream (`stream/`)**
- `synthetic_generator.py` creates realistic fake events. It samples each of the 88 features from the distribution of the training data (`training_stats.json`). It injects about 5% anomalies, such as delay spikes and crowd surges, kept within 3 standard deviations.
- `kafka_producer.py` publishes the events to the Kafka topic `transit_live` at about 10 per second.
- `spark_streaming_predict.py` is a Spark Structured Streaming job. It reads Kafka in micro-batches and sends each batch to the API for prediction.

**Dashboard (`dashboard/`)**
- `data_loader.py` reads the prediction log from SQLite.
- `charts.py` builds 8 Plotly charts.
- `app.py` is the Streamlit page with live KPIs and filters, served on port 8501.

**One-command launcher (`run.py`)**
1. Trains the models if they're missing.
2. Starts the API on port 8000 and waits for the health check to pass.
3. Starts the dashboard and the synthetic stream.
4. Opens the browser.
5. Shuts everything down cleanly on Ctrl+C.

**Tests written:** `test_predictor.py`, `test_kafka_producer.py`, `test_synthetic_generator.py`, `test_dashboard_data_loader.py`.

### Key points Person B can explain to the professor
- Why Kafka sits between the data source and the consumers. It decouples them and handles bursts of events.
- Why models load lazily, and why the API is separate from the training code.
- How the synthetic generator keeps the fake data realistic.
- Why every prediction is logged, which allows monitoring and audit.

---

## 5. Shared Work

| Task | Who |
|---|---|
| Overall architecture and README | Both |
| `tests/test_integration.py` (end-to-end test of the whole pipeline) | Both |
| Agreeing on the model format and feature schema (the 88 columns) | Both. This is the contract between the offline and online halves. |

---

## 6. How the Two Parts Connect

1. Person A's `train_pipeline.py` saves the trained models.
2. Person B's `predictor.py` loads those models.
3. Both sides must use the same feature names and order. Person A defines them in feature engineering, and Person B's generator and API follow them.

---

## 7. Demo Flow (for the presentation)

1. **Person A:** shows the dataset, runs `make ingest`, `make features` and `make train`, then shows the MLflow metrics.
2. **Person B:** runs `python run.py`, then shows the API at `:8000/health` and the live dashboard at `:8501`.
3. **Both:** run `pytest tests/ -v` to show the tests passing.

---

## 8. Limitations and Future Work

- The live stream uses synthetic data, not real transit feeds.
- It runs on a single machine. A real deployment would use a Spark and Kafka cluster.
- The README targets Python 3.11/3.12, but the local `.venv` is Python 3.9. Check this before running.
- Possible next steps: model drift monitoring, automatic retraining, and real-time feeds from transit agencies.
