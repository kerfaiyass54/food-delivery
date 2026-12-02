# Restaurant Events and Tickets

This feature adds event management to the existing FoodDelivery API persistence model. It does not add authentication or event HTTP endpoints yet.

## Domain relationships

- A `Restaurant` organizes zero or more `Event` records.
- Each `Event` belongs to exactly one `Restaurant`.
- An `Event` has zero or more `Ticket` purchase records.
- Each `Ticket` belongs to exactly one `Event` and one `Client`.
- `Client` is the participant entity already used by the application.
- A client may buy at most one ticket for a given event. Different clients can each buy a ticket for the same event.

The ticket is the individual purchase record, not a reusable ticket category. Therefore a sold-out/capacity or ticket-type model can be added separately if required later.

## Tables

### Events

| Column | Type | Notes |
|---|---|---|
| Id | integer | Primary key, identity |
| Name | varchar(150) | Required |
| Date | date | Event calendar date |
| Hour | time | Local event start time |
| Theme | varchar(100) | Required |
| Description | varchar(2000) | Required |
| RestaurantId | integer | Required FK to Restaurants |

Indexes:
- `IX_Events_RestaurantId_Date` supports a restaurant's event calendar.
- `IX_Events_Date` supports date-based event discovery.

### Tickets

| Column | Type | Notes |
|---|---|---|
| Id | integer | Primary key, identity |
| DateBuy | timestamptz | Defaults to database current timestamp |
| Price | numeric(18,2) | Must be greater than zero |
| EventId | integer | Required FK to Events |
| ClientId | integer | Required FK to Clients; client is the participant |

Indexes:
- `IX_Tickets_ClientId` supports a participant's ticket history.
- Unique `IX_Tickets_EventId_ClientId` enforces at most one ticket per client per event. Its EventId prefix also supports event ticket lookup.

Foreign keys use RESTRICT so historical ticket purchases cannot be silently removed by deleting their event, restaurant, or client.

## Apply the migration (PowerShell)

From the repository root:

```powershell
dotnet ef database update --project FoodDelivery.Api --startup-project FoodDelivery.Api
```

If the EF CLI is not installed:

```powershell
dotnet tool install --global dotnet-ef --version 6.0.36
```

## Insert sample rows

After applying the migration, execute `FoodDelivery.Api/Database/seed-events-tickets.sql` against the FoodDelivery PostgreSQL database. The script selects the first existing restaurant and client instead of assuming their IDs. If either table is empty, it inserts no rows. It is safe to run more than once.

Example using psql:

```powershell
psql "$env:FOODDELIVERY_DATABASE_URL" -f FoodDelivery.Api/Database/seed-events-tickets.sql
```

The sample event is dated 15 January 2027 at 18:00 and the sample ticket price is 25.00. Change those values in the seed script if needed.

## Scope

This branch adds entities, EF Core relationships, database migration, indexes, model snapshot and sample seed SQL only. It intentionally does not add controllers, services, Angular screens, payment processing, ticket capacity, or authentication.
