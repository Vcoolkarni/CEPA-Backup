import os
import unittest

os.environ.setdefault("DATABASE_URL", "sqlite://")

from database import sqlalchemy_database_url


class DatabaseConfigTests(unittest.TestCase):
    def test_render_postgres_url_selects_psycopg3(self):
        self.assertEqual(
            sqlalchemy_database_url("postgresql://user:pass@db/name"),
            "postgresql+psycopg://user:pass@db/name",
        )
        self.assertEqual(
            sqlalchemy_database_url("postgres://user:pass@db/name"),
            "postgresql+psycopg://user:pass@db/name",
        )

    def test_sqlite_test_url_is_unchanged(self):
        self.assertEqual(sqlalchemy_database_url("sqlite://"), "sqlite://")

    def test_neon_pooler_url_keeps_tls_and_channel_binding_options(self):
        url = (
            "postgresql://user:placeholder@ep-demo-pooler.us-east-2.aws.neon.tech/"
            "neondb?sslmode=require&channel_binding=require"
        )
        self.assertEqual(
            sqlalchemy_database_url(url),
            url.replace("postgresql://", "postgresql+psycopg://", 1),
        )


if __name__ == "__main__":
    unittest.main()
