# ── Run after PostgreSQL installs ─────────────────────────────────────────────
# 1. Add psql to PATH
$pgBin = "C:\Program Files\PostgreSQL\17\bin"
$env:PATH = "$pgBin;$env:PATH"

# 2. Create the database
& "$pgBin\psql.exe" -U postgres -c "CREATE DATABASE agrimarket;" 2>&1

# 3. Run alembic migration
Set-Location "c:\Users\msi india\OneDrive\Desktop\Capstone"
$env:DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/agrimarket"
$env:DATA_GOV_IN_API_KEY = "579b464db66ec23bdd00000154c54d70ce304c536ebee80b646f8f17"
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini revision --autogenerate -m "initial_schema_with_ingestion"
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head

Write-Host "Migration complete!"
