import pytest

from drone_fault_tests.rig import Rig


@pytest.fixture
def rig(tmp_path):
    """Give every test a brand new drone, so that no test depends on another."""
    r = Rig(tmp_path)
    try:
        r.start()
        yield r
    finally:
        r.stop()
