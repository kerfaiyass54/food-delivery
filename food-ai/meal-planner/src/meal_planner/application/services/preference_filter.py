from meal_planner.domain.models import MenuItem


def filter_by_preferences(
    items: list[MenuItem],
    preferred_terms: tuple[str, ...],
) -> tuple[list[MenuItem], bool]:
    terms = tuple(term.casefold().strip() for term in preferred_terms if term.strip())
    if not terms:
        return items, False

    ranked = []
    for item in items:
        text = f"{item.product_name} {item.product_type} {item.chef_speciality}".casefold()
        matches = sum(term in text for term in terms)
        if matches:
            ranked.append((matches, item.product_id, item))
    if not ranked:
        return items, True
    ranked.sort(key=lambda row: (-row[0], row[1]))
    return [row[2] for row in ranked], False
