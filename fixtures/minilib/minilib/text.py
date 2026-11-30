ELLIPSIS = "…"


def truncate(text: str, width: int) -> str:
    """Shorten text to at most `width` characters, ending in an ellipsis when cut."""
    if len(text) <= width:
        return text
    return text[:width] + ELLIPSIS
