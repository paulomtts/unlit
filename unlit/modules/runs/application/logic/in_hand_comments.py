from unlit.modules.runs.domain.published import Card


def changed_fields(before: Card, after: Card) -> tuple[str, ...]:
    """Those of `("title", "description")`, in that order, whose values differ between `before` and `after`.

    A `None` description reads as `""`. No other field is compared.
    """
    fields: list[str] = []
    if before.title != after.title:
        fields.append("title")
    if (before.description or "") != (after.description or ""):
        fields.append("description")
    return tuple(fields)
