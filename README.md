# SunStripe BESS Sizing & Validation Tool (v1)

A Streamlit web version of the **BESS validation workbook**:

- Input, Dropdown Data, Data Collection, BirdsEye, Duty Cycle, RTE and Summary. Every formula is copied from the workbook, and the cell references are in the code comments.
- **Design Sizing → Overbuild:** finds the beginning-of-life (BOL) energy automatically, instead of stepping it up by hand.
- **Report Generator:** produces the SunStripe sizing report (Word/PDF) and the preliminary SLD from the results.
- Login is controlled by **Streamlit Secrets**. The Data Collection tab is restricted to the data administrators.

Version 1 does not include the Aux_site estimation sheet or **augmentation** (augmentation is planned for v2).

---

## 1. Repository layout

```
app.py                      entry point: login gate + page navigation
core/
  engine.py                 workbook formulas (BirdsEye, DutyCycle, RTE, Summary)
  sizing.py                 Overbuild loop (container / 1 MWh / exact step)
  data.py                   library loading + cascading drop-down logic (Dropdown_Data)
  auth.py                   login, session timeout, Data Collection re-authentication
  state.py                  inputs, confirmation, results (session)
  ui.py                     SunStripe styling, KPI tiles, tables, charts
  export.py                 Excel export of all tabs
  report_adapter.py         passes results to the report engine
views/                      one file per tab
data/                       libraries (data admins edit these in GitHub)
  containers.csv  pcs.csv  soh_curves.csv  defaults.json
report_engine/              SunStripe report + SLD generator (scripts + Word template)
tools/
  make_hash.py              creates passcode hashes for Secrets
  import_workbook.py        rebuilds data/*.csv from a validation workbook
tests/                      regression tests against the workbook (run on every push)
.streamlit/config.toml      theme
.streamlit/secrets.toml.example
requirements.txt  packages.txt
```

## 2. Put it on GitHub

1. Create a **private** repository, for example `sunstripe/bess-sizing-tool`.
2. Upload the contents of this folder, either by drag-and-drop in GitHub or with:
   ```bash
   git init && git add . && git commit -m "BESS sizing tool v1"
   git branch -M main
   git remote add origin https://github.com/<org>/bess-sizing-tool.git
   git push -u origin main
   ```
3. Under **Settings → Collaborators**, give write access only to yourself and your manager.
4. Never commit `.streamlit/secrets.toml` or the confidential validation workbook. `.gitignore` already excludes both.

## 3. Deploy on Streamlit Community Cloud

1. Go to share.streamlit.io and choose **Create app → From existing repo**.
2. Select the repository, branch `main` and main file `app.py`.
3. Under **Advanced settings → Python version**, choose 3.11 or 3.12.
4. **Secrets:** paste your `[auth]` block (see section 4).
5. Click **Deploy**. Every later push to `main` redeploys automatically in about 1–2 minutes.

`packages.txt` installs these system tools:

| Package | Purpose |
|---|---|
| `librsvg2-bin` | Converts the SLD drawing to an image and a PDF (required) |
| `poppler-utils` | PDF utilities |
| `libreoffice-writer` | PDF version of the report and table-of-contents page numbers |

LibreOffice adds a few minutes to the first deployment. If you remove that line, the tool still produces the Word report; open it in Word and save as PDF.

On the cloud the SLD PDF contains sheet 1 (the drawing). Sheets 2–5 (equipment, holds, protection, calculations) are delivered in the `_Schedules.xlsx` file.

## 4. Set up users (Streamlit Secrets)

1. Create a hash for each passcode, on your own computer:
   ```bash
   python tools/make_hash.py        # asks for the passcode twice and prints pbkdf2_sha256$...
   ```
2. Copy `.streamlit/secrets.toml.example`, replace the emails and paste in the hashes:
   - `hash` is the login passcode.
   - `admin_hash` is a **second** passcode, needed only to open Data Collection.
   - `data_admins` lists the emails allowed on Data Collection (you and your manager).
