# Polymarket Bet Aggregator

A real-time web application that tracks and displays betting activity across Polymarket prediction markets. Monitor large bets, high-volume markets, and whale trader activity with an intuitive, responsive interface.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![React](https://img.shields.io/badge/react-18.2+-blue.svg)

## Features

### 🎯 Core Capabilities

- **Largest Bets Dashboard**: Track the biggest individual bets across all markets
- **High Volume Markets**: Identify markets with the most trading activity
- **Whale Watch**: Monitor addresses with significant trading volume ($50K+)
- **Real-time Updates**: Data refreshes automatically every 5 minutes
- **Advanced Filtering**: Filter by time period, bet size, category, and outcome
- **Market Details**: Click any market for in-depth stats and recent bet history

### 📊 Data Insights

- Current market odds (YES/NO prices)
- 24h, 7d, and 30d volume trends
- Bet count and whale activity indicators
- Trader address tracking
- Market categories and metadata

## Tech Stack

### Backend
- **FastAPI** - High-performance Python web framework
- **SQLAlchemy** - SQL toolkit and ORM
- **APScheduler** - Background task scheduling
- **SQLite** - Lightweight database (easily swappable for PostgreSQL)

### Frontend
- **React 18** - Modern UI library
- **Vite** - Fast build tool and dev server
- **TailwindCSS** - Utility-first CSS framework
- **React Query** - Data fetching and caching
- **Recharts** - Charting library
- **Axios** - HTTP client

### DevOps
- **Docker** - Containerization
- **Docker Compose** - Multi-container orchestration
- **Nginx** - Production web server

## Quick Start

### Prerequisites

- **Docker & Docker Compose** (recommended) OR
- **Python 3.11+** and **Node.js 18+**

### Option 1: Docker (Recommended)

The fastest way to get started:

```bash
# Clone the repository
git clone <your-repo-url>
cd polymarket-aggregator

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

Access the application:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs

### Option 2: Manual Setup

#### Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Initialize database and start server
python app.py
```

The backend will start on http://localhost:8000

#### Frontend Setup

```bash
# Navigate to frontend directory (in a new terminal)
cd frontend

# Install dependencies
npm install

# Copy environment template
cp .env.example .env

# Start development server
npm run dev
```

The frontend will start on http://localhost:3000

## Configuration

### Backend Environment Variables

Create a `.env` file in the `backend/` directory:

```env
DATABASE_URL=sqlite:///./polymarket_aggregator.db
PORT=8000
HOST=0.0.0.0
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
POLYMARKET_API_RATE_LIMIT=0.5
REFRESH_INTERVAL_MINUTES=10
METRICS_CALC_INTERVAL_MINUTES=5
WHALE_CALC_INTERVAL_MINUTES=15
```

### Frontend Environment Variables

Create a `.env` file in the `frontend/` directory:

```env
VITE_API_URL=http://localhost:8000
VITE_REFRESH_INTERVAL=300000
```

## API Endpoints

### Markets
- `GET /api/markets` - List all markets with filters
- `GET /api/markets/{id}` - Get market details
- `GET /api/markets/high-volume` - Get high volume markets
- `GET /api/categories` - Get market categories

### Bets
- `GET /api/bets/largest` - Get largest recent bets

### Whales
- `GET /api/whales` - Get whale trader activity

### Health
- `GET /health` - API health check

Full API documentation available at: http://localhost:8000/docs

## Development

### Backend Development

```bash
cd backend

# Run with hot reload
uvicorn app:app --reload --host 0.0.0.0 --port 8000

# Run tests (if tests are added)
pytest

# Database migrations (if using Alembic)
alembic upgrade head
```

### Frontend Development

```bash
cd frontend

# Development server with hot reload
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Lint code
npm run lint
```

### Database Management

Access the SQLite database directly:

```bash
cd backend
sqlite3 polymarket_aggregator.db

# View tables
.tables

# Example queries
SELECT * FROM markets LIMIT 10;
SELECT * FROM bets ORDER BY bet_size_usd DESC LIMIT 20;
SELECT * FROM whale_activity WHERE period = '7d';

# Exit
.quit
```

## Architecture

### Data Flow

1. **Scheduler** (`scheduler.py`) periodically fetches data from Polymarket API
2. **API Client** (`polymarket_client.py`) handles rate limiting and retries
3. **Database** stores markets, bets, and aggregated metrics
4. **FastAPI** serves data via REST endpoints
5. **React Frontend** fetches and displays data using React Query

### Database Schema

**Markets**
- id, question, category, end_date, total_volume
- yes_price, no_price, active, market_slug

**Bets**
- id, market_id, bet_size_usd, outcome, timestamp
- trader_address, price, transaction_hash

**AggregatedMetrics**
- market_id, period (1h, 6h, 24h, 7d, 30d)
- total_volume, bet_count, largest_bet, whale_count

**WhaleActivity**
- trader_address, period, total_volume
- bet_count, markets_count, largest_bet
- wins, losses, last_activity

## Deployment

### Deploy to Railway (Backend)

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Deploy
cd backend
railway up
```

### Deploy to Vercel (Frontend)

```bash
# Install Vercel CLI
npm install -g vercel

# Deploy
cd frontend
vercel

# Set environment variables in Vercel dashboard
VITE_API_URL=https://your-backend.railway.app
```

### Deploy to Render

1. Connect your GitHub repository
2. Create new Web Service for backend
3. Create new Static Site for frontend
4. Set environment variables in dashboard

### Deploy to Fly.io

```bash
# Install Fly CLI
curl -L https://fly.io/install.sh | sh

# Backend
cd backend
fly launch
fly deploy

# Frontend
cd frontend
fly launch
fly deploy
```

## Performance Optimization

### Backend
- SQLite indexes on frequently queried columns
- Aggressive API response caching (5-15 min)
- Connection pooling for database
- Background scheduling for data refresh

### Frontend
- React Query for intelligent caching
- Lazy loading of components
- Optimized bundle size with tree-shaking
- Nginx compression in production

## Troubleshooting

### Backend Issues

**Database locked error:**
```bash
# Stop all processes using the database
docker-compose down
rm backend/polymarket_aggregator.db
docker-compose up -d
```

**Import errors:**
```bash
# Ensure virtual environment is activated
source venv/bin/activate
pip install -r requirements.txt
```

### Frontend Issues

**API connection errors:**
- Check that backend is running on correct port
- Verify CORS settings in backend `.env`
- Check `VITE_API_URL` in frontend `.env`

**Build errors:**
```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install
npm run build
```

### Docker Issues

**Port already in use:**
```bash
# Find and kill process using port 8000
lsof -ti:8000 | xargs kill -9

# Or change ports in docker-compose.yml
```

**Container won't start:**
```bash
# View logs
docker-compose logs backend
docker-compose logs frontend

# Rebuild containers
docker-compose up --build
```

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Roadmap

- [ ] Add authentication for saved filters/preferences
- [ ] Implement WebSocket for real-time updates
- [ ] Add notification system for whale activity alerts
- [ ] Export data to CSV/JSON
- [ ] Historical data visualization with time-series charts
- [ ] Mobile app (React Native)
- [ ] Support for other prediction markets (Augur, Gnosis)

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- [Polymarket](https://polymarket.com) for the prediction market platform
- [Polymarket API Documentation](https://docs.polymarket.com)
- FastAPI and React communities

## Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Contact: [your-email@example.com]

---

**Built with ❤️ for the Polymarket community**
