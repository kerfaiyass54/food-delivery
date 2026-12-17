# Food Delivery Platform on Kubernetes

This directory contains a Kubernetes deployment baseline for the Food Delivery monorepo. It follows the platform's existing Compose topology and the Kubernetes guide's resource areas: Deployments, Services, ConfigMaps, Secrets, StatefulSets/PVCs, Ingress, NetworkPolicies, RBAC, Jobs/CronJobs and autoscaling.

## Stacked branch plan

Review and merge the pull requests in order:

1. `k8s/01-workloads` — build definitions for missing container images and Deployments/Services for both .NET APIs, Angular, and all eight Python services.
2. `k8s/02-data-platform` — PostgreSQL, Kafka (KRaft), Redis, MongoDB, Elasticsearch and Keycloak.
3. `k8s/03-security-networking` — Ingress, Secrets template, UI runtime ConfigMap, NetworkPolicies and read-only operations RBAC.
4. `k8s/04-operations-docs` — Alembic migration Jobs, GPS retention CronJob, HPAs and this guide.

Each branch is based on the previous branch. Merge in that order. After each PR is merged into `main`, retarget the next PR's base branch to `main` before merging it. Keep the intermediate branches until the series is complete. PRs are intentionally stacked.

## Platform inventory

| Layer | Workloads |
|---|---|
| Web | Angular `food-ui` |
| Core APIs | `FoodDelivery.Api`, `FoodDelivery.Identity.Api` |
| Python | command descriptions, meal planner, owner meal recommendation, event recommendation, food intelligence, restaurant analysis, chef recommendations, delivery movement analytics |
| Data/messaging | PostgreSQL, Kafka, Redis, MongoDB, Elasticsearch |
| Identity | Keycloak |
| Monitoring | Prometheus and Grafana (internal Services) |
| Edge | NGINX Ingress Controller (install separately) |

The PostgreSQL init ConfigMap creates the `fooddelivery` and `keycloak` databases and their login roles. MongoDB is included because several Python bounded contexts use it, although the current primary Compose file does not run MongoDB.

## Prerequisites

- Kubernetes 1.27+ with a default StorageClass and sufficient persistent storage.
- NGINX Ingress Controller with the `nginx` IngressClass.
- Metrics Server for HPAs.
- A container registry containing all application images.
- `kubectl` with Kustomize support.
- Worker nodes configured for Elasticsearch; set `vm.max_map_count` to at least `262144`.

## Build and publish application images

Authenticate to GHCR first. Build from the repository root so each service directory is used as the context:

| Service | Build command |
|---|---|
| FoodDelivery API | `docker build -t ghcr.io/kerfaiyass54/food-delivery/fooddelivery-api:latest FoodDelivery.Api` |
| Identity API | `docker build -t ghcr.io/kerfaiyass54/food-delivery/identity-api:latest FoodDelivery.Identity.Api` |
| Angular UI | `docker build -t ghcr.io/kerfaiyass54/food-delivery/food-ui:latest food-ui` |
| Command descriptions | `docker build -t ghcr.io/kerfaiyass54/food-delivery/command-descriptions:latest food-ai/command-descriptions` |
| Meal planner | `docker build -t ghcr.io/kerfaiyass54/food-delivery/meal-planner:latest food-ai/meal-planner` |
| Owner meal recommendation | `docker build -t ghcr.io/kerfaiyass54/food-delivery/owner-meal-recommendation:latest food-ai/owner-meal-recommendation` |
| Event recommendation | `docker build -t ghcr.io/kerfaiyass54/food-delivery/event-recommendation:latest food-ai/event-recommendation` |
| Food intelligence | `docker build -t ghcr.io/kerfaiyass54/food-delivery/food-intelligence:latest food-analysis/food-intelligence` |
| Restaurant analysis | `docker build -t ghcr.io/kerfaiyass54/food-delivery/restaurant-analysis:latest food-analysis/restaurant-analysis` |
| Chef recommendations | `docker build -t ghcr.io/kerfaiyass54/food-delivery/chef-recommendations:latest food-ml/chef-recommendations` |
| Delivery movement analytics | `docker build -t ghcr.io/kerfaiyass54/food-delivery/delivery-movement-analytics:latest delivery-movement-analytics` |

Push every image after building, for example:

```bash
docker push ghcr.io/kerfaiyass54/food-delivery/fooddelivery-api:latest
```

