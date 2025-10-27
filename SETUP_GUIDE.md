# Quick Setup Guide

This guide will help you set up the project on a new machine in ~10 minutes.

## Prerequisites Checklist

- [ ] Python 3.11+ installed
- [ ] Node.js 18+ installed
- [ ] PostgreSQL 14+ installed and running
- [ ] Git installed

## Step-by-Step Setup

### 1. Clone & Navigate

```bash
git clone <your-repo-url>
cd second-hand
```

### 2. Database Setup (5 minutes)

```bash
# Start PostgreSQL (if not running)
# Windows: Check Services
# macOS: brew services start postgresql
# Linux: sudo systemctl start postgresql

# Create database
psql -U postgres -c "CREATE DATABASE secondhand_db;"

# Verify database exists
psql -U postgres -l | grep secondhand_db
```

### 3. Backend Setup (3 minutes)

```bash
cd server

# Create virtual environment
python -m venv .venv

# Activate it
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Setup environment
cp .env.example .env

# Edit .env - IMPORTANT: Update DATABASE_URL
# Example: DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/secondhand_db

# Run migrations
flask db upgrade

# Start backend
python app.py
```

**Backend should now be running on http://localhost:5000**

### 4. Frontend Setup (2 minutes)

Open a **NEW terminal**:

```bash
cd secondhand-fe

# Install dependencies
npm install

# Setup environment
cp .env.example .env
# No changes needed if backend is on localhost:5000

# Start frontend
npm run dev
```

**Frontend should now be running on http://localhost:5173**

## Verify Installation

1. Open browser to **http://localhost:5173**
2. You should see the homepage with gradient background
3. Click "Sign In" - should redirect to login page
4. Try registering a new account (OTP will be printed in backend terminal)

## Testing the OTP Flow

1. **Register**: Enter phone number (any format, e.g., +1234567890)
2. **Check backend terminal** for OTP code (6 digits)
3. **Enter OTP** in the verification screen
4. **Complete profile** with your information
5. **Explore**: Upload items, start negotiations, check your profile

## Common Issues

### "psycopg2 installation error"
```bash
# Windows
pip install psycopg2-binary

# macOS with Homebrew
brew install postgresql
pip install psycopg2

# Linux
sudo apt-get install libpq-dev
pip install psycopg2
```

### "Port 5000 already in use" (macOS AirPlay)
```bash
# Change Flask port in app.py:
# app.run(debug=True, port=5001)

# Update frontend .env:
# VITE_API_BASE=http://localhost:5001
```

### "Database connection failed"
```bash
# Test PostgreSQL connection
psql -U postgres

# If password error, update .env with correct password:
# DATABASE_URL=postgresql://postgres:YOUR_ACTUAL_PASSWORD@localhost:5432/secondhand_db
```

### "npm install fails"
```bash
# Clear cache and retry
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
```

## Next Steps

After successful setup:

1. **Read the full [README.md](README.md)** for detailed documentation
2. **Explore the API** at http://localhost:5000/docs
3. **Review the code structure** to understand the architecture
4. **Make your first listing** and test the negotiation flow

## Quick Reference

| Component | URL | Command to Start |
|-----------|-----|------------------|
| Frontend | http://localhost:5173 | `npm run dev` |
| Backend API | http://localhost:5000 | `python app.py` |
| API Docs | http://localhost:5000/docs | (auto-generated) |
| Database | localhost:5432 | `psql -U postgres -d secondhand_db` |

## Need Help?

- Check [README.md](README.md) for full documentation
- Review error logs in terminal
- Ensure all prerequisites are installed
- Verify database is running
- Check that ports 5000 and 5173 are available

---

**Setup complete! 🎉 Happy coding!**
