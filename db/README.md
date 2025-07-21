# AIPPro Database Setup Guide

This directory contains the PostgreSQL database integration for the AIPPro Interview System.

## Quick Setup (Recommended)

For new installations, simply run from the project root:

```bash
python setup_db.py
```

This automated setup will:
- Test database connectivity
- Check if database exists 
- Run migrations if database exists, or create fresh tables if not
- Set up default organization and sample questions
- Validate the setup

## Prerequisites

1. **PostgreSQL Server**: Ensure PostgreSQL is installed and running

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

2. **Python Dependencies**: Install required packages
```bash
pip install -r requirements_db.txt
```

3. **Database Created**: Create an empty database for AIPPro
4. **Environment Variables**: Set these in your `.env` file:

```bash
DB_HOST=localhost
DB_PORT=5432
DB_NAME=aippro
DB_USER=your_username
DB_PASSWORD=your_password
```

## Setup Options

### Fresh Installation
For brand new deployments:
```bash
python setup_db.py --fresh
```

### Existing Database
For updating existing databases:
```bash
python setup_db.py
```

### Migration Only
To only run database migrations:
```bash
python setup_db.py --migrate-only
```

### Validation Only
To only validate database setup:
```bash
python setup_db.py --validate-only
```

## Manual Setup (Advanced)

**Option A: Using the setup script (Linux/macOS)**
```bash
cd db
chmod +x setup_postgres.sh
./setup_postgres.sh
```

**Option B: Manual database creation**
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

**Option C: Manual table creation**
If you prefer manual control:

1. **Create Database Tables**:
```bash
cd db
alembic upgrade head
```

2. **Initialize Data**:
```bash
python -m db.init_db
```

## Database Schema

The database includes these main tables:
- `organizations` - Multi-tenant organizations
- `candidates` - Interview candidates
- `job_descriptions` - Job postings
- `interview_sessions` - Interview sessions
- `interview_questions` - Questions asked during interviews
- `candidate_responses` - Candidate answers
- `response_grades` - Grading results
- `session_results` - Final interview results
- `question_bank` - Question repository
- `candidate_similarities` - Candidate comparison data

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

### Common Issues

1. **Connection Failed**
   - Check PostgreSQL is running: `sudo systemctl status postgresql`
   - Verify credentials in `.env` file
   - Test connection: `psql -h localhost -U username -d database_name`

2. **Permission Denied**
   - Ensure database user has CREATE, DROP, INSERT, UPDATE, DELETE permissions
   - Grant permissions: `GRANT ALL PRIVILEGES ON DATABASE database_name TO username;`

3. **Migration Errors**
   - Check for conflicting database schema
   - Consider fresh installation: `python setup_db.py --fresh`

4. **Missing Tables**
   - Run validation: `python setup_db.py --validate-only`
   - If validation fails, run: `python setup_db.py --fresh`

### Connection Issues
- Check PostgreSQL is running: `sudo service postgresql status`
- Verify credentials in `.env` file
- Check firewall settings for port 5432

### Permission Issues
- Ensure user has correct privileges: `GRANT ALL ON DATABASE aippro TO aippro_user;`
- Check table ownership: `ALTER TABLE table_name OWNER TO aippro_user;`

### Logs

Setup logs are saved to `setup_db.log` for debugging.

### Performance
- Add indexes for frequently queried columns
- Use `VACUUM ANALYZE` periodically
- Monitor with `pg_stat_user_tables`

## Production Deployment

For production deployments:

1. **Backup Strategy**: Set up regular database backups
2. **Migration Testing**: Test migrations on staging environment first
3. **Monitoring**: Set up database monitoring and alerts
4. **Performance**: Consider database tuning for your workload

## Environment-Specific Setup

### Development
```bash
# Use local PostgreSQL
export DB_HOST=localhost
export DB_PORT=5432
python setup_db.py
```

### Docker
```bash
# Use containerized PostgreSQL  
export DB_HOST=db
export DB_PORT=5432
python setup_db.py
```

### Production
```bash
# Use managed database service
export DB_HOST=your-db-host.amazonaws.com
export DB_PORT=5432
python setup_db.py
```

## Need Help?

If you encounter issues:
1. Check the logs in `setup_db.log`
2. Verify your environment variables
3. Test database connectivity manually
4. Consider using `--fresh` flag for clean slate
