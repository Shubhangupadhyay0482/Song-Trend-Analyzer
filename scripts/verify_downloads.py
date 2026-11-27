#!/usr/bin/env python3
"""scripts/verify_downloads.py

Utility for verifying the integrity and basic quality of the raw Kaggle datasets
downloaded by :pymod:`scripts.download_data`.

The script walks through ``data/raw/`` and for every CSV file it reports:

* **File path** – relative to the project root.
* **File size** (human‑readable).
* **Row count**.
* **Column names** and the inferred pandas dtype for each column.
* **Duplicate rows** – exact row duplicates (all columns match).
* **Missing values** – count per column.
* **track_id checks** – if a ``track_id`` column exists, report duplicate and
  null counts, and state whether the column appears to be a primary key.

The findings are printed to the console and a concise markdown summary is
written to ``reports/dataset_verification_report.md`` for archival purposes.

Usage
-----
```powershell
# From the project root directory
python scripts\verify_downloads.py
```
"""

import os
import sys
from pathlib import Path
import pandas as pd

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def human_readable_size(num_bytes: int) -> str:
    """Convert a byte count into a human‑readable string (B, KB, MB, …)."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if num_bytes < 1024.0:
            return f"{num_bytes:.1f}{unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.1f}PB"


def inspect_csv(csv_path: Path) -> dict:
    """Collect verification metrics for a single CSV file.

    Returns a dictionary with keys suitable for rendering both to the console
    and to a markdown report.
    """
    try:
        df = pd.read_csv(csv_path)
    except Exception as exc:
        return {"error": f"Failed to read CSV: {exc}"}

    # Basic stats
    rows = len(df)
    size = human_readable_size(csv_path.stat().st_size)
    cols = list(df.columns)
    dtypes = {c: str(dt) for c, dt in df.dtypes.items()}

    # Duplicate rows (exact match across all columns)
    dup_rows = df.duplicated().sum()
    dup_examples = None
    if dup_rows:
        dup_examples = df[df.duplicated(keep=False)].head(3)

    # Missing values summary
    missing = df.isnull().sum()
    missing_summary = {c: int(cnt) for c, cnt in missing.items() if cnt > 0}

    # track_id checks (if present)
    track_id_info = None
    if "track_id" in df.columns:
        dup_ids = df["track_id"].duplicated().sum()
        null_ids = df["track_id"].isnull().sum()
        track_id_info = {
            "duplicates": int(dup_ids),
            "nulls": int(null_ids),
            "unique_complete": dup_ids == 0 and null_ids == 0,
        }

    return {
        "path": str(csv_path),
        "size": size,
        "rows": rows,
        "columns": cols,
        "dtypes": dtypes,
        "duplicate_rows": int(dup_rows),
        "duplicate_examples": dup_examples,
        "missing": missing_summary,
        "track_id": track_id_info,
    }


def render_markdown(report: list[dict]) -> str:
    """Create a markdown document summarising the verification results."""
    lines = ["# Dataset Verification Report", ""]
    for entry in report:
        if "error" in entry:
            lines.append(f"## ❌ {entry.get('path', 'Unknown file')}\n")
            lines.append(f"**Error:** {entry['error']}\n")
            continue
        lines.append(f"## ✅ {entry['path']}\n")
        lines.append(f"* **Size:** {entry['size']}  ")
        lines.append(f"* **Rows:** {entry['rows']:,}\n")
        lines.append("### Columns & dtypes")
        for col in entry["columns"]:
            lines.append(f"- {col}: {entry['dtypes'][col]}")
        lines.append("")
        # Missing values
        if entry["missing"]:
            lines.append("### Missing values")
            for col, cnt in entry["missing"].items():
                lines.append(f"- {col}: {cnt:,}")
            lines.append("")
        else:
            lines.append("*No missing values.*\n")
        # Duplicate rows
        if entry["duplicate_rows"]:
            lines.append(f"### Duplicate rows – {entry['duplicate_rows']:,} found")
            if entry["duplicate_examples"] is not None:
                lines.append("```text")
                lines.append(str(entry["duplicate_examples"]).strip())
                lines.append("```")
            lines.append("")
        else:
            lines.append("*No exact duplicate rows.*\n")
        # track_id checks
        if entry.get("track_id"):
            ti = entry["track_id"]
            if ti["unique_complete"]:
                lines.append("* ``track_id`` appears unique and contains no nulls.*\n")
            else:
                lines.append("### ``track_id`` issues")
                lines.append(f"- Duplicates: {ti['duplicates']:,}")
                lines.append(f"- Nulls: {ti['nulls']:,}\n")
        lines.append("---\n")
    return "\n".join(lines)


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    raw_root = project_root / "data" / "raw"
    if not raw_root.is_dir():
        print(f"[ERROR] Raw data directory not found at {raw_root}")
        sys.exit(1)

    csv_files = list(raw_root.rglob("*.csv"))
    if not csv_files:
        print("[WARN] No CSV files found under 'data/raw/'.")
        sys.exit(0)

    report_entries = []
    for csv_path in csv_files:
        print(f"Inspecting {csv_path.relative_to(project_root)} …")
        entry = inspect_csv(csv_path)
        if "error" in entry:
            print(f"  [ERROR] {entry['error']}")
        else:
            print(f"  Rows: {entry['rows']:,}, Size: {entry['size']}")
        report_entries.append(entry)

    # Write markdown report
    reports_dir = project_root / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / "dataset_verification_report.md"
    md_content = render_markdown(report_entries)
    report_path.write_text(md_content, encoding="utf-8")
    print(f"\nVerification markdown report written to {report_path}")


if __name__ == "__main__":
    main()
