@echo off
setlocal

if not exist .venv (
  echo Virtual environment not found. Please run install.bat first.
  exit /b 1
)

call .venv\Scripts\activate
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
