# Database Setup for AIPPro

This directory contains the PostgreSQL database integration for the AIPPro Interview System.

## Quick Setup

### 1. Install PostgreSQL

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install postgresql postgresql-contrib
```

**macOS:**
```bash
brew install postgresql
brew services start postgresql
```

**Windows:**
Download and install from [PostgreSQL official website](https://www.postgresql.org/download/windows/)

### 2. Install Python Dependencies

```bash
pip install -r requirements_db.txt
```

### 3. Setup Database

**Option A: Using the setup script (Linux/macOS)**
```bash
cd db
chmod +x setup_postgres.sh
./setup_postgres.sh
```

**Option B: Manual setup**
```sql
-- Connect to PostgreSQL as superuser
sudo -u postgres psql

-- Create user and database
CREATE USER aippro_user WITH PASSWORD 'aippro_password';
CREATE DATABASE aippro OWNER aippro_user;
GRANT ALL PRIVILEGES ON DATABASE aippro TO aippro_user;

-- Enable UUID extension
\c aippro
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
```

### 4. Configure Environment

Add to your `.env` file:
```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=aippro
DB_USER=aippro_user
DB_PASSWORD=aippro_password
```

### 5. Initialize Database Tables

```bash
python db/init_db.py
```

## Database Schema

The database includes the following main tables:

- **organizations** - Multi-tenant support
- **candidates** - Interview candidates
- **job_descriptions** - Job postings
- **interview_sessions** - Individual interview sessions
- **interview_questions** - Questions asked
- **candidate_responses** - Candidate answers
- **response_grades** - Grades for responses
- **session_results** - Final interview results
- **question_bank** - Reusable questions
- **candidate_similarities** - Similarity scores between candidates

## Usage

The database integration is automatic when available. The system will:

1. Save all interview data to PostgreSQL
2. Build a question bank over time
3. Track candidate performance
4. Enable analytics and reporting

## Database Management

### View Tables
```bash
psql -U aippro_user -d aippro -c "\dt"
```

### Check Interview Sessions
```sql
SELECT 
    s.id,
    c.name as candidate,
    j.title as job,
    s.status,
    s.started_at,
    r.average_grade
FROM interview_sessions s
JOIN candidates c ON s.candidate_id = c.id
JOIN job_descriptions j ON s.job_description_id = j.id
LEFT JOIN session_results r ON s.id = r.session_id
ORDER BY s.started_at DESC;
```

### Export Data
```bash
pg_dump -U aippro_user -d aippro > backup.sql
```

## Migrations

For database schema changes:

```bash
cd db
alembic revision --autogenerate -m "Description of change"
alembic upgrade head
```

## Troubleshooting

### Connection Issues
- Check PostgreSQL is running: `sudo service postgresql status`
- Verify credentials in `.env` file
- Check firewall settings for port 5432

### Permission Issues
- Ensure user has correct privileges: `GRANT ALL ON DATABASE aippro TO aippro_user;`
- Check table ownership: `ALTER TABLE table_name OWNER TO aippro_user;`

### Performance
- Add indexes for frequently queried columns
- Use `VACUUM ANALYZE` periodically
- Monitor with `pg_stat_user_tables`
