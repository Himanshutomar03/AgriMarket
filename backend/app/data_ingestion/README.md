# Data Ingestion

PostgreSQL is the runtime store for mandi prices. `GET /api/v1/prices` and
`GET /api/v1/prices/daily` read persisted records; `GET /api/v1/prices/live`
is an explicit pass-through to data.gov.in.

The backend runs ingestion every day at 00:30 IST, fetching the previous day's
prices into PostgreSQL. The scheduler starts with the FastAPI application.
Set `DATA_GOV_IN_API_KEY` in the backend environment and keep the PostgreSQL
database available.

To import the archived JSON snapshot into PostgreSQL, run this from the
repository root after applying database migrations:

```powershell
.\.venv\Scripts\python.exe -m backend.app.data_ingestion.import_json_prices data\raw\mandi_prices_27_11_2026.json
```

The JSON file is retained as an archive; it is not used as the runtime price
store.
