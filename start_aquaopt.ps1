# AquaOpt One-Command Local Startup Script (Windows PowerShell)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$MysqlBin = "C:\Program Files\MySQL\MySQL Server 8.4\bin"
$DataDir = Join-Path $Root "mysql_data"

Write-Host "=== Starting AquaOpt Local Stack ===" -ForegroundColor Cyan

# 1. Start MySQL 8.4 if not already listening on 3306
$mysqlRunning = Get-Process -Name mysqld -ErrorAction SilentlyContinue
if (-not $mysqlRunning) {
    if (-not (Test-Path $DataDir)) {
        Write-Host "Initializing local MySQL 8.4 data directory..."
        New-Item -ItemType Directory -Force -Path $DataDir | Out-Null
        & "$MysqlBin\mysqld.exe" --initialize-insecure --datadir=$DataDir --console
    }
    Write-Host "Starting MySQL 8.4 on 127.0.0.1:3306..."
    Start-Process -FilePath "$MysqlBin\mysqld.exe" -ArgumentList "--datadir=$DataDir","--port=3306","--bind-address=127.0.0.1" -WindowStyle Hidden
    Start-Sleep -Seconds 4
    & "$MysqlBin\mysql.exe" -h 127.0.0.1 -u root -e "CREATE DATABASE IF NOT EXISTS aquaopt; CREATE USER IF NOT EXISTS 'aquaopt'@'127.0.0.1' IDENTIFIED BY 'aquaopt_demo_2026'; CREATE USER IF NOT EXISTS 'aquaopt'@'localhost' IDENTIFIED BY 'aquaopt_demo_2026'; GRANT ALL PRIVILEGES ON aquaopt.* TO 'aquaopt'@'127.0.0.1'; GRANT ALL PRIVILEGES ON aquaopt.* TO 'aquaopt'@'localhost'; FLUSH PRIVILEGES;"
}

# 2. Start FastAPI Backend
Write-Host "Starting FastAPI Backend on http://127.0.0.1:8000 ..."
Start-Process -FilePath (Join-Path $Root "backend\.venv\Scripts\python.exe") -ArgumentList "-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8000" -WorkingDirectory (Join-Path $Root "backend")

# 3. Start React Vite Frontend
Write-Host "Starting Frontend on http://127.0.0.1:5173 ..."
Start-Process -FilePath "npm.cmd" -ArgumentList "run","dev" -WorkingDirectory (Join-Path $Root "frontend")

Write-Host ""
Write-Host "AquaOpt is starting up!" -ForegroundColor Green
Write-Host "  Frontend UI : http://127.0.0.1:5173"
Write-Host "  Backend API : http://127.0.0.1:8000/docs"
Write-Host "  Demo Admin  : admin / AquaOpt@2026"
Write-Host "  Demo Oper.  : operator / Operator@2026"
