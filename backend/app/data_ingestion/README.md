# Data Ingestion

Use this package for mandi feeds, CSV importers, and data normalization pipelines.

The daily mandi prices endpoint fetches data.gov.in's "Current Daily Price of
Various Commodities from Various Markets (Mandi)" resource. Set
`DATA_GOV_IN_API_KEY` in the backend environment, then call
`GET /api/v1/prices`. The endpoint accepts `limit`, `offset`, `state`,
`district`, `market`, `commodity`, and `arrival_date` query parameters.
