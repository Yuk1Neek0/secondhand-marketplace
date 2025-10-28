# Secondhand Marketplace

A modern secondhand marketplace platform with OTP authentication, negotiation system, and breach tracking.

## Features

- 📱 **OTP Authentication** - Passwordless phone-based login
- 💬 **Smart Negotiations** - Time-bound Q&A system between buyers and sellers
- 📊 **Breach History Tracking** - Transparent timeout records for user reputation
- 🖼️ **Item Listings** - Create and manage listings with images
- 🔒 **Protected Routes** - Secure user-specific pages
- ⚡ **Real-time Updates** - Background jobs for automatic negotiation timeouts

## Tech Stack

### Backend
- **Python 3.11+** with Flask 3.0
- **PostgreSQL** database
- **Flask-JWT-Extended** for authentication
- **Flask-Smorest** for REST API with Swagger documentation
- **SQLAlchemy 2.0** ORM
- **Flask-Migrate** for database migrations
- **APScheduler** for background jobs
- **psycopg** - Modern PostgreSQL driver (Python 3.13+ compatible)

### Frontend
- **React 19** with TypeScript
- **Vite 7** build tool
- **React Router 7** for navigation
- **Tailwind CSS v4** for styling
- **Native Fetch API** for HTTP requests

## Prerequisites

Before setting up, ensure you have:

