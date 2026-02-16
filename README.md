```md
# API 6A AI CAD Generator (Local) — Prompt → Dataset → CAD → STEP

This project generates 3D CAD parts (Bonnet / Flange / Spool) from a simple text prompt using:
- Local LLM parsing (Ollama + LLaMA3) + fallback regex parser
- CSV dataset lookup (local)
- CadQuery parametric modeling
- STEP export (NX compatible)
- Optional Tkinter UI (desktop)

✅ 100% local/offline possible (after model download)  
✅ STEP output opens in Siemens NX (File → Import → STEP)

---

## 1) Tech Stack

- **Python**: 3.10+ (3.11 works)
- **LLM (Local)**: Ollama + LLaMA3
- **CAD**: CadQuery (OpenCascade)
- **Dataset**: CSV (`data/api6a.csv`)
- **UI**: Tkinter (built-in with Python)

---

## 2) Folder Structure (Expected)

```

select_api6a_ai_bonnet/
│
├── main.py
├── requirements.txt
├── README.md
│
├── data/
│   ├── api6a.csv
│   └── batch_jobs.csv
│
├── model/
│   ├── bonnet.py
│   ├── flange.py
│   ├── spool.py
│   └── **init**.py
│
└── ui/
├── app.py
└── **init**.py

````

---

## 3) What the Project Does (Workflow)

1) You type a prompt like:
   - `Generate API 6A bonnet 3-1/16 10k PSI`
   - `Generate API 6A flange 3-1/16 10k PSI`
   - `Generate API 6A spool 3-1/16 10k PSI`

2) The system extracts:
   - **part** (bonnet / flange / spool)
   - **size** (3-1/16 → 3.0625)
   - **pressure** (10k → 10000)

3) It looks up the matching row in `data/api6a.csv`

4) It builds a parametric CAD model using CadQuery

5) Exports a unique STEP file:
   - `bonnet_3_0625_10000_20260211_153010.step`

6) You import it into NX

---

## 4) Requirements Installation (on any PC)

### Step A — Install Python
Install Python 3.10+ and ensure **Add Python to PATH** is checked.

