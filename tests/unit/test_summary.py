from datetime import UTC, datetime

import pytest

from stats_loader.parser.activity import Activity
from stats_loader.parser.summary import Summary


def test_fill_defaults():
    s = Summary(
        id="2025-02-11T16:30:00Z",
        date=datetime(2025, 2, 11, 16, 30, 0, tzinfo=UTC),
        timeSeconds=1620,
        distanceMeters=7200.0,
    )
    s.fill_defaults()
    assert s.activity == Activity.CYCLING
    assert s.pace == "03:45"
    assert s.speedMetersPerSecond == 4.444444444444445


@pytest.mark.parametrize(
    "time_seconds, distance_meters, expected_pace",
    [
        (1620, 7200.0, "03:45"),  # 225.0 s/km
        (1797, 10000.0, "03:00"),  # 179.7 s/km
        (596, 10000.0, "01:00"),  # 59.6 s/km
        (1, 10000.0, "00:00"),  # 0.1 s/km
    ],
)
def test_pace_is_valid(time_seconds, distance_meters, expected_pace):
    s = Summary(
        id="test",
        date=datetime(2025, 2, 11, 16, 30, 0, tzinfo=UTC),
        timeSeconds=time_seconds,
        distanceMeters=distance_meters,
    )
    s.fill_defaults()
    assert s.pace is not None
    assert s.pace == expected_pace
    assert int(s.pace.split(":")[1]) < 60