- **Python 3.11+** installed ([Download](https://www.python.org/downloads/))
  - Tested with Python 3.13+
- **Node.js 18+** and npm installed ([Download](https://nodejs.org/))
  - Tested with Node.js 22+
- **PostgreSQL 14+** installed and running ([Download](https://www.postgresql.org/download/))
  - Tested with PostgreSQL 18+
- **Git** installed ([Download](https://git-scm.com/downloads))

## Setup Instructions

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd second-hand
```

### 2. Database Setup

#### Option A: Manual Database Creation

```bash
# Login to PostgreSQL (will prompt for password)
psql -U postgres

# Create database
CREATE DATABASE secondhand_db;

# Create user (optional, for better security)
CREATE USER secondhand_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE secondhand_db TO secondhand_user;

# Exit psql
\q
```

#### Option B: Automatic Database Creation (Recommended)

The database tables will be created automatically when you first run the application. Just ensure PostgreSQL is running and the DATABASE_URL in `.env` is correct.

### 3. Backend Setup

```bash
# Navigate to backend directory
cd server

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment variables template (Windows)
copy .env.example .env
# On macOS/Linux:
# cp .env.example .env

# Edit .env file with your configuration
# IMPORTANT: Update DATABASE_URL with your PostgreSQL credentials
# For psycopg (modern driver):
# DATABASE_URL=postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/secondhand_db
```

**Important Notes:**
- The `.env.example` uses `postgresql://` but the actual `.env` should use `postgresql+psycopg2://` for compatibility
- Replace `YOUR_PASSWORD` with your actual PostgreSQL password
- Flask-Migrate is installed but database tables are created automatically via SQLAlchemy

#### Start Backend Server

```bash
# Make sure you're in the server directory with venv activated
python app.py

# The server will start on http://localhost:5000
# Database tables will be created automatically on first run
```

### 4. Frontend Setup

```bash
# Open a new terminal and navigate to frontend directory
cd secondhand-fe

# Install dependencies
npm install

# Copy environment variables template
# On Windows:
copy .env.example .env
# On macOS/Linux:
# cp .env.example .env

# No need to edit .env - defaults point to localhost:5000
```

#### Start Frontend Development Server

```bash
npm run dev

# The app will start on http://localhost:5173
```

**Note:** The frontend uses Vite 7 with React 19, which provides hot module replacement (HMR) for fast development.

## Project Structure

```
second-hand/
├── server/                    # Backend (Flask)
│   ├── models/               # Database models
│   │   ├── user.py          # User model
│   │   ├── listing.py       # Listing model
│   │   ├── negotiation.py   # Negotiation model
│   │   ├── question.py      # Question model
│   │   ├── answer.py        # Answer model
│   │   └── event.py         # Event tracking model
│   ├── resources/           # API endpoints
│   │   ├── auth.py          # OTP authentication
│   │   ├── listings.py      # Listing CRUD
│   │   ├── negotiations.py  # Negotiation management
│   │   └── user.py          # User profile & breach history
│   ├── jobs/                # Background jobs
│   │   └── checks.py        # Timeout checking jobs
│   ├── migrations/          # Database migrations
│   ├── app.py              # Main Flask app
│   ├── extensions.py       # Flask extensions
│   └── requirements.txt    # Python dependencies
│
└── secondhand-fe/            # Frontend (React)
    ├── src/
    │   ├── components/      # Reusable components
    │   │   ├── UserMenu.tsx
    │   │   └── BreachHistoryPanel.tsx
    │   ├── pages/           # Page components
    │   │   ├── HomePage.tsx
    │   │   ├── LoginPage.tsx
    │   │   ├── RegisterPage.tsx
    │   │   ├── ListingDetailPage.tsx
    │   │   ├── MyItemsPage.tsx
    │   │   ├── MyNegotiationsPage.tsx
    │   │   └── MyProfilePage.tsx
    │   ├── api.ts           # API client
    │   ├── types.ts         # TypeScript types
    │   └── App.jsx          # Main app component
    └── package.json         # Node dependencies

```

## Environment Variables

### Backend (.env)

```bash
# Database Configuration
# IMPORTANT: Use postgresql+psycopg2:// for proper driver routing
DATABASE_URL=postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/secondhand_db

# JWT Secret Key (generate a random string for production)
JWT_SECRET_KEY=your-super-secret-jwt-key-change-this-in-production

# Development Mode (prints OTP to console)
DEV_MODE=true

# Server Configuration
FLASK_APP=app.py
FLASK_ENV=development
```

### Frontend (.env)

```bash
# API Base URL
VITE_API_BASE=http://localhost:5000

# Auth Endpoints (configured in backend routes)
VITE_AUTH_OTP_PATH=/auth/otp/request
VITE_AUTH_VERIFY_PATH=/auth/otp/verify
```

## API Documentation

Once the backend is running, visit:
- **Swagger UI**: http://localhost:5000/docs

## Key Features Explained

### 1. OTP Authentication
- Users log in with phone number only (no passwords)
- 6-digit OTP sent (printed to console in dev mode)
- OTP expires after 5 minutes
- JWT tokens expire after 24 hours

### 2. Negotiation System
- Buyers ask 1-5 questions about items
- Sellers have 24 hours to answer (deadline: 23:59 next day UTC)
- Buyers have 24 hours to accept/reject after receiving answers
- Automatic timeout tracking via background jobs

### 3. Breach History
- Tracks when users fail to respond in time
- Two breach types:
  - **Seller Timeout**: Failed to answer questions
  - **Buyer Timeout**: Failed to make decision
- Visible on user profiles for transparency
- No item details shown (privacy protection)

### 4. Background Jobs
- Runs every 60 seconds
- Checks for expired seller deadlines
- Checks for expired buyer deadlines
- Auto-closes negotiations and deactivates listings

## Development Workflow

### Making Database Changes

```bash
# After modifying models, create a migration
flask db migrate -m "Description of changes"

# Apply the migration
flask db upgrade
```

### Running Tests

```bash
# Backend tests (if implemented)
cd server
pytest

# Frontend tests (if implemented)
cd secondhand-fe
npm test
```

## Production Deployment

### Important Changes for Production:

1. **Change JWT_SECRET_KEY** to a strong random string
2. **Set DEV_MODE=false** in backend .env
3. **Use HTTPS** for all connections
4. **Set up proper OTP delivery** (SMS service like Twilio)
5. **Configure CORS** properly in Flask
6. **Use environment variables** for all secrets
7. **Set up database backups**
8. **Use production-grade database** (not SQLite)

### Recommended Production Stack:
- **Backend**: Gunicorn + Nginx
- **Frontend**: Build with `npm run build`, serve with Nginx
- **Database**: PostgreSQL with connection pooling
- **Deployment**: Docker containers or cloud platforms (AWS, Heroku, Railway)

## Troubleshooting

### Database Connection Errors

**Error: "psycopg.OperationalError: connection failed"**
```bash
# 1. Check PostgreSQL is running
# On Windows: Services → PostgreSQL or Task Manager
# On macOS: brew services list
# On Linux: sudo systemctl status postgresql

# 2. Verify DATABASE_URL format in .env
# Correct format: postgresql+psycopg2://postgres:PASSWORD@localhost:5432/secondhand_db

# 3. Test connection manually
psql -U postgres -d secondhand_db
```

**Error: "database does not exist"**
```bash
# Create the database manually
psql -U postgres -c "CREATE DATABASE secondhand_db;"
```

### Backend Won't Start

**Port 5000 already in use (common on macOS with AirPlay)**
```bash
# Option 1: Disable AirPlay Receiver in System Preferences
# Option 2: Change port in server/app.py (last line):
# app.run(debug=True, port=5001)
# Then update frontend .env: VITE_API_BASE=http://localhost:5001
```

**Python version issues**
```bash
# Check Python version
python --version  # Should be 3.11+

# If multiple Python versions, use specific version
python3.11 -m venv .venv
```

**Missing dependencies**
```bash
# Reinstall all dependencies
pip install -r requirements.txt --force-reinstall

# If psycopg installation fails on Windows, install build tools:
# Download: https://visualstudio.microsoft.com/visual-cpp-build-tools/
```

### Frontend Build Errors

**npm install fails**
```bash
# Clear npm cache
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
```

**Vite build errors**
```bash
# Clear Vite cache
rm -rf node_modules/.vite
npm run dev
```

### Common Issues

**OTP not appearing**
- Check the backend terminal - OTP is printed to console when `DEV_MODE=true`
- Look for a 6-digit code in the server logs

**CORS errors**
- Ensure backend is running on port 5000
- Check `VITE_API_BASE` in frontend `.env` matches backend URL

**Database tables not created**
- Tables are created automatically via SQLAlchemy when app starts
- Check backend logs for any database errors
- Ensure DATABASE_URL is correct in `.env`

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License.

## Support

For issues and questions:
- Create an issue on GitHub
- Check existing documentation
- Review API docs at `/docs` endpoint

---

**Built with ❤️ using Flask, React, and PostgreSQL**
