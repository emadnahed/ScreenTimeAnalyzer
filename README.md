# Screen Time Analyzer

A modern desktop application for analyzing screen time data with goal tracking, insights, and beautiful visualizations. Built with Electron + React frontend and Python FastAPI backend.

## Features

- **Data Import** - CSV, iOS Screen Time, Android Digital Wellbeing support
- **Goal Tracking** - Set daily/weekly limits per app or category
- **Desktop Notifications** - Alerts at 80% and 100% of limits
- **Historical Trends** - Week-over-week, month-over-month analysis
- **App Categories** - Social, Productivity, Entertainment, Games, and more
- **Modern Dark UI** - Beautiful purple gradient theme
- **Interactive Charts** - Donut charts, line charts, bar charts
- **SQLite Database** - Persistent storage with migrations

## Architecture

The application uses a modern three-tier architecture:

```
┌─────────────────────────────────────────────────────────────┐
│            ELECTRON + REACT FRONTEND                        │
│   TypeScript │ Tailwind CSS │ Recharts │ React Query        │
├─────────────────────────────────────────────────────────────┤
│              HTTP REST API (localhost:8000)                  │
├─────────────────────────────────────────────────────────────┤
│              FASTAPI PYTHON BACKEND                          │
│   Routes │ Schemas │ Pydantic Validation                    │
├─────────────────────────────────────────────────────────────┤
│                    SERVICE LAYER                             │
│   Analytics │ Goals │ Categories │ Import │ Notifications   │
├─────────────────────────────────────────────────────────────┤
│                   REPOSITORY LAYER                           │
│   UsageRepo │ GoalRepo │ SettingsRepo │ CategoryRepo        │
├─────────────────────────────────────────────────────────────┤
│                    SQLite Database                           │
└─────────────────────────────────────────────────────────────┘
```

## Installation

### Prerequisites

- Python 3.11+
- Node.js 18+
- npm or yarn

### Setup

```bash
# Clone the repository
git clone https://github.com/emadnahed/ScreenTimeAnalyzer.git
cd ScreenTimeAnalyzer

# Install Python dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd frontend && npm install
cd ..

# Or use the setup script
npm run setup
```

## Usage

### Development Mode

```bash
# Start both backend and frontend
npm run dev

# Or run separately:
# Terminal 1: Start FastAPI backend
npm run dev:backend

# Terminal 2: Start React frontend
npm run dev:frontend
```

### Electron Development

```bash
# Run the full Electron app
npm run electron:dev
```

### Production Build

```bash
# Build the frontend
npm run build:frontend

# Build Electron app
npm run electron:build
```

## API Endpoints

### Analytics
- `GET /api/analytics/summary` - Usage summary statistics
- `GET /api/analytics/daily` - Daily usage stats
- `GET /api/analytics/category-breakdown` - Category breakdown for pie charts
- `GET /api/analytics/weekly-trends` - Weekly trend data
- `GET /api/analytics/app-rankings` - Top apps by usage

### Goals
- `GET /api/goals` - List all goals with progress
- `POST /api/goals` - Create a new goal
- `PUT /api/goals/:id` - Update a goal
- `DELETE /api/goals/:id` - Delete a goal

### Categories
- `GET /api/categories` - List all categories
- `POST /api/categories` - Create a category
- `PUT /api/categories/:id` - Update a category

### Usage
- `GET /api/usage` - List usage records
- `POST /api/usage/import/csv` - Import CSV file

### Settings
- `GET /api/settings` - Get app settings
- `PUT /api/settings` - Update settings

## Project Structure

```
ScreenTimeAnalyzer/
├── backend/                      # FastAPI REST API
│   ├── main.py                   # FastAPI app entry
│   ├── routes/                   # API endpoints
│   │   ├── analytics.py
│   │   ├── goals.py
│   │   ├── categories.py
│   │   ├── usage.py
│   │   └── settings.py
│   └── schemas/                  # Pydantic models
├── frontend/                     # React + Vite app
│   ├── src/
│   │   ├── components/           # React components
│   │   │   ├── layout/           # Sidebar, Header
│   │   │   ├── charts/           # DonutChart, LineChart
│   │   │   ├── cards/            # StatCard, GoalCard
│   │   │   └── ui/               # Button, Input, Modal
│   │   ├── pages/                # Dashboard, Usage, Goals, etc.
│   │   ├── services/             # API client
│   │   ├── hooks/                # Custom hooks
│   │   └── store/                # Zustand store
│   ├── package.json
│   └── vite.config.ts
├── electron/                     # Electron main process
│   ├── main.js
│   └── preload.js
├── src/screentime_analyzer/      # Python business logic
│   ├── core/
│   │   ├── models/               # Data models
│   │   ├── repositories/         # Data access
│   │   └── services/             # Business logic
│   ├── infrastructure/
│   │   ├── database/             # SQLite
│   │   ├── importers/            # CSV, iOS, Android
│   │   └── notifications/        # Desktop alerts
│   ├── config/                   # Settings
│   └── utils/                    # Logging, exceptions
├── tests/                        # Python unit tests
├── package.json                  # Root npm scripts
├── requirements.txt              # Python dependencies
└── pyproject.toml
```

## Development

### Running Tests

```bash
# Python tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=src/screentime_analyzer --cov-report=html
```

### Code Quality

```bash
# Format Python code
black src/
isort src/

# Lint
flake8 src/

# Type check
mypy src/screentime_analyzer
```

## Tech Stack

### Frontend
- React 18
- TypeScript
- Vite
- Tailwind CSS
- Recharts
- React Query
- Zustand
- Lucide Icons

### Backend
- FastAPI
- Pydantic
- uvicorn
- SQLite

### Desktop
- Electron

## License

This project is licensed under the MIT License.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request
