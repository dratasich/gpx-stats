"""Integration test."""

import os
import sqlite3
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

from stats_loader.stats_repository import StatsRepository


@pytest.fixture
def data_dir():
    return "tests/data"


def test_load_script(data_dir: str):
    db_path = f"{int(datetime.now(UTC).timestamp())}_test.db"
    db_locations_path = f"{db_path.removesuffix('.db')}_locations.db"
    # load data to db
    subprocess.run(f"./load.sh {data_dir} {db_path}", shell=True, check=False)
    assert os.path.exists(db_path)
    assert os.path.exists(db_locations_path)
    db = StatsRepository(db_path)
    assert db.has_file("RunnerUp_2025-02-03-08-31-00_Running.gpx")
    assert not db.has_file("RunnerUp_2025-02-11-17-30-00_Cycling.gpx")
    assert db.has_file("RunnerUp_2025-02-11-17-30-00_Cycling.tcx")
    assert not db.has_file("RunnerUp_2025-02-15-11-00-00_Other.tcx")
    # cleanup
    os.remove(db_path)
    os.remove(db_locations_path)


def test_extra_location_db(data_dir: str):
    db_name = f"{int(datetime.now(UTC).timestamp())}"
    # load data to db
    subprocess.run(
        "uv run python stats_loader/importer.py"
        + f" --db {db_name}.db --db-locations {db_name}_locations.db"
        + f" {data_dir}/RunnerUp_2025-02-03-08-31-00_Running.gpx",
        shell=True,
        check=False,
    )
    assert os.path.exists(f"{db_name}.db")
    assert os.path.exists(f"{db_name}_locations.db")
    # cleanup
    os.remove(f"{db_name}.db")
    os.remove(f"{db_name}_locations.db")


def test_locations_in_same_db(data_dir: str, tmp_path):
    """By default, locations are stored in the same db as the summary."""
    db_path = tmp_path / "test.db"
    script = Path(__file__).parents[2] / "stats_loader" / "importer.py"
    gpx = Path(data_dir).resolve() / "RunnerUp_2025-02-03-08-31-00_Running.gpx"
    subprocess.run(
        f"{sys.executable} {script} --db {db_path} {gpx}",
        shell=True,
        check=False,
        cwd=tmp_path,
    )
    with sqlite3.connect(db_path) as con:
        tables = {
            row[0]
            for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
    assert "locations" in tables
