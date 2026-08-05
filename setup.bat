@echo off
REM Setup Script untuk Dashboard Clustering K-Means (Windows)

echo ==========================================
echo Setup Dashboard Clustering K-Means
echo ==========================================

REM Create virtual environment
echo Creating virtual environment...
python -m venv venv

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

REM Database setup info
echo.
echo ==========================================
echo Database setup:
echo 1. Make sure PostgreSQL is running
echo 2. Create database: CREATE DATABASE db_ta_clustering;
echo 3. Update settings.py with your database credentials
echo.
pause

REM Run migrations
echo Running migrations...
python manage.py makemigrations
python manage.py migrate

REM Create superuser
echo.
echo Creating superuser...
python manage.py createsuperuser

echo.
echo ==========================================
echo Setup completed successfully!
echo Run: python manage.py runserver
echo Open: http://127.0.0.1:8000
echo ==========================================
pause
