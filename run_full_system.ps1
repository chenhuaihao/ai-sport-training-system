Set-Location $PSScriptRoot
Start-Process "http://127.0.0.1:5000"
.\.venv\Scripts\python.exe backend\app.py
Pause
