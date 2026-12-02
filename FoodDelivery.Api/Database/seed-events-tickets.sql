-- Demo seed data for restaurant events and tickets.
-- Uses the first existing Restaurant and Client so no assumed FK IDs are required.
-- If either table is empty, this script safely inserts zero rows.
BEGIN;

INSERT INTO "Events" ("Name", "Date", "Hour", "Theme", "Description", "RestaurantId")
SELECT
    'Community Dinner Night',
    DATE '2027-01-15',
    TIME '18:00',
    'Community',
    'A shared dinner event with a seasonal menu and a welcoming atmosphere.',
    restaurant."Id"
FROM "Restaurants" AS restaurant
WHERE restaurant."Id" = (SELECT MIN("Id") FROM "Restaurants")
  AND NOT EXISTS (
      SELECT 1 FROM "Events" WHERE "Name" = 'Community Dinner Night'
  );

INSERT INTO "Tickets" ("DateBuy", "Price", "EventId", "ClientId")
SELECT
    CURRENT_TIMESTAMP,
    25.00,
    event."Id",
    client."Id"
FROM "Events" AS event
CROSS JOIN LATERAL (
    SELECT "Id" FROM "Clients" ORDER BY "Id" LIMIT 1
) AS client
WHERE event."Name" = 'Community Dinner Night'
ON CONFLICT ("EventId", "ClientId") DO NOTHING;

COMMIT;
