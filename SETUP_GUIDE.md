# Quick Setup Guide

This guide will help you set up the project on a new machine in ~10 minutes.

## Prerequisites Checklist

- [ ] **Python 3.11+** installed (tested with Python 3.13+)
- [ ] **Node.js 18+** installed (tested with Node.js 22+)
- [ ] **PostgreSQL 14+** installed and running (tested with PostgreSQL 18+)
- [ ] **Git** installed

## Step-by-Step Setup

### 1. Clone & Navigate

```bash
git clone <your-repo-url>
cd secondhand-marketplace
```

### 2. Database Setup (2 minutes)

```bash
# Ensure PostgreSQL is running
# Windows: Check Services or Task Manager
# macOS: brew services start postgresql
# Linux: sudo systemctl start postgresql

# Option A: Create database via command line (if psql works without password prompt)
psql -U postgres -c "CREATE DATABASE secondhand_db;"

# Option B: Skip this step - tables will be created automatically when backend starts
# Just ensure PostgreSQL is running and credentials in .env are correct
```

**Note:** The application creates database tables automatically using SQLAlchemy when you first run it.

### 3. Backend Setup (3 minutes)

```bash
cd server

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Setup environment file
# Windows:
copy .env.example .env
# macOS/Linux:
# cp .env.example .env

# IMPORTANT: Edit .env and update DATABASE_URL
# Change: DATABASE_URL=postgresql://username:password@localhost:5432/secondhand_db
# To: DATABASE_URL=postgresql+psycopg2://postgres:YOUR_ACTUAL_PASSWORD@localhost:5432/secondhand_db
# Note the +psycopg2 - this is required for proper driver routing

# Start backend (no migration needed - tables created automatically)
python app.py
```

**Backend should now be running on http://localhost:5000**

**What happens on first run:**
- Database tables are created automatically via SQLAlchemy
- Background scheduler starts for negotiation timeout checks
- Swagger API documentation becomes available at http://localhost:5000/docs

### 4. Frontend Setup (2 minutes)

Open a **NEW terminal** (keep backend running):

```bash
cd secondhand-fe

# Install dependencies
npm install

# Setup environment file
# Windows:
copy .env.example .env
# macOS/Linux:
# cp .env.example .env
# No need to edit - defaults work with localhost:5000 backend

# Start frontend development server
npm run dev
```

**Frontend should now be running on http://localhost:5173**

**Tech used:**
- React 19 with TypeScript
- Vite 7 (fast hot module replacement)
- Tailwind CSS v4
- React Router 7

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

### Backend Issues

**"psycopg installation error" or "pg_config not found"**

The project uses `psycopg[binary]` which should work without compilation. If it fails:

```bash
# The binary version should install without issues
pip install psycopg[binary]==3.2.3

# If still failing on Windows, install Visual C++ Build Tools:
# https://visualstudio.microsoft.com/visual-cpp-build-tools/
```

**"Port 5000 already in use" (common on macOS with AirPlay)**

```bash
# Option 1: Disable AirPlay Receiver in System Preferences

# Option 2: Change Flask port in server/app.py (last line):
# Change: app.run(debug=True)
# To: app.run(debug=True, port=5001)

# Then update frontend .env:
# VITE_API_BASE=http://localhost:5001
```

**"Database connection failed" or "OperationalError"**

```bash
# 1. Check PostgreSQL is running
# Windows: Services → look for PostgreSQL
# macOS: brew services list
# Linux: sudo systemctl status postgresql

# 2. Verify credentials in .env
# Must use: postgresql+psycopg2://postgres:PASSWORD@localhost:5432/secondhand_db
# Note the +psycopg2 part

# 3. Test connection manually
psql -U postgres -d secondhand_db

# 4. If database doesn't exist, create it
psql -U postgres -c "CREATE DATABASE secondhand_db;"
```

**"No module named 'flask_migrate'" but it's installed**

The migrations are not actually used - tables are created via SQLAlchemy automatically. This is normal.

### Frontend Issues

**"npm install fails"**

```bash
# Clear npm cache and reinstall
npm cache clean --force
rm -rf node_modules package-lock.json
npm install

# On Windows, you may need to run terminal as Administrator
```

**Vite errors or blank page**

```bash
# Clear Vite cache
rm -rf node_modules/.vite
npm run dev

# Ensure backend is running on port 5000
# Check browser console for CORS or API errors
```

### Testing Issues

**OTP code not showing**

- The OTP is printed in the **backend terminal** (not frontend)
- Look for a 6-digit code when you request OTP
- Ensure `DEV_MODE=true` in backend `.env`

**CORS errors in browser console**

- Ensure backend is running
- Check `VITE_API_BASE` matches backend URL (default: http://localhost:5000)
- Backend has CORS enabled by default via Flask-CORS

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
