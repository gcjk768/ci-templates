from app.calc import add, to_ascii


def test_add() -> None:
    assert add(2, 3) == 5


def test_to_ascii() -> None:
    assert to_ascii("bücher.example") == "xn--bcher-kva.example"