Verify:
```powershell
python --version
````

### Step B — Create & Activate Virtual Environment

Open PowerShell in project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then activate again.

### Step C — Install Python Libraries

```powershell
pip install -r requirements.txt
```

If you do not have requirements.txt, install manually:

```powershell
pip install cadquery pandas ollama
```

---

## 5) Install Ollama + LLaMA3 (Local LLM)

### Step A — Install Ollama

Download and install from:
[https://ollama.com/download](https://ollama.com/download)

### Step B — Check if Ollama command works

In a NEW terminal:

```powershell
ollama --version
```

### If you get error:

> `ollama : The term 'ollama' is not recognized...`

It means Ollama is installed but NOT added to PATH.

✅ Fix it using full path (example path on Windows):

```powershell
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" --version
```

Find the exe if needed:

```powershell
Get-ChildItem -Path $env:LOCALAPPDATA -Recurse -Filter ollama.exe -ErrorAction SilentlyContinue | Select-Object -First 5 FullName
```

Typical location:

```
C:\Users\<YOUR_USER>\AppData\Local\Programs\Ollama\ollama.exe
```

### Step C — Add Ollama to PATH (Recommended)

1. Open: **Start → Environment Variables**
2. Edit **Path**
3. Add:

```
C:\Users\<YOUR_USER>\AppData\Local\Programs\Ollama
```

4. Restart terminal
5. Test:

```powershell
ollama --version
```

---

## 6) Download & Run LLaMA3 Model

Download model (once):

```powershell
ollama pull llama3
```

Check models:

```powershell
ollama list
```

Run llama3 in chat mode (optional test):

```powershell
ollama run llama3
```

Exit with:

* `Ctrl + C` (or type `/bye` depending on version)

---

## 7) IMPORTANT: Ollama Server Must Be Running

Your Python code uses:

* `ollama.chat(...)` → requires Ollama running locally.

✅ Usually Ollama runs automatically in background after install.
If Python throws:

> `Failed to connect to Ollama...`

Then start Ollama service by running:

```powershell
ollama serve
```

Keep that terminal open, then run the Python program in another terminal.

---

## 8) Running the Project

### Option A — Run CLI (Command Line)

From project root (venv activated):

```powershell
python main.py
```

Example prompt:

```
Generate API 6A flange 3-1/16 10k PSI
```

Output:

* A new STEP file is created in root folder (unique name each run)

---

### Option B — Run Tkinter UI (Recommended)

From project root (venv activated):

```powershell
python -m ui.app
```

In UI:

* Enter prompt
* Click **Generate STEP**
* Click **Show Supported Sizes** to see dataset combos

---

## 9) Siemens NX Import Steps

In Siemens NX:

1. File → Import → STEP
2. Select generated `.step`
3. Open

---

## 10) Dataset (Very Important)

Your models are generated from:

* `data/api6a.csv`

The dataset must contain rows like:

* part + size + pressure match

Example:

* bonnet,3.0625,10000,...
* flange,3.0625,10000,...
* spool,3.0625,10000,...

If your prompt asks a combo not in CSV, the program will show available combos.

✅ Add new rows ONCE (not repeatedly)
✅ In real production, replace demo dataset with official internal/standard-derived dataset.

---

## 11) Common Errors & Fixes

### Error 1: Wrong file name

You typed:

```powershell
python main.ppy
```

Correct:

```powershell
python main.py
```

### Error 2: Ollama connection error

> Failed to connect to Ollama

Fix:

* Ensure Ollama installed
* Ensure model exists: `ollama list`
* Start server: `ollama serve`

### Error 3: `ollama` not recognized

Fix:

* Use full path:

```powershell
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" list
```

* Or add to PATH and restart terminal

### Error 4: CSV match not found

> No CSV match for size=X pressure=Y

Fix:

* Add the missing combo row in `data/api6a.csv`
* Or use one of supported combos (UI button shows)

---

## 12) Running on Another PC (Quick Checklist)

On the other PC:

1. Copy the entire project folder
2. Install Python 3.10+
3. Create venv and activate:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

4. Install requirements:

```powershell
pip install -r requirements.txt
```

5. Install Ollama
6. Pull model:

```powershell
ollama pull llama3
```

7. Start server if needed:

```powershell
ollama serve
```

8. Run UI:

```powershell
python -m ui.app
```
You can use any of these:

2-1/16" 10K
Generate API 6A bonnet 2-1/16 10k PSI

3-1/16" 10K
Generate API 6A bonnet 3-1/16 10k PSI

4-1/16" 5K
Generate API 6A bonnet 4-1/16 5k PSI

2-9/16" 5K
Generate API 6A bonnet 2-9/16 5k PSI

1-13/16" 10K
Generate API 6A bonnet 1-13/16 10k PSI

2-7/8" 15K
Generate API 6A bonnet 2-7/8 15k PSI

3-1/2" 5K
Generate API 6A bonnet 3-1/2 5k PSI

4-1/2" 10K
Generate API 6A bonnet 4-1/2 10k PSI

5-1/8" 5K
Generate API 6A bonnet 5-1/8 5k PSI

🟢 FLANGE – Valid Prompts
2-1/16" 10K
Generate API 6A flange 2-1/16 10k PSI

3-1/16" 10K
Generate API 6A flange 3-1/16 10k PSI

4-1/16" 5K
Generate API 6A flange 4-1/16 5k PSI

2-9/16" 5K
Generate API 6A flange 2-9/16 5k PSI

🟣 SPOOL – Valid Prompts
2-1/16" 10K
Generate API 6A spool 2-1/16 10k PSI

3-1/16" 10K
Generate API 6A spool 3-1/16 10k PSI

4-1/16" 5K
Generate API 6A spool 4-1/16 5k PSI




---

## 13) Notes (Production Readiness)

This project is an AI-assisted CAD automation system.

* AI interprets the user intent (part/size/pressure)
* Dataset ensures controlled engineering dimensions
* CAD library generates accurate 1:1 solids
* STEP makes it portable to NX

To make this production-grade for real API 6A:

* Replace demo dataset with official/approved dimensional dataset
* Add validation checks and approval process
* Expand part families (valve body, stems, seats, etc.)


& "C:\Users\WHF-BH-EX04\AppData\Local\Programs\Ollama\ollama.exe" serve


