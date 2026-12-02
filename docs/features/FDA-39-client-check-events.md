# FDA-39 — Client checks events

## Goal
Let clients discover upcoming restaurant events and inspect their details.

## Scope
- Browse eligible events.
- Search and filter by event name/theme/date.
- Open event details including date, hour, theme, description and ticket price/availability when exposed by the API.
- Clearly distinguish upcoming, delayed and cancelled events.
- Provide a path to the ticket purchase flow when eligible.

## UI direction
A modern event discovery page with responsive event cards, optional featured event treatment, search/filter toolbar, date labels, detail modal/page and elegant hover/scroll transitions. Keep the visual language aligned with the owner event dashboard while optimizing the client journey.

## Data contract
Use Event: id, name, date, hour, theme, description. Display only public/client-visible fields and event states.

## Acceptance criteria
- Client can browse events without accessing owner-only management actions.
- Search and filters update the visible list.
- Cancelled or past events cannot be purchased.
- Event details remain usable on mobile and with keyboard navigation.