For reproducible deployments, replace `latest` with immutable version tags and update the image references or use Kustomize image overrides. If the GHCR packages are private, create an `imagePullSecret` with a read-only registry token and attach it to the `food-delivery` namespace's default ServiceAccount before starting the workloads; do not put registry tokens in manifests.

## Configure secrets

Never commit actual credentials or generated Secret YAML. Copy the example and replace all placeholders:

```bash
cp k8s/security/secrets.env.example k8s/security/secrets.env
```

Create the namespace and secret before applying the manifests:

```bash
kubectl apply -f k8s/base/namespace.yaml
kubectl -n food-delivery create secret generic food-delivery-secrets --from-env-file=k8s/security/secrets.env
```

If the Secret already exists, update it using:

```bash
kubectl -n food-delivery create secret generic food-delivery-secrets --from-env-file=k8s/security/secrets.env --dry-run=client -o yaml | kubectl apply -f -
```

Use an external secret manager or your platform's encrypted-secret mechanism in production. The sample values are placeholders only.

## Deploy

Build and push all application images, then create the namespace and Secret. Bring up the shared configuration and data services first:

```bash
kubectl apply -k k8s/base
kubectl apply -k k8s/data
kubectl -n food-delivery rollout status statefulset/postgres
```

Initialize the FoodDelivery database using the next section before starting application workloads and migration Jobs. Then apply the complete stack:

```bash
kubectl apply -k k8s
kubectl -n food-delivery get pods,services,statefulsets,deployments
kubectl -n food-delivery get pvc
kubectl -n food-delivery get ingress
kubectl -n food-delivery get jobs,cronjobs,hpa
```

The root Kustomize entrypoint assembles base, app workloads, data platform, security, operations and monitoring resources. The initial data-service apply is intentionally separate so the existing FoodDelivery schema and seed data can be loaded before application and Alembic migration Jobs start.

## Initialize the application database

The PostgreSQL StatefulSet creates the `fooddelivery` and `keycloak` databases. It does not import the repository's full FoodDelivery schema or seed dataset automatically.

1. Port-forward PostgreSQL:

```bash
kubectl -n food-delivery port-forward svc/postgres 5432:5432
```

2. From a local checkout, export the application database password from your local secret file and run the existing initialization script with `psql` installed. It creates the FoodDelivery tables, seed data and indexes:

```bash
export PGPASSWORD="$(grep '^FOODDELIVERY_DB_PASSWORD=' k8s/security/secrets.env | cut -d= -f2-)"
export FOODDELIVERY_DB_USER=fooddelivery
export FOODDELIVERY_DB_NAME=fooddelivery
sh food-database/scripts/initialize.sh
```

3. If you need to apply the .NET EF Core migrations, install the matching tool and provide the connection string while the port-forward is active:

```bash
dotnet tool install --global dotnet-ef --version 6.0.36
export ConnectionStrings__FoodDelivery="Host=localhost;Port=5432;Database=fooddelivery;Username=fooddelivery;Password=$PGPASSWORD"
dotnet ef database update --project FoodDelivery.Api --startup-project FoodDelivery.Api
```

Use the migration command only where it matches the database's existing schema/migration history; do not blindly replay an initial migration over an already initialized schema.

The operations Kustomize resources include an idempotent Kafka topic initialization Job and Alembic Jobs for the separate restaurant-analysis and delivery-movement-analytics tables. Check completion with `kubectl -n food-delivery get jobs`.

For least-privilege operation, provision dedicated read-only PostgreSQL roles for analytics services and grant access to the relevant tables after schema initialization. The sample secret uses the application DB account as a bootstrap convenience; do not retain broad write permissions for read-only analytics services in production.

## Ingress and local hostnames

Point the following hostnames to the Ingress controller address using local DNS or a hosts file:

- `food-delivery.local` — Angular UI
- `api.food-delivery.local` — FoodDelivery API
- `identity.food-delivery.local` — Identity API
- `keycloak.food-delivery.local` — Keycloak
- `command-descriptions.food-delivery.local`
- `meal-planner.food-delivery.local`
- `owner-meal-recommendation.food-delivery.local`
- `event-recommendation.food-delivery.local`
- `food-intelligence.food-delivery.local`
- `restaurant-analysis.food-delivery.local`
- `delivery-movement-analytics.food-delivery.local`

The frontend runtime ConfigMap mounts `config.json` into the NGINX document root and routes browser calls to these public hostnames. Configure TLS and secure cookies before exposing the application beyond a trusted development environment. The local `.local` hostnames are examples; use a real domain and valid certificate in shared environments.

