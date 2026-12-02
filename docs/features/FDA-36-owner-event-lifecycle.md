# FDA-36 — Owner delays or cancels events

## Goal
Allow owners to communicate schedule changes and cancellation of their events.

## Scope
- Delay/reschedule an event by updating its date and/or hour.
- Cancel an event with an explicit confirmation step and reason where supported.
- Preserve the event record and its ticket/participant history.
- Return a clear updated lifecycle state to the UI.

## UI direction
Use a timeline/status presentation, a reschedule dialog with date/time controls, and a distinct but restrained cancellation confirmation. Show the impact on ticket holders and provide clear success/error feedback. Respect reduced-motion preferences.

## Business rules
- Only the owning restaurant can change an event.
- A cancelled event must not be offered for new ticket purchases.
- Do not silently delete tickets or participants when cancelling.
- Ticket refund/notification behavior must follow the repository's existing policy; do not invent payment or messaging behavior.

## Acceptance criteria
- Owner can reschedule and cancel only their own events.
- Cancellation requires confirmation.
- Event status and schedule refresh immediately after a successful API response.
- Existing ticket records remain traceable.
