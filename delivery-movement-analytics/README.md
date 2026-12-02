# Delivery Movement Analytics

A standalone Python analytics service for deliveryman-owned GPS journeys, geospatial metrics and explainable machine-learning pattern review.

## Architecture

- **FastAPI** exposes tracking, analytics and health endpoints.
- **PostgreSQL** stores tracking sessions, timestamped GPS points and analysis snapshots. The service reads assigned deliveries from the existing Food Delivery tables.
- **Elasticsearch** stores searchable GPS events using `geo_point` and analysis documents with route geometry.
- **PyProj / WGS84 Geod** calculates geodesic distance from recorded coordinates.
- **scikit-learn Isolation Forest** compares unusual route segments across the selected movement history without connecting separate journeys. These are review signals, not proof of unsafe or incorrect behaviour.
- **Angular** provides explicit start/stop tracking, a live route trace, command context, KPIs and analysis results.

A pending assignment is not treated as a journey. Planned delivery information is shown as command context; movement metrics are only calculated from GPS points captured in an explicitly started session.

## Local setup

Requirements: Python 3.11+, an existing Food Delivery PostgreSQL database, and Docker (for the optional Elasticsearch container).

### 1. Start Elasticsearch

From the repository root:

```powershell
docker compose -f delivery-movement-analytics/docker-compose.movement-analytics.yml up -d
```

The local Elasticsearch instance is available at `http://localhost:9200`. It is configured without security for local development only.

### 2. Configure Python

```powershell
cd delivery-movement-analytics
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `POSTGRES_URL` to the same PostgreSQL database used by `FoodDelivery.Api`:

```text
POSTGRES_URL=postgresql+asyncpg://<user>:<password>@localhost:<port>/<database>
ELASTICSEARCH_URL=http://localhost:9200
```

Do not commit real credentials.

### 3. Create analytics tables

Run this from `delivery-movement-analytics`:

```powershell
alembic upgrade head
```

This creates only the three analytics tables: `movement_sessions`, `movement_points`, and `movement_analyses`. It does not modify the existing food delivery entities or order tables.

### 4. Start the Python API

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8011
```

- Swagger: `http://localhost:8011/docs`
- Health: `http://localhost:8011/api/v1/health`

### 5. Configure Angular

The development config in `food-ui/public/config.json` includes:

```json
{
  "analyticsBaseUrl": "http://localhost:8011/api/v1",
  "deliveryManId": 1
}
```

Set `deliveryManId` to a deliveryman that exists in your database. Run Angular on `http://localhost:4200`, open the deliveryman workspace and select **Movement analytics**.

Browser geolocation requires a secure context. `localhost` is permitted for development; deployed environments must use HTTPS.

## Tracking lifecycle

1. The deliveryman chooses one of their assigned pending deliveries.
2. The browser requests geolocation permission after the user presses **Start journey tracking**.
3. GPS readings are sent at a throttled interval, with timestamp and accuracy.
4. The API validates delivery ownership, session ownership, coordinate ranges, timestamp and GPS accuracy.
5. The deliveryman presses **Stop tracking & analyse**. The session, route metrics, AI findings and analysis snapshot are saved.
6. Leaving the analytics page stops an active session. If a browser closes unexpectedly, the next visit shows the open session and offers an explicit stop action; tracking is never resumed automatically.

## Analytics

- Geodesic route distance and straight-line distance.
- Average and maximum derived speed, active and low-movement time.
- Stationary periods and route straight-line ratio.
- Isolation Forest anomaly review when at least ten route segments are available.
- Separate analysis per recorded journey to avoid drawing artificial connections between unrelated trips.
- Elasticsearch geo filtering and event search.

## Retention

GPS coordinates are sensitive. The default retention window is 30 days. Run the cleanup script daily (for example, with Windows Task Scheduler or cron):

```powershell
python -m scripts.purge_expired
```

It removes expired GPS points, completed sessions and analysis snapshots from PostgreSQL, plus matching event and analysis documents from Elasticsearch. Adjust `GPS_RETENTION_DAYS` to your documented retention policy.

## Tests

```powershell
pytest
```

The tests cover geodesic route calculations and the model's low-data behaviour. Database and Elasticsearch integration tests require the local services.

## API overview

- `GET /api/v1/delivery-men/{id}/movement/overview`
- `POST /api/v1/delivery-men/{id}/tracking/sessions`
- `POST /api/v1/delivery-men/{id}/tracking/sessions/{sessionId}/points`
- `POST /api/v1/delivery-men/{id}/tracking/sessions/{sessionId}/stop`
- `POST /api/v1/delivery-men/{id}/movement/analyse?days=30`
- `GET /api/v1/delivery-men/{id}/movement/sessions/{sessionId}/route`
- `GET /api/v1/delivery-men/{id}/movement/events` (optional `latitude`, `longitude` and `radius_m` filters use Elasticsearch geo-distance queries)

## Security boundary

This repository's current deliveryman UI uses a development `deliveryManId` in `config.json`; the existing API does not establish a verified deliveryman identity. The analytics service checks that the requested delivery and session belong to the supplied ID, but that ID is not authentication. Before production, integrate the application's identity provider/JWT, derive the deliveryman ID from a verified claim, and enforce role-based access on every endpoint. Do not expose this development configuration as a production security boundary.
