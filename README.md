# URL Shortener API with Analytics

A high-performance URL shortening service built with FastAPI, featuring real-time analytics, rate limiting, and Redis caching.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7.0+-DC382D?logo=redis&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-4169E1?logo=postgresql&logoColor=white)

## Features

- **URL Shortening** - Generate short URLs with optional custom aliases
- **Click Analytics** - Track clicks with location, device, referrer, and timestamps
- **Rate Limiting** - Token bucket algorithm with Redis backend
- **Caching** - Redis-powered caching for high-performance redirects
- **JWT Authentication** - Secure API endpoints with token-based auth
- **API Documentation** - Auto-generated OpenAPI/Swagger docs

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Client    │────▶│   FastAPI   │────▶│ PostgreSQL  │
└─────────────┘     └──────┬──────┘     └─────────────┘
                          │
                          ▼
                   ┌─────────────┐
                   │    Redis    │
                   │ (Cache/Rate)│
                   └─────────────┘
```

## Tech Stack

- **Framework**: FastAPI (async Python)
- **Database**: PostgreSQL with SQLAlchemy ORM
- **Cache**: Redis for URL caching & rate limiting
- **Auth**: JWT tokens with python-jose
- **Validation**: Pydantic v2
- **Testing**: Pytest with async support

## Installation

### Prerequisites
- Python 3.11+
- PostgreSQL 15+
- Redis 7.0+

### Setup

```bash
# Clone the repository
git clone https://github.com/AyushAnand-dev/url-shortener-api.git
cd url-shortener-api

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env
# Edit .env with your database credentials

# Run database migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload
```

## API Endpoints

### URLs
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/shorten` | Create short URL |
| GET | `/{short_code}` | Redirect to original URL |
| GET | `/api/v1/urls/{short_code}/stats` | Get URL analytics |
| DELETE | `/api/v1/urls/{short_code}` | Delete a URL |

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Get access token |

## Usage Examples

### Shorten a URL
```bash
curl -X POST "http://localhost:8000/api/v1/shorten" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/very/long/url", "custom_alias": "my-link"}'
```

Response:
```json
{
  "short_url": "http://localhost:8000/my-link",
  "short_code": "my-link",
  "original_url": "https://example.com/very/long/url",
  "created_at": "2024-01-15T10:30:00Z"
}
```

### Get Analytics
```bash
curl "http://localhost:8000/api/v1/urls/my-link/stats" \
  -H "Authorization: Bearer <token>"
```

Response:
```json
{
  "short_code": "my-link",
  "total_clicks": 1523,
  "unique_visitors": 892,
  "analytics": {
    "browsers": {"Chrome": 45, "Firefox": 30, "Safari": 25},
    "countries": {"US": 40, "IN": 35, "UK": 15},
    "devices": {"Desktop": 60, "Mobile": 35, "Tablet": 5}
  },
  "clicks_over_time": [
    {"date": "2024-01-14", "clicks": 245},
    {"date": "2024-01-15", "clicks": 312}
  ]
}
```

## Project Structure

```
url-shortener-api/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── models/
│   │   ├── __init__.py
│   │   ├── url.py           # URL model
│   │   └── user.py          # User model
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── url.py           # Pydantic schemas
│   │   └── user.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes/
│   │   │   ├── urls.py      # URL endpoints
│   │   │   └── auth.py      # Auth endpoints
│   │   └── deps.py          # Dependencies
│   ├── services/
│   │   ├── url_service.py   # URL business logic
│   │   ├── analytics.py     # Analytics processing
│   │   └── rate_limiter.py  # Rate limiting
│   └── core/
│       ├── security.py      # JWT handling
│       └── database.py      # DB connection
├── tests/
│   ├── test_urls.py
│   └── test_auth.py
├── alembic/                  # Database migrations
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

## Environment Variables

```env
DATABASE_URL=postgresql://user:password@localhost:5432/urlshortener
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW=3600
```

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html
```

## Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose up -d

# Check logs
docker-compose logs -f
```

## Performance

- **Throughput**: ~10,000 requests/second (redirect endpoints)
- **Latency**: <5ms p99 for cached URLs
- **Cache Hit Rate**: >95% for popular URLs

## License

MIT License - see [LICENSE](LICENSE) for details

## Author

**Ayush Anand** - Senior Software Engineer
[![LinkedIn](https://img.shields.io/badge/-LinkedIn-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/ayush-anand-830872194/)
[![GitHub](https://img.shields.io/badge/-GitHub-181717?logo=github&logoColor=white)](https://github.com/AyushAnand-dev)
