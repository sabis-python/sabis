from sabis.account_info import SDPInitialData, SDPLaterData
import pytest


def test_initial_missing(self):
    SDPInitialData.from_dict({})
