# FDA-34 — Owner checks events

## Goal
Give restaurant owners a clear operational view of every event organized by their restaurant.

## Scope
- List events belonging to the authenticated/current owner restaurant.
- Show name, date, hour, theme, description, lifecycle status and ticket availability.
- Search by event name/theme and filter by upcoming, past, delayed and cancelled.
- Open an event detail view with its tickets and participant count.
- Provide empty, loading and recoverable error states.

## UI direction
A responsive event-management dashboard: compact KPI cards, searchable/filterable event list, clear status chips, event detail drawer/dialog, skeleton loading and subtle entrance/hover transitions. Keep typography, spacing, colors and controls consistent with the existing Bootstrap-based Angular UI.

## Data contract
Use the shared Event model: id, name, date, hour, theme, description. Event belongs to a restaurant; do not expose another restaurant's events.

## Acceptance criteria
- Owner sees only events belonging to their restaurant.
- Search and filters can be combined and reset.
- Event details show ticket totals and availability without exposing another owner's data.
- Keyboard navigation, labels and responsive mobile layout are supported.
- No fake success states; API errors are visible and actionable.
