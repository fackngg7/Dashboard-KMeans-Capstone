#!/bin/bash
# Setup Script untuk Dashboard Clustering K-Means

echo "=========================================="
echo "Setup Dashboard Clustering K-Means"
echo "=========================================="

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Database migration
echo ""
echo "=========================================="
echo "Database setup:"
echo "1. Make sure PostgreSQL is running"
echo "2. Create database: CREATE DATABASE db_ta_clustering;"
echo "3. Update settings.py with your database credentials"
echo ""
read -p "Press Enter when database is ready..."

# Run migrations
echo "Running migrations..."
python manage.py makemigrations
python manage.py migrate

# Create superuser
echo ""
echo "Creating superuser..."
python manage.py createsuperuser

echo ""
echo "=========================================="
echo "Setup completed successfully!"
echo "Run: python manage.py runserver"
echo "Open: http://127.0.0.1:8000"
echo "=========================================="
