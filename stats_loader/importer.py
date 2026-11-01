#!/usr/bin/env python3

# %% imports
import argparse
import logging
import os.path
import sys

from gpxpy.gpx import GPXXMLSyntaxException

from stats_loader.parser.gpx import GPXParser
from stats_loader.parser.parser import Parser
from stats_loader.parser.tcx import TCXParser
from stats_loader.stats_repository import StatsRepository

# %% parse cli arguments
argparser = argparse.ArgumentParser("Activity summary importer.")
argparser.add_argument("path", type=str, help="path to input file")
argparser.add_argument("--db", type=str, help="path to db", default="db/gpx.db")
argparser.add_argument(
    "--db-locations",
    type=str,
    default=None,
    help="path to db for locations (default: same as --db)",
)
args = argparser.parse_args()

# %% init logger
logging.basicConfig(
    level=logging.INFO, format="[%(asctime)s] [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

logger.info(f"Load '{args.path}'...")

# %% database setup
db_locations = args.db_locations or args.db
if db_locations != args.db:
    repo = StatsRepository(args.db, db_locations)
else:
    repo = StatsRepository(args.db)

# %% check if file exists in database
if repo.has_file(args.path):
    sys.exit(os.EX_DATAERR)


def tcx_backup() -> Parser:
    if args.path.endswith(".gpx"):
        path = args.path.replace(".gpx", ".tcx")
    elif args.path.endswith(".tcx"):
        path = args.path
    else:
        logger.warning(f"{args.path}: Unknown file format/ending - skip.")

    # check if file exists anyway
    if not os.path.exists(path):
        logger.info("No TCX for backup.")
        sys.exit(os.EX_DATAERR)

    # check if file exists in database
    if repo.has_file(path):
        sys.exit(os.EX_DATAERR)

    # try with tcx
    logger.info("Backup: try TCX")
    logger.info(f"Load '{path}'...")
    parser = TCXParser()
    try:
        parser.parse(path)
    except FileNotFoundError as e:
        logger.error(f"No TCX file found (backup for {args.path}). {e}")
    except (ValueError, GPXXMLSyntaxException) as e:
        logger.warning(e)
        sys.exit(os.EX_DATAERR)

    return parser


# %% setup parser
parser: Parser | None = None
if args.path.endswith(".gpx"):
    parser = GPXParser()
elif args.path.endswith(".tcx"):
    parser = TCXParser()
else:
    raise ValueError(f"{args.path}: Unknown file format/ending")


# %% parse file
assert parser is not None
try:
    parser.parse(args.path)
except (ValueError, GPXXMLSyntaxException) as e:
    logger.warning(e)
    parser = tcx_backup()
# %% check if data with same id exists in database
if parser.id is None:
    logger.error("No GPX/TCX id found (error while parsing?).")
    sys.exit(os.EX_DATAERR)
if repo.has_id(parser.id):
    sys.exit(os.EX_DATAERR)

# %% read route/points and extract the summary / stats from it
try:
    stats = parser.summary()
    logger.debug(stats)
    # get and save locations (gpx only)
    repo.save_location(parser.locations())
except ValueError as e:
    logger.warning(e)
    parser = tcx_backup()
    try:
        stats = parser.summary()
    except ValueError as e:
        logger.warning(e)
        sys.exit(os.EX_DATAERR)
except NotImplementedError:
    logger.debug("Probably a tcx without locations ;)")

# %% save summary to db
repo.save_summary(stats)

# %% save meta data
assert parser.filename is not None, "With a summary we must also have a filename."
repo.save_file(parser.metadata)
