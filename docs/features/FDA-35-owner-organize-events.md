# FDA-35 — Owner organizes events

## Goal
Allow an owner to create and maintain restaurant events.

## Scope
- Create an event with name, date, hour, theme and description.
- Edit an existing event.
- Validate required fields and reject dates/hours that violate the backend's event rules.
- Associate every event with the owner's restaurant on the server; never trust a restaurant id supplied by the browser.

## UI direction
A focused create/edit experience with a clean form, date/time controls, character guidance, inline validation, save/cancel actions and a polished event preview. Use responsive Bootstrap-compatible components, restrained motion and accessible focus states.

## Data contract
Event: id, name, date, hour, theme, description. The restaurant-to-event relationship is one-to-many.

## Acceptance criteria
- Valid events can be created and edited.
- Invalid input is explained inline and cannot be submitted.
- Successful saves update the event list and detail view.
- Server-side ownership is enforced.
- Loading and API failure states are handled.
