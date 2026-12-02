# Restaurant Events and Tickets

## Domain

- A restaurant organizes many events; every event belongs to one restaurant.
- An event has many ticket purchase records.
- A ticket belongs to one event and one client participant.
- The database enforces at most one ticket per client per event.
- Ticket price is stored on the event as the current advertised price and copied onto the ticket at purchase time, preserving the historical purchase price.
- Event status is `Scheduled`, `Delayed`, or `Cancelled`.
- Event sales are capped at the restaurant's configured capacity. This uses the existing Restaurant.Capacity field; no separate event-capacity field exists.

## Database

The original `20261202180000_AddRestaurantEventsAndTickets` migration creates Events and Tickets with their foreign keys and indexes. The `20261202190000_AddEventLifecycleAndTicketPricing` migration adds event status, cancellation reason and ticket price.

Apply migrations from the repository root:

```powershell
dotnet ef database update --project FoodDelivery.Api --startup-project FoodDelivery.Api
```

The API registers JSON converters for .NET 6 DateOnly and TimeOnly values. Dates use `yyyy-MM-dd`; times use `HH:mm:ss` in API responses and accept `HH:mm` or `HH:mm:ss` requests.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/events` | Browse events |
| GET | `/api/events/{eventId}` | Read event details |
| GET | `/api/owners/{ownerId}/events` | List events for the owner's restaurant |
| POST | `/api/owners/{ownerId}/events` | Create event |
| PUT | `/api/owners/{ownerId}/events/{eventId}` | Update event details and advertised ticket price |
| POST | `/api/owners/{ownerId}/events/{eventId}/delay` | Reschedule event and mark it Delayed |
| POST | `/api/owners/{ownerId}/events/{eventId}/cancel` | Cancel event; preserve tickets |
| GET | `/api/owners/{ownerId}/events/{eventId}/tickets` | View ticket holders |
| POST | `/api/clients/{clientId}/events/{eventId}/tickets` | Purchase one ticket |
| GET | `/api/clients/{clientId}/tickets` | View client's event tickets |

## Business rules

- An event must be scheduled for today or a future date.
- Only the restaurant associated with the supplied owner ID can manage its events.
- Cancelled events cannot be edited, rescheduled or purchased.
- A client cannot purchase twice for the same event.
- Ticket purchase uses a serializable database transaction and the unique EventId/ClientId index to guard concurrent duplicate purchases.
- Ticket purchase is rejected when the number of tickets sold reaches the restaurant capacity.
- Cancelling an event does not delete tickets or issue refunds.
- Payment processing, participant notifications and refund handling are not integrated by this feature.

## Current demo identity model

The application currently passes owner/client IDs through its existing app configuration and route conventions. These endpoints follow that established project pattern; they do not introduce authenticated identity or authorization. Before production, derive owner/client identity from authenticated claims and apply authorization policies instead of trusting IDs supplied in URLs.

## Sample rows

Run `FoodDelivery.Api/Database/seed-events-tickets.sql` after applying migrations. It selects an existing restaurant and client, and can be safely re-run.
