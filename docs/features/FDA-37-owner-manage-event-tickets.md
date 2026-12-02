# FDA-37 — Owner manages event tickets

## Goal
Give owners visibility and control over tickets associated with their events.

## Scope
- View tickets for an event with purchase date and price.
- See total tickets, sold tickets and remaining availability when capacity is defined.
- Configure ticket price and availability only where the existing domain model supports it.
- Inspect participant/purchaser associations.

## UI direction
An event ticket workspace with summary metrics, sortable ticket table, participant details dialog and clear empty states. Use compact tables on desktop and stacked ticket cards on mobile, with subtle row transitions and accessible actions.

## Data contract
Ticket: id, datBuy, price. Each ticket belongs to one event and may be associated with one or more participants (Client). Keep the existing relationship semantics; do not model a ticket as a one-to-one purchaser.

## Acceptance criteria
- Owner can only manage tickets for their own restaurant's events.
- Ticket purchase date and price are displayed accurately.
- Participant associations are visible.
- Ticket totals are derived from persisted data, not hardcoded.
