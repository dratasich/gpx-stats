#!/usr/bin/env python3

# %% imports
import logging
import math
import os
from datetime import UTC, datetime

import pandas as pd
import xmltodict

from .activity import Activity
from .parser import Parser
from .summary import Summary

logger = logging.getLogger(__name__)


class TCXParser(Parser):
    def __init__(self):
        # default values
        self._filename: str | None = None
        self._id: str | None = None
        self._df: pd.DataFrame | None = None

    @property
    def filename(self) -> str | None:
        return self._filename

    @property
    def id(self) -> str | None:
        return self._id

    def parse(self, filename):
        """Parse tcx file."""
        with open(filename, "r") as f:
            data = f.read()
        self._tcx = xmltodict.parse(data, force_list=("Lap",))
        try:
            self._id = self._tcx["TrainingCenterDatabase"]["Activities"]["Activity"][
                "Id"
            ]
            logger.info(f"Parsed tcx file with id {self._id}.")
            self._filename = os.path.basename(filename)
        except KeyError:
            raise ValueError("No id found.")

    def summary(self) -> Summary:
        """Returns some statistics."""
        assert self._id is not None, "Something already went wrong at parsing."

        try:
            laps = self._tcx["TrainingCenterDatabase"]["Activities"]["Activity"]["Lap"]
            start_time = datetime.fromisoformat(laps[0]["@StartTime"])
            duration = math.fsum(float(lap["TotalTimeSeconds"]) for lap in laps)
            distance = math.fsum(float(lap["DistanceMeters"]) for lap in laps)
        except KeyError:
            raise ValueError("No activity/lap data found.")

        # Keep the existing naive UTC dates for the summary table.
        if start_time.tzinfo is not None:
            start_time = start_time.astimezone(UTC).replace(tzinfo=None)

        stats = Summary(
            id=self._id,
            date=start_time,
            timeSeconds=round(duration),
            distanceMeters=distance,
        )

        stats.fill_defaults()
        stats.activity = Activity.guess(self._filename, stats.speedMetersPerSecond)

        return stats
