import psycopg
import pytest
from psycopg import sql

from pipeline.config import database_url

TEST_DB = "rvd_test"


@pytest.fixture()
def conn():
    """A connection to an empty test database, recreated for every test."""
    base = database_url()
    with psycopg.connect(base, autocommit=True) as admin:
        admin.execute(sql.SQL("drop database if exists {} with (force)").format(sql.Identifier(TEST_DB)))
        admin.execute(sql.SQL("create database {}").format(sql.Identifier(TEST_DB)))
    test_url = base.rsplit("/", 1)[0] + "/" + TEST_DB
    with psycopg.connect(test_url) as connection:
        yield connection
