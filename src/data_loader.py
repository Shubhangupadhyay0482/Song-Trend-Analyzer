"""src/data_loader.py
Utility functions for loading CSV datasets, inspecting their schema, and generating summary reports.
"""
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any

def load_csv(path: Path, **read_kwargs) -> pd.DataFrame:
    """Load a CSV file into a DataFrame.

    Args:
        path: Path to the CSV file.
        **read_kwargs: Additional arguments for ``pd.read_csv``.
    Returns:
        pandas.DataFrame.
    """
    if not path.is_file():
        raise FileNotFoundError(f"CSV file not found: {path}")
    try:
        df = pd.read_csv(path, encoding='utf-8', **read_kwargs)
    except UnicodeDecodeError:
        df = pd.read_csv(path, encoding='latin1', **read_kwargs)
    return df

def inspect_schema(df: pd.DataFrame) -> Dict[str, Any]:
    """Return basic schema information for a DataFrame.
    Includes column list, dtypes, row/col counts, missing values per column, and duplicate rows.
    """
    return {
        "columns": list(df.columns),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "num_rows": int(df.shape[0]),
        "num_columns": int(df.shape[1]),
        "missing": {col: int(df[col].isna().sum()) for col in df.columns},
        "duplicate_rows": int(df.duplicated().sum()),
    }

def validate_required_columns(df: pd.DataFrame, required: List[str]) -> List[str]:
    """Return a list of required columns that are missing from the DataFrame."""
    return [col for col in required if col not in df.columns]

def check_track_id(df: pd.DataFrame, id_column: str = "track_id") -> Dict[str, Any]:
    """Assess presence, missing count and duplicate count of a track identifier column."""
    if id_column not in df.columns:
        return {"present": False, "missing": None, "duplicate": None}
    missing = int(df[id_column].isna().sum())
    duplicate = int(df[id_column].duplicated().sum())
    return {"present": True, "missing": missing, "duplicate": duplicate}

def generate_summary(name: str, path: Path, df: pd.DataFrame, required_cols: List[str], id_column: str = "track_id") -> str:
    """Create a markdown summary for a dataset.
    Parameters
    ----------
    name: Human‑readable dataset name.
    path: File path.
    df: Loaded DataFrame.
    required_cols: Columns the project expects.
    id_column: Identifier column to check.
    """
    schema = inspect_schema(df)
    missing_required = validate_required_columns(df, required_cols)
    track_info = check_track_id(df, id_column)
    lines = [
        f"## {name}",
        f"**File**: `{path}`",
        f"**Size**: {path.stat().st_size/1024:.2f} KB",
        f"**Rows**: {schema['num_rows']:,}",
        f"**Columns**: {schema['num_columns']}",
        "",
        "### Columns",
    ]
    for col in schema["columns"]:
        lines.append(f"- `{col}`: {schema['dtypes'][col]}, missing {schema['missing'][col]}")
    lines.extend([
        f"\n**Duplicate rows**: {schema['duplicate_rows']}",
        "\n### Required‑column check",
    ])
    if missing_required:
        lines.append(f"- Missing required columns: {', '.join(missing_required)}")
    else:
        lines.append("- All required columns are present.")
    lines.append("\n### Track identifier assessment")
    if not track_info["present"]:
        lines.append(f"- Column `{id_column}` not found.")
    else:
        lines.append(f"- Missing `{id_column}` values: {track_info['missing']}")
        lines.append(f"- Duplicate `{id_column}` values: {track_info['duplicate']}")
    return "\n".join(lines)

def write_report(report: str, report_path: Path) -> None:
    """Write *report* to *report_path*, creating parent directories as needed."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding='utf-8')

