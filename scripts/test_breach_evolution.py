"""Check the unit and timing of the two breach curves."""

import unittest

import pandas as pd
from breach_evolution import first_starts, series


class TestBreachEvolution(unittest.TestCase):
    def test_entry_is_the_first_dated_row_regardless_of_source_order(self):
        roster = pd.DataFrame(
            {
                "email": ["a", "a", "a", "b", "c"],
                "leg_start_date": [None, "2019-01-01", "2013-01-01", None, None],
                "cc3": ["USA", "USA", "USA", "SGP", "GBR"],
                "leg_start_year": [2025, 2019, 2013, 2015, 2025],
            }
        )
        for frame in [roster, roster.iloc[::-1]]:
            self.assertEqual(
                first_starts(frame).to_dict(),
                {"a": pd.Timestamp("2013-01-01"), "b": pd.Timestamp("2016-01-15")},
            )

    def test_breach_is_counted_from_the_later_of_entry_and_incident(self):
        days = pd.date_range("2020-01-01", periods=4)
        addresses = pd.DataFrame(
            {
                "start": [days[0], days[2], days[2], days[3]],
                "breach": [days[1], days[0], days[2], pd.NaT],
            },
            index=list("abcd"),
        )
        curve = series(addresses, days)
        self.assertEqual(curve.n_emails.tolist(), [1, 1, 3, 4])
        self.assertEqual(curve.n_breached_emails.tolist(), [0, 1, 3, 3])
        with self.assertRaises(ValueError):
            series(pd.concat([addresses, addresses]), days)
