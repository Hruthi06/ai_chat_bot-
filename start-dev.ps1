# MathGenius AI — Local Development Launcher (Windows PowerShell)
# Starts both the FastAPI backend (port 8000) and Vite frontend (port 5173).

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting MathGenius AI..." -ForegroundColor Cyan

# Start Backend in a new PowerShell window
$BackendCmd = "cd '$RootDir\backend'; if (Test-Path 'venv\Scripts\Activate.ps1') { .\venv\Scripts\Activate.ps1 }; uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $BackendCmd

# Start Frontend in a new PowerShell window
$FrontendCmd = "cd '$RootDir\frontend'; npm run dev"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $FrontendCmd

Write-Host "Backend API:  http://127.0.0.1:8000 (Docs: http://127.0.0.1:8000/docs)" -ForegroundColor Green
Write-Host "Frontend App: http://localhost:5173" -ForegroundColor Green
