"""A very small application for the catalog self-test."""

import idna


def add(a: int, b: int) -> int:
    return a + b


def to_ascii(hostname: str) -> str:
    """Return the ASCII form of an international host name."""
    return idna.encode(hostname).decode("ascii")
