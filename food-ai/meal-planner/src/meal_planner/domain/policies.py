from datetime import date, time, timedelta

from meal_planner.domain.models import MenuItem


def is_restaurant_open(
    item: MenuItem,
    target_date: date,
    requested_time: time | None,
) -> bool:
    if item.restaurant_status != 2:
        return False

    opens, closes = item.time_open, item.time_close
    schedule_date = target_date
    if requested_time is not None and opens is not None and closes is not None:
        if opens > closes and requested_time <= closes:
            schedule_date = target_date - timedelta(days=1)

    weekday = schedule_date.strftime("%A")
    if weekday not in item.operating_days or weekday in item.off_days:
        return False

    if requested_time is None:
        return True
    if opens is None or closes is None:
        return False
    if opens <= closes:
        return opens <= requested_time <= closes
    return requested_time >= opens or requested_time <= closes
