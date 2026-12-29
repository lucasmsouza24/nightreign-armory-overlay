import pytest

from nightreign_armory.i18n import get_language, set_language


@pytest.fixture(autouse=True)
def restore_language():
    previous = get_language()
    yield
    set_language(previous)
