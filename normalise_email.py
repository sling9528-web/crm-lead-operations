"""Email normalisation utilities for CRM lead processing."""


def normalise_email(email: str) -> str:
    """Remove surrounding whitespace and convert an email to lowercase."""
    return email.strip().lower()


if __name__ == "__main__":
    examples = [
        (" alex.chen@example.invalid ", "alex.chen@example.invalid"),
        ("ALEX.CHEN@example.invalid", "alex.chen@example.invalid"),
        ("", ""),
        ("   ", ""),
    ]
    for raw, expected in examples:
        actual = normalise_email(raw)
        print(
            f"input={raw!r} output={actual!r} expected={expected!r} matches={actual == expected}"
        )
