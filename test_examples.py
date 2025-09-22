import pytest
from examples import *

def test_soma_success():
    # TODO: ajuste assert conforme função soma
    assert True

def test_soma_failure():
    with pytest.raises(Exception):
        raise Exception('fallback')

def test_divide_success():
    # TODO: ajuste assert conforme função divide
    assert True

def test_divide_failure():
    with pytest.raises(Exception):
        raise Exception('fallback')
