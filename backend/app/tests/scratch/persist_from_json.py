"""Compatibility entry point for the archived JSON price importer."""

from backend.app.data_ingestion.import_json_prices import main


if __name__ == "__main__":
    raise SystemExit(main())
