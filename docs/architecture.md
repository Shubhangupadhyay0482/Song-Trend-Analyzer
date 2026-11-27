# Project Architecture

The **Song Trend Analyzer** follows a modular, layered architecture that mirrors a typical data‑analytics lifecycle:

```
RAW DATA
   └─> DATA INGESTION (scripts/download_data.py → src/data_loader.py)
         └─> DATA CLEANING & VALIDATION (src/data_cleaner.py, src/validation.py)
               └─> FEATURE ENGINEERING (src/feature_engineering.py)
                     └─> EXPLORATORY & STATISTICAL ANALYSIS (notebooks/*.ipynb, src/statistics.py, src/trend_detection.py)
                           └─> LOAD TO ORACLE FREESQL (sql/01_create_tables.sql, sql/02_load_data.sql)
                                 └─> ANALYTICAL SQL QUERIES (sql/03_analytical_queries.sql, sql/04_create_views.sql)
                                       └─> POWER BI DASHBOARD (powerbi/POWER_BI_GUIDE.md, powerbi/dax_measures.dax)
```

Each layer is self‑contained and can be executed independently, facilitating reproducibility and incremental development.

**Key design principles**

* **Separation of concerns** – ingestion, cleaning, feature creation, and analysis are split into distinct modules.
* **Reusability** – functions are pure where possible and exported via `src/__init__.py` for easy import in notebooks or the pipeline script.
* **Scalability** – the pipeline works on a *medium* dataset (~2–3 M rows) but can be scaled to larger volumes by swapping the CSV loader with a chunked loader or Spark without changing downstream code.
* **Portability** – all scripts run on Windows, macOS, and Linux. The only external dependency is Oracle FreeSQL, which can be accessed through its browser UI or the free REST API.
* **Transparency** – every transformation writes a snapshot to `data/processed/` and logs a data‑quality report in `reports/`.

The architecture diagram is provided in `docs/architecture_diagram.mmd` (Mermaid source) and can be rendered in the Antigravity UI.

