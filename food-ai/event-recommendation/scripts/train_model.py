"""Train an implicit-feedback ranker from historical event ticket purchases."""
import asyncio
from pathlib import Path
import asyncpg
import joblib
from sklearn.ensemble import RandomForestClassifier
from event_recommendation.application.feature_builder import EventFeatureBuilder
from event_recommendation.core.config import get_settings
from event_recommendation.domain.models import EventCandidate

QUERY = """
SELECT e."Id" event_id, e."Name" event_name, e."Date"::text event_date,
 e."Hour"::text event_hour, e."Theme" theme, e."Description" description,
 e."TicketPrice" ticket_price, r."Id" restaurant_id, r."Name" restaurant_name,
 r."Address" restaurant_address, COUNT(t."Id")::int popularity,
 EXISTS(SELECT 1 FROM "Tickets" mine WHERE mine."EventId"=e."Id"
        AND mine."ClientId"=c."Id") purchased, c."Budget" budget
FROM "Clients" c CROSS JOIN "Events" e
JOIN "Restaurants" r ON r."Id"=e."RestaurantId"
LEFT JOIN "Tickets" t ON t."EventId"=e."Id"
WHERE e."Status"='Scheduled' AND e."Date">=CURRENT_DATE
 AND e."TicketPrice"<=c."Budget"
GROUP BY e."Id",r."Id",c."Id"
"""

async def main():
    settings = get_settings()
    pool = await asyncpg.create_pool(settings.postgres_dsn)
    try:
        rows = await pool.fetch(QUERY)
        builder, features, labels = EventFeatureBuilder(), [], []
        for row in rows:
            candidate = EventCandidate(
                event_id=row["event_id"], event_name=row["event_name"],
                event_date=row["event_date"], event_hour=row["event_hour"],
                theme=row["theme"], description=row["description"],
                ticket_price=float(row["ticket_price"]), restaurant_id=row["restaurant_id"],
                restaurant_name=row["restaurant_name"], restaurant_address=row["restaurant_address"],
                popularity=row["popularity"])
            features.append(builder.build(candidate, float(row["budget"])))
            labels.append(1 if row["purchased"] else 0)
        if len(set(labels)) < 2:
            raise RuntimeError("Training requires both purchased and unpurchased examples.")
        model = RandomForestClassifier(n_estimators=200, max_depth=8,
                                       class_weight="balanced", random_state=42)
        model.fit(features, labels)
        model.model_version_ = "event-ranker-v1"
        target = Path(settings.model_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, target)
        print(f"Saved {target} from {len(labels)} client-event examples.")
    finally:
        await pool.close()

if __name__ == "__main__":
    asyncio.run(main())