Keycloak's issuer URL must be consistent between browser login, token issuer metadata and API JWT validation. Ensure the Keycloak hostname resolves from both the user's browser and the application Pods, or adjust the Keycloak hostname/backchannel and .NET authority settings for your cluster DNS.

Configure the realm's audience mappers for these access-token audiences:

- .NET: `food-delivery-api`, `food-delivery-identity-api`
- Python: `food-delivery-command-descriptions-api`, `food-delivery-meal-planner-api`, `food-delivery-owner-meal-recommendation-api`, `food-delivery-event-recommendation-api`, `food-delivery-food-intelligence-api`, `food-delivery-restaurant-analysis-api`, `food-delivery-delivery-movement-api`

The Angular public client must receive the audiences required by the APIs it calls. Keep the chef-recommendations API internal until its missing JWT middleware is implemented.

## Operations

- Workloads: `kubectl -n food-delivery get all`
- Events: `kubectl -n food-delivery get events --sort-by=.lastTimestamp`
- API logs: `kubectl -n food-delivery logs deploy/fooddelivery-api`
- Rollout status: `kubectl -n food-delivery rollout status deploy/fooddelivery-api`
- Roll back: `kubectl -n food-delivery rollout undo deploy/fooddelivery-api`
- Migration Jobs: `kubectl -n food-delivery get jobs`
- Scheduled retention cleanup: `kubectl -n food-delivery get cronjobs,jobs`
- Autoscalers: `kubectl -n food-delivery get hpa`

Prometheus scrapes itself and Keycloak. Grafana is internal-only; access it with `kubectl -n food-delivery port-forward svc/grafana 3000:3000`. The GPS retention cleanup runs daily at 03:20 UTC using the service's existing purge script. Review and adjust the schedule and `GPS_RETENTION_DAYS` to match your data-retention policy.

## Production and integration caveats

- The .NET projects target .NET 6, which is out of support. Upgrade to a supported .NET LTS release before production deployment.
- PostgreSQL, Kafka, Redis, MongoDB and Elasticsearch are single-replica development baselines, not HA clusters.
- Kafka uses plaintext listeners and auto topic creation is disabled; the included Job creates the required request/reply topics. Keep the broker internal. The .NET event-recommendation client has an explicit `EventRecommendation__AllowInsecureHttp=true` development opt-in for the in-cluster HTTP service; set it to `false` and configure HTTPS before production.
- Keycloak runs in development mode. Configure production hostname, TLS, database settings and startup mode before production.
- Elasticsearch security is disabled in this baseline. Do not expose it outside the cluster.
- The frontend runtime ConfigMap currently contains development placeholder IDs for owner, chef and delivery person. Replace these with identity derived from verified token claims before production. The frontend is a static Angular build; its Keycloak URL and service URLs are loaded from the mounted runtime ConfigMap. The browser-facing Keycloak issuer, .NET JWT authority and Python `KEYCLOAK_ISSUER` must match exactly. The .NET API forwards the caller's bearer token to the event-recommendation API, so the Keycloak access token must include that service's dedicated audience. Configure the `food-delivery-ui` client redirect URI/web origin and audience mappers for the .NET APIs and each protected Python API. The seven protected Python services require their dedicated `KEYCLOAK_AUDIENCE` values; set `APP_ENV=production`, HTTPS issuer URLs and `RequireHttpsMetadata=true` when TLS is enabled.
- Some services require MongoDB and/or Elasticsearch although these are not all part of the current primary Compose file; the Kubernetes data layer includes them. The chef-recommendations service currently has no JWT middleware, so it is intentionally omitted from public Ingress and remains ClusterIP-only until authentication is added.
- API readiness probes use TCP when a stable HTTP health endpoint was not confirmed. Add service-specific health endpoints and replace TCP probes where possible.
- NetworkPolicies require a CNI plugin that enforces them. Ingress controller namespace labels must match the installed controller.
- Analytics services should use dedicated read-only database credentials and scoped Elasticsearch credentials. The example uses a bootstrap database account for convenience; replace it with read-only roles after schema initialization.
- No live cluster deployment, image build, database migration, Ingress routing or load test has been executed as part of authoring these manifests.

## Validation

From the repository root, render the complete manifest set:

```bash
kubectl kustomize k8s
kubectl apply --dry-run=client -k k8s
```

Then deploy to a disposable development cluster and validate storage provisioning, startup order, database initialization, Kafka topic setup, Keycloak issuer resolution, CORS, and all external integrations before promoting to production.
