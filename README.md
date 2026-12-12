# Healthcare Data Insights Workbench

A small Streamlit app for exploring up to three healthcare CSVs through four tabs: Upload, Member Data, Claims Data, and Plans Data.

## Reusable project setup

This repository is designed as a reusable starter: keep the app code and configuration under version control, then upload each organization's CSVs at runtime. New data files, local secrets, and virtual environments are ignored by default; the synthetic demo assets listed below are explicit exceptions.

After cloning the repository, open PowerShell in the project folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The app opens at `http://localhost:8501` by default.

## Run locally

1. Create and activate a Python virtual environment.
2. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Start the app:

   ```powershell
   streamlit run app.py
   ```

4. Upload one or more CSV files in the Upload tab.

## Expected files and data

- **Member CSV:** `Member_ID`, `Age`, `Sex` (displayed in the app as Gender), `State`, `Plan_ID`, enrollment dates, employment status, and chronic condition.
- **Claims CSV:** claim identifiers, member and plan IDs, service/received/processed dates, claim type/status, provider, denial reason, and amount fields.
- **Plans CSV:** plan ID/name/type/metal level, monthly premium, deductible, out-of-pocket maximum, copays, and coinsurance.

The app supports missing optional fields and explains when a visualization cannot be created from the uploaded columns. Blank member enrollment end dates are treated as January 1, 2999 for monthly active-enrollment calculations. The enrollment chart also distinguishes new starts from active members at month-end.

## Privacy and storage

Uploaded CSVs are parsed in memory for the active Streamlit session. The app does not write uploaded files to disk, send them to an LLM, or call an external data service. The Upload tab uses a redacted preview for direct identifiers. Session data can be lost if the browser session is refreshed or disconnected. Run the app only in an environment approved for the data being analyzed.

## Visual design

The UI uses a light blue and purple palette, interactive Plotly charts, compact summary metrics, and concise data-quality messages.

## Bundled synthetic sample files

The repository includes synthetic sample data for demonstrations:

- `sample_data/`: member, claims, and plans CSVs plus the question workbook.
- `sample_data/context/`: supporting context PDFs for each dataset.
- `project_docs/`: the project prompt document.

These files are synthetic demonstration data. They are not loaded automatically; select them from the Upload tab when you want to explore the sample dashboards.
