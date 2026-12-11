import pytest
from test_data.errors.register_errors import RegisterErrors as E


EMPTY_PASSWORD_CASES = [
    # required: лише пробіли/таби (порожній рядок зупиняє браузер, до бекенду не доходить)
    pytest.param("", id="empty"),
    pytest.param("     ", id="spaces-5"),
    pytest.param(" " * 6, id="spaces-6"),
    pytest.param("\t" * 6, id="tabs-6")
]

REGISTER_INVALID_PASSWORD_CASES = [
    # min:6 (рахуються символи, не байти)
    pytest.param("a", E.PASSWORD_MIN, id="1-char"),
    pytest.param("12345", E.PASSWORD_MIN, id="5-digits"),
    pytest.param("ab cd", E.PASSWORD_MIN, id="5-chars-with-space"),
    pytest.param("абвгд", E.PASSWORD_MIN, id="5-cyrillic"),
    pytest.param("😀" * 5, E.PASSWORD_MIN, id="5-emoji"),
    pytest.param("!@#$%", E.PASSWORD_MIN, id="5-special"),

    # max:255
    pytest.param("a" * 256, E.PASSWORD_MAX, id="256-latin"),
    pytest.param("я" * 256, E.PASSWORD_MAX, id="256-cyrillic"),
    pytest.param("😀" * 256, E.PASSWORD_MAX, id="256-emoji"),
    pytest.param("a" * 1000, E.PASSWORD_MAX, id="1000-latin"),
]