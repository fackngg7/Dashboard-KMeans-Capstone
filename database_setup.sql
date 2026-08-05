-- ================================================
-- PostgreSQL Database Setup
-- Dashboard Clustering K-Means
-- ================================================

-- Connect to PostgreSQL as superuser
-- psql -U postgres

-- 1. Create Database
CREATE DATABASE db_ta_clustering
    WITH 
    OWNER = postgres
    ENCODING = 'UTF8'
    LC_COLLATE = 'en_US.UTF-8'
    LC_CTYPE = 'en_US.UTF-8'
    TABLESPACE = pg_default
    CONNECTION LIMIT = -1;

-- 2. Create User (Optional - you can use postgres user)
CREATE USER ta_user WITH PASSWORD 'your_secure_password_here';

-- 3. Grant Privileges
GRANT ALL PRIVILEGES ON DATABASE db_ta_clustering TO ta_user;

-- 4. Connect to the database
\c db_ta_clustering

-- Grant schema privileges
GRANT ALL ON SCHEMA public TO ta_user;

-- 5. Verify connection
SELECT current_database();

-- ================================================
-- After this, update settings.py with:
-- 'NAME': 'db_ta_clustering'
-- 'USER': 'postgres' or 'ta_user'
-- 'PASSWORD': 'your_password'
-- ================================================

-- Then run Django migrations:
-- python manage.py makemigrations
-- python manage.py migrate
