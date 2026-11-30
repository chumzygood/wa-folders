"""Migrate existing pages to the publisher's layout. Safe to run repeatedly."""
import argparse
from pathlib import Path

from publish_post import run

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site",type=Path,default=Path.cwd())
    run(parser.parse_args().site.resolve())
