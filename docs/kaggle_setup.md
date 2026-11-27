# Kaggle CLI Setup Guide

This guide walks you through installing and configuring the **Kaggle CLI** so that the `scripts/download_data.py` utility can download the required datasets without ever exposing your API token in source code.

---

## 1. Install the Kaggle CLI (Windows)

Open **PowerShell** (or **Command Prompt**) and run:

```powershell
pip install --upgrade kaggle
```

If you receive a *"pip is not recognized"* error, make sure Python is added to your `PATH` environment variable or use the full path to `pip`, e.g. `C:\Python311\Scripts\pip.exe`.

---

## 2. Obtain your Kaggle API token

1. Go to https://www.kaggle.com/account.
2. Click **"Create New API Token"** – a file named `kaggle.json` will be downloaded.
3. Do **not** edit the file; it already contains two fields: `username` and `key`.

---

## 3. Store the token securely

Place the downloaded `kaggle.json` in the standard location for the Kaggle CLI:

```powershell
# Create the .kaggle folder if it does not exist
mkdir "$env:USERPROFILE\.kaggle" -Force

# Move the token there (replace the path if your download folder is different)
move "C:\Users\$env:USERNAME\Downloads\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"
```

### Restrict file permissions (important!)

Run the following one‑liner to ensure only your user account can read the file:

```powershell
icacls "$env:USERPROFILE\.kaggle\kaggle.json" /inheritance:r /grant:r "$env:USERNAME:R"
```

You should see a confirmation like *"processed file\..."*.

---

## 4. Verify the configuration

Execute:

```powershell
kaggle config view
```

The output should list your `username` and `key`. If you see an error, double‑check the file location and permissions.

---

## 5. Using the CLI in the project

The provided `scripts/download_data.py` script automatically checks for the CLI and the credentials before attempting any download. Simply run:

```powershell
python scripts\download_data.py
```

If everything is set up correctly you will see informational messages like:

```
[INFO] Kaggle CLI is installed.
[INFO] Kaggle credentials detected.
[INFO] Downloading Spotify Charts Daily Updated ...
[SUCCESS] Spotify Charts Daily Updated downloaded to 'data/raw/spotify-charts-daily-updated'.
```

---

## 6. Common troubleshooting

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| `kaggle: command not found` | CLI not on PATH | Re‑run the `pip install kaggle` command and restart PowerShell.
| `Authentication error` | Missing or incorrect `kaggle.json` | Ensure the file exists at `%USERPROFILE%\.kaggle\kaggle.json` and contains the correct JSON.
| Permission denied when reading the file | File permissions too open | Run the `icacls` command above to restrict access.
| Dataset download fails with *"404 Not Found"* | Wrong dataset slug | Update `DATASETS` in `scripts/download_data.py` to the correct slug.

---

You are now ready to download the datasets and proceed with the ingestion step of **Milestone 1**.
