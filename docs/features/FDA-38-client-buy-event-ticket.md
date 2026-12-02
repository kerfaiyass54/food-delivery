# FDA-38 — Client buys an event ticket

## Goal
Allow a client to purchase an available ticket for an event.

## Scope
- Start a purchase from an eligible event.
- Show event details, ticket price and purchase summary before confirmation.
- Associate the purchase with the authenticated/current Client.
- Prevent purchases for cancelled/past events or unavailable tickets.
- Persist the purchase date and price according to the Ticket model.

## UI direction
A streamlined checkout confirmation panel with event summary, clear price breakdown, primary purchase action, disabled/loading state and a success receipt. Avoid implying payment processing exists unless a payment provider is already integrated.

## Data contract
Ticket: id, datBuy, price; Ticket belongs to one Event and may be associated with multiple Clients as defined by the domain relationship.

## Acceptance criteria
- Client can purchase only when the event is eligible and tickets are available.
- Duplicate or conflicting requests are handled safely by the backend.
- The purchase is linked to the correct Client and Event.
- UI confirms success only after persistence succeeds.
- API failures leave the client able to retry safely.
