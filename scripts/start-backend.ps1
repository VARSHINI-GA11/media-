Set-Location "$PSScriptRoot\..\backend"
if (-not (Test-Path .venv)) {
  python -m venv .venv
}
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python app.py
