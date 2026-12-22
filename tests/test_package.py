import evalkit
import ragkit

import gatedrag


def test_foundations_import():
    assert evalkit.__name__ == "evalkit"
    assert ragkit.__name__ == "ragkit"
    assert gatedrag.__doc__
