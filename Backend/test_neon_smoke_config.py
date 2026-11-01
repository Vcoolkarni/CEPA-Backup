"""Offline safety checks for the fresh PostgreSQL smoke runner."""

import unittest
from unittest.mock import MagicMock, patch

from scripts.validate_fresh_postgres import (
    NonEmptyDatabaseError,
    require_empty_database,
    validate_pooled_database_url,
    validate_test_database_url,
)


class NeonSmokeConfigTests(unittest.TestCase):
    def test_direct_neon_url_requires_tls(self):
        validate_test_database_url(
            "postgresql://user:placeholder@ep-demo.us-east-2.aws.neon.tech/neondb?sslmode=require"
        )
        with self.assertRaisesRegex(ValueError, "TLS"):
            validate_test_database_url(
                "postgresql://user:placeholder@ep-demo.us-east-2.aws.neon.tech/neondb"
            )

    def test_neon_pooler_is_not_used_for_migrations(self):
        with self.assertRaisesRegex(ValueError, "direct Neon URL"):
            validate_test_database_url(
                "postgresql://user:placeholder@ep-demo-pooler.us-east-2.aws.neon.tech/neondb?sslmode=require"
            )

    def test_matching_pooled_url_is_accepted_for_api_smoke(self):
        direct = "postgresql://user:placeholder@ep-demo.us-east-2.aws.neon.tech/neondb?sslmode=require"
        pooled = "postgresql://user:placeholder@ep-demo-pooler.us-east-2.aws.neon.tech/neondb?sslmode=require"
        validate_pooled_database_url(direct, pooled)
        with self.assertRaisesRegex(ValueError, "same Neon endpoint"):
            validate_pooled_database_url(direct, pooled.replace("/neondb?", "/other?"))
        with self.assertRaisesRegex(ValueError, "TLS"):
            validate_pooled_database_url(direct, pooled.split("?")[0])

    def test_nonempty_public_schema_is_refused_before_migration(self):
        connection = MagicMock()
        connection.__enter__.return_value = connection
        connection.execute.side_effect = [
            MagicMock(fetchone=lambda: ("neondb",)),
            MagicMock(fetchone=lambda: ("existing_table",)),
        ]
        with patch("scripts.validate_fresh_postgres.psycopg.connect", return_value=connection):
            with self.assertRaises(NonEmptyDatabaseError):
                require_empty_database("postgresql://placeholder")
        self.assertEqual(connection.execute.call_count, 2)


if __name__ == "__main__":
    unittest.main()
