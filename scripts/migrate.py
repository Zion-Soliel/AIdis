#!/usr/bin/env python3
"""Database migration runner.

Usage:
    python scripts/migrate.py            # Initialize (idempotent)
    python scripts/migrate.py --reset    # Drop all tables and re-initialize

Idempotent: uses IF NOT EXISTS for all DDL statements.
"""

import argparse
import os
import sys

# Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.infrastructure.db.connection import get_connection, close_connection
from app.infrastructure.db.init import initialize_db, reset_db
from app.shared.logger import setup_logger

logger = setup_logger("migrate")


def main():
    parser = argparse.ArgumentParser(description="Database migration runner")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Drop all tables and re-initialize the database",
    )
    args = parser.parse_args()

    if args.reset:
        confirm = input(
            "WARNING: This will delete ALL data. Type 'yes' to confirm: "
        )
        if confirm.lower() != "yes":
            logger.info("Reset cancelled")
            return
        reset_db()
        logger.info("Database reset and re-initialized successfully")
    else:
        initialize_db()
        logger.info("Database initialized successfully")

    close_connection()


if __name__ == "__main__":
    main()