3. Paste the result into **App → Settings → Secrets**.

To add or remove a user, edit Secrets. No code change is needed.

Security behaviour:

- Five failed logins lock that browser session for 15 minutes.
- Sessions expire after 60 minutes without activity.
- The Data Collection unlock lasts 15 minutes. Three failed admin attempts lock it for 30 minutes.

## 5. Maintain the libraries (data admins)

**Option A — edit in GitHub:** open `data/containers.csv`, `data/pcs.csv` or `data/soh_curves.csv` and commit.

**Option B — import from a validation workbook:** run this locally, check the diff, then commit:
```bash
python tools/import_workbook.py "BESS_Validation.xlsx"            # libraries only
python tools/import_workbook.py "BESS_Validation.xlsx" --defaults  # also replaces the default project
```

`soh_curves.csv` is in long format, one row per curve per year:
`curve_id, cycles_per_day, c_rate, vendor, note, year, soh` (SOH in p.u., e.g. 0.9683).

- The Input tab filters curves by **cycles per day**, then **C-rate**, then **vendor**, as in the workbook.
- If the same cycles/C-rate/vendor combination appears twice, the first curve is used (as Excel's XMATCH does).

After every push, the GitHub Action runs `pytest`. It checks the CSV files and confirms the calculation still matches the workbook. A red ✗ on the commit means something needs fixing before you rely on the deployed app.

## 6. How the tool is used

1. **Input:** enter the project details, losses, aux and safety values.
   - Select the container, PCS and SOH curve from the libraries, or choose **Custom** to enter your own.
   - A custom SOH table gets one row per year, from Year 0 to the project life.
2. **Summarize inputs:** a pop-up lists every input with checks.
   - Choose **Confirm & run calculation**. **Run calculation** stays disabled until the summary is confirmed.
3. **Design Sizing → Overbuild:**
   - Set design year N (Year 0 = BOL) and the search step: whole container (recommended), 1 MWh, or exact.
   - The tool raises BOL until the net POI energy in year N is at least the required energy, then checks every year from 0 to N.
   - **Apply to Input & run all tabs** writes the BOL back to Input and recalculates everything.
4. **BirdsEye / Duty Cycle / RTE / Summary:** results, charts and tables. Summary exports every tab to Excel.
5. **Report Generator:**
   - Edit the document and site fields, pick the datasheet entries for the battery and PCS, then click **Generate**.
   - You can download the Word/PDF report, the SLD (PDF, SVG, DXF), the schedules workbook and the report input workbook.

Use **Save project (.json)** and **Load project** in the sidebar to keep and reopen designs.

## 7. Matching the workbook

`tests/test_engine.py` compares the tool with the cached values of the validation workbook (Chile case). It covers every cell of:

- BirdsEye A:R and the site-aux block;
- DutyCycle A:S;
- RTE rows 18–38;
- Summary I:U;
- the Summary header.

The tolerance is 1e-6. Run the tests locally with:
```bash
pip install -r requirements.txt
python -m pytest -q
streamlit run app.py          # local run needs .streamlit/secrets.toml
```

The tool reproduces these workbook behaviours exactly and flags them on screen:

- **DutyCycle:** the annual cycles column uses days per year (365), while the BoL capacity and EoL threshold use cycles per day. Annual aux is for one container.
- **BirdsEye site-aux block:** Net POI includes container aux, but the EoL threshold does not. "Reached EOL" can therefore show TRUE early.
- **Summary "Total AC Power":** = container MWh ÷ hours × containers. It is not the installed PCS MVA.
- **Missing SOH years:** shown as "SOH NOT PROVIDED" instead of #VALUE!.

## 8. Roadmap — v2

- **Augmentation:** add containers in later years (trigger rules, augmentation schedule and cost).
- Aux_site estimation sheet.
- Datasheet upload and parsing for the report appendix.
