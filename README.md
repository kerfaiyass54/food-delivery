# Food Delivery Platform 🍽️

[![Angular](https://img.shields.io/badge/Angular-21-DD0031?logo=angular&logoColor=white)](https://angular.dev/)
[![.NET](https://img.shields.io/badge/.NET-6-512BD4?logo=dotnet&logoColor=white)](https://dotnet.microsoft.com/)
[![Python](https://img.shields.io/badge/Python-FastAPI-3776AB?logo=python&logoColor=white)](https://python.org/)
[![Kafka](https://img.shields.io/badge/Kafka-Event%20Streaming-231F20?logo=apachekafka&logoColor=white)](https://kafka.apache.org/)

[![My Skills](https://skillicons.dev/icons?i=angular,ts,dotnet,cs,python,fastapi,postgres,mongodb,elasticsearch,kafka,redis,keycloak,docker,prometheus,grafana,git,github)](https://skillicons.dev)

A multi-role food delivery ecosystem combining an Angular workspace, .NET APIs, Keycloak identity, PostgreSQL persistence, Kafka event workflows and a set of Python AI, analytics and recommendation services. The platform covers restaurants, owners, chefs, clients, orders, deliveries, events, tickets, product discovery and operational analytics.

---

## ✨ Platform Capabilities

### Restaurant & Commerce Operations
- Restaurant and owner management.
- Restaurant operating days, off days, opening hours and availability.
- Chef applications / candidatures and restaurant-chef relationships.
- Chef profile, product catalogue and product stock management.
- Client profiles, purchases and orders.
- Owner order management and delivery assignment workflows.
- Deliveryman command views and delivery movement analytics.
- Events and ticket purchase workflows.

### Role-Based Workspaces

| Actor | Main capabilities represented in the frontend/API |
|---|---|
| **Client** | Profile, shop, purchases/orders, events and event tickets |
| **Chef** | Profile, restaurant search, candidatures, products and orders |
| **Restaurant owner** | Restaurant details, chefs, candidatures, orders, deliveries, events and recommendations |
| **Deliveryman** | Assigned commands and movement analytics |
| **Identity administrator** | User/account synchronization and session administration through the identity API |

### AI & Analytics
- Client command descriptions stored independently from the order itself.
- Agentic meal-planning preview based on actual menu availability and a caller-supplied budget.
- Owner-side recommendation workflow coordinated by independent agents and Kafka request/reply.
- Event recommendations ranked using city/address, budget and event/ticket data.
- Chef product recommendations and external recipe inspiration.
- Product analytics backed by PostgreSQL snapshots and Elasticsearch search/aggregations.
- Restaurant profile analysis with versioned saved reports.
- Delivery GPS journey tracking, geospatial metrics and anomaly-review signals.

## 🧠 Python AI / Analytics Services

The repository contains multiple independently packaged Python services. Most use Python 3.11+, FastAPI and their own `pyproject.toml` or `requirements.txt`.

| Project | Responsibility | Main technologies |
|---|---|---|
| `food-ai/command-descriptions` | Stores one current client-authored description per existing command; bounded list APIs for clients and owners. Does not create orders. | FastAPI, MongoDB/Motor, Pydantic Settings |
| `food-ai/meal-planner` | LangGraph workflow that previews a multi-day plan from the real menu, restaurant hours, stock and caller budget. | FastAPI, LangGraph, PostgreSQL, Pydantic |
| `food-ai/owner-meal-recommendation` | Owner-facing multi-agent proposal flow; schedule, menu and quantity/budget agents communicate with the .NET API through Kafka request/reply. | FastAPI, Kafka, MongoDB, Pydantic |
| `food-ai/event-recommendation` | Kafka-driven event recommendation requests and responses; retrieves candidate events/tickets and stores suggestions/outbox records. | FastAPI, Kafka, PostgreSQL, MongoDB, scikit-learn |
| `food-analysis/food-intelligence` | Rebuilds product analytics snapshots from PostgreSQL into versioned Elasticsearch indices and exposes analytics/search endpoints. | FastAPI, PostgreSQL, Elasticsearch |
| `food-analysis/restaurant-analysis` | Builds transparent profile/operational analysis reports from the existing Restaurant entity and stores report history. | FastAPI, SQLAlchemy, PostgreSQL, Alembic |
| `food-ml/chef-recommendations` | Ranks local product opportunities and separately provides Food.com recipe inspiration using TF-IDF similarity. | FastAPI, scikit-learn, PostgreSQL, joblib |
| `delivery-movement-analytics` | Tracks deliveryman GPS journeys, calculates geodesic route metrics and provides Isolation Forest anomaly-review signals. | FastAPI, PostgreSQL, Elasticsearch, PyProj, scikit-learn |

### AI workflow boundaries
- **Meal planner:** returns a preview only; it does not create an order or reserve stock.
- **Owner recommendation:** produces a proposal for review; the normal .NET command/order workflow remains authoritative.
- **Event recommendation:** ranks eligible events; ticket purchase must revalidate event status and price in the .NET transaction.
- **Chef recommendations:** local product ranking and external recipe inspiration are separate outputs. External recipe IDs/ratings are not treated as local products or chef ratings.
- **Food intelligence:** PostgreSQL remains the source of truth; Elasticsearch is the read/search index.
- **Restaurant analysis:** reports only fields available on the current Restaurant entity; it does not invent sales or customer satisfaction metrics.
- **Movement analytics:** GPS anomaly findings are review signals, not proof of unsafe or incorrect behaviour.

## 🏗️ System Architecture

```mermaid
flowchart TD
  User[Client / Chef / Owner / Deliveryman] --> UI[Angular 21 UI]
  UI --> API[FoodDelivery .NET API]
  UI --> Identity[Identity .NET API]
  API --> PG[(PostgreSQL)]
  Identity --> PG
  API <--> Kafka[(Kafka)]
  API --> Keycloak[Keycloak]
  Identity --> Keycloak
  API --> Redis[(Redis)]

  subgraph Python[Python services]
    Cmd[Command Descriptions]
    Meal[Client Meal Planner]
    Owner[Owner Meal Recommendation]
    Event[Event Recommendation]
    Food[Food Intelligence]
    Rest[Restaurant Analysis]
    Chef[Chef Recommendations]
    Movement[Delivery Movement Analytics]
  end
  API <--> Cmd
  API <--> Meal
  API <--> Owner
  API <--> Event
  API <--> Food
  API <--> Rest
  API <--> Chef
  API <--> Movement
  Owner <--> Kafka
  Event <--> Kafka
  Food --> ES[(Elasticsearch)]
  Movement --> ES
```

The Python projects are separate deployable applications. Their README files describe their individual APIs, persistence adapters, Kafka topics and limitations.

## 🧩 .NET APIs

### `FoodDelivery.Api`
Main commerce and restaurant API. The project currently targets **.NET 6** and uses:
- ASP.NET Core Web API and Entity Framework Core 6.
- PostgreSQL through Npgsql.
- JWT Bearer authentication with Keycloak integration.
- Confluent.Kafka and Swagger / Swashbuckle.
- CORS configuration, hosted Kafka agent bridge and event-recommendation client.

Controller areas include owners, restaurants, chefs, candidatures, clients, products/orders, deliveryman commands, owner deliveries, events and event recommendations.

### `FoodDelivery.Identity.Api`
Separate identity-management API, also currently targeting **.NET 6**. It integrates with Keycloak Admin APIs and maintains a PostgreSQL profile/session mirror.

Documented operations include creating, reading, updating and deleting users; updating roles and passwords; reading session snapshots; and closing sessions where supported. Keycloak remains authoritative for credentials and live sessions. PostgreSQL stores profile/session metadata, not passwords. Because Keycloak and PostgreSQL cannot share an atomic transaction, production synchronization should include retry/outbox reconciliation.

**Runtime note:** .NET 6 is out of support. Upgrade both .NET projects and their EF Core/Npgsql dependencies to a supported .NET release before production deployment.

## 🎨 Angular Frontend

Path: `food-ui/`

- Angular 21.2 and TypeScript 5.9.
- Bootstrap 5.3 and Bootstrap Icons.
- Keycloak JS authentication integration.
- Feature areas for client, chef, owner and deliveryman workspaces.
- Shared DTOs, domain models, mappers, API configuration and service clients.
- Runtime configuration in `public/config.json` and development proxy in `proxy.conf.json`.

Start the frontend:

```bash
cd food-ui
npm ci
npm start
```

The development server normally runs at [http://localhost:4200](http://localhost:4200).

The checked-in `public/config.json` contains local development IDs and service URLs. Replace those IDs with authenticated identity claims before using the app in production; an ID in a static config file is not an authorization mechanism.

## 🗄️ Infrastructure

The infrastructure Compose file is `FoodDelivery.Api/docker-compose.yml`.

| Component | Default host port | Purpose |
|---|---:|---|
| PostgreSQL 17 | 5432 | Main FoodDelivery and Keycloak databases |
| pgAdmin | 5050 | Database administration |
| Kafka 4 (KRaft) | 9094 | Host listener; containers use `kafka:9092` |
| Redis 8 | 6379 | Cache |
| Keycloak 26 | 8080 | Authentication / realm management |
| Prometheus | 9090 | Metrics |
| Grafana | 3000 | Dashboards |

The movement analytics service has its own optional Compose file at `delivery-movement-analytics/docker-compose.movement-analytics.yml`, which provides local Elasticsearch on port 9200.

Start the main infrastructure:

```powershell
Copy-Item FoodDelivery.Api/.env.example FoodDelivery.Api/.env
# Edit the file with strong local passwords.
docker compose -f FoodDelivery.Api/docker-compose.yml up -d
```

The Compose file provisions infrastructure; it does not build or launch the .NET APIs, Angular app or every Python service. Run application services separately.

## 🚀 Getting Started

### Prerequisites
- .NET SDK (the current projects target .NET 6; upgrade recommended)
- Node.js 22 and npm
- Python 3.11+
- Docker Desktop / Docker Engine with Compose
- Git

### 1. Start infrastructure
Configure the environment file and start PostgreSQL, Kafka, Redis, Keycloak, Prometheus and Grafana as shown above.

### 2. Initialize PostgreSQL
The SQL setup lives in `food-database/`:
- `init/`: schema creation and seed validation.
- `data/`: deterministic sample data.
- `indexes/`: model and service-query indexes.
- `scripts/initialize.sh`: ordered initialization.

The database README documents seed counts, idempotency and EF Core migration-history alignment. The Compose PostgreSQL service mounts the database directory for first-volume initialization.

### 3. Run the main .NET API

Set the connection string and Keycloak/Kafka configuration through user secrets or environment variables:

```powershell
cd FoodDelivery.Api
dotnet restore
dotnet run
```

Important configuration keys include:
- `ConnectionStrings__FoodDelivery`
- `Authentication__Keycloak__Authority`
- `Authentication__Keycloak__Audience`
- `Kafka__BootstrapServers`
- `Kafka__MenuRequestTopic`, `Kafka__MenuResponseTopic`
- `Kafka__BudgetRequestTopic`, `Kafka__BudgetResponseTopic`
- `EventRecommendation__BaseUrl`

See `FoodDelivery.Api/.env.example`, `FoodDelivery.Api/.env.kafka.example` and `appsettings.json`.

### 4. Run the Identity API

```powershell
cd FoodDelivery.Identity.Api
dotnet restore
dotnet run --urls http://localhost:8030
```

See `FoodDelivery.Identity.Api/README.md` for the required Keycloak service-account permissions and endpoint list.

### 5. Run Python services

Create a separate environment for each project. Example for delivery movement analytics:

```powershell
cd delivery-movement-analytics
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8011
```

Documented local API ports:

| Service | Port |
|---|---:|
| Restaurant Analysis | 8000 |
| Food Intelligence | 8012 |
| Chef Recommendations | 8013 |
| Client Meal Planner | 8014 |
| Command Descriptions | 8015 |
| Owner Meal Recommendation | 8016 |
| Event Recommendation | 8022 |
| Delivery Movement Analytics | 8011 |

Configure each service's `.env.example` / `pyproject.toml` settings and start the dependencies it requires. The owner recommendation and event recommendation workflows also require Kafka consumers/producers to be running with matching topic configuration.

### 6. Run Angular

```powershell
cd food-ui
npm ci
npm start
```

## 🔌 Important Event-Driven Workflows

### Owner recommendation bridge
The .NET API hosts a Kafka bridge under `FoodDelivery.Api/Services/AgentKafkaBridge/`:
- `AgentKafkaBridgeService` consumes agent requests.
- `AgentRequestDispatcher` validates and routes request envelopes.
- `MenuLookupHandler` reads menu and restaurant schedule data.
- `ClientBudgetHandler` reads client budget and catalogue data.
- `KafkaAgentResponsePublisher` publishes correlated replies.

The Python owner recommendation service sends request/reply messages with request and correlation IDs. Each agent has its own response consumer and pending-correlation map.

### Event recommendations
The .NET API publishes event recommendation requests. The Python service ranks eligible events, persists suggestion/outbox data in MongoDB, then publishes a correlated response. The .NET API can retrieve the latest suggestions through the Python read API.

### Delivery movement analytics
A deliveryman explicitly starts browser GPS tracking for an assigned delivery. The service stores timestamped route points in PostgreSQL and searchable geospatial events/analysis in Elasticsearch. It calculates geodesic distance and route metrics and can use Isolation Forest to flag unusual segments when enough route data exists.

GPS is sensitive personal/location data. The documented default retention is 30 days; configure and run the cleanup process according to the actual retention policy. The current frontend config uses a development deliveryman ID, so production must derive identity from a verified token claim.

## 🔐 Security & Operational Notes

- Keycloak is the identity provider; protect every API with verified issuer, audience and role claims.
- The identity mirror must never store passwords.
- Replace development IDs in `food-ui/public/config.json` with verified identity claims.
- Do not expose Python internal services publicly without authentication and authorization.
- Use least-privilege PostgreSQL roles; analytics services should use read-only access where possible.
- Keep AI provider keys, database passwords and signing secrets in a secret manager or environment variables.
- Secure Kafka, Redis, PostgreSQL, Elasticsearch and Grafana in shared environments.
- Protect GPS data and enforce retention/deletion policies.
- Upgrade the .NET 6 projects to a supported runtime before production.

## 🧪 Testing & Quality

- .NET: `dotnet test` from each API project.
- Angular: `npm test` and `npm run build` inside `food-ui`.
- Python: individual projects define pytest suites and optional test dependencies; run `pytest` from the service directory.
- Database: use the SQL validation script to verify seed relationships and counts.
- Event workflows: test request/reply correlation, idempotency, timeout handling and message contracts with a local Kafka broker.

## 📁 Repository Structure

```text
food-delivery/
├── FoodDelivery.Api/               # Main .NET API + Kafka bridge
├── FoodDelivery.Identity.Api/      # Keycloak identity management API
├── food-ui/                        # Angular role-based frontend
├── food-ai/
│   ├── command-descriptions/
│   ├── event-recommendation/
│   ├── meal-planner/
│   └── owner-meal-recommendation/
├── food-analysis/
│   ├── food-intelligence/
│   └── restaurant-analysis/
├── food-ml/
│   └── chef-recommendations/
├── delivery-movement-analytics/
├── food-database/
└── docs/
```

## 🤝 Contributing

1. Create a focused branch for the relevant application or service.
2. Keep domain boundaries and ownership rules consistent across APIs.
3. Document Kafka topics, message envelopes and correlation semantics.
4. Add tests for role authorization, data ownership and event processing.
5. Keep Python dependencies isolated by service.
6. Update this README and service-level READMEs when contracts, ports or workflows change.

---

**A modular food-delivery platform connecting commerce, restaurant operations, AI recommendations and real-time analytics.**
