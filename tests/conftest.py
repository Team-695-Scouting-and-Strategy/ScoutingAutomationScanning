import sqlite3

import pytest

import database.database as database
import repositories.match_scouting_repository as match_repository
import repositories.pit_scouting_repository as pit_repository


@pytest.fixture
def temp_database(tmp_path, monkeypatch):
    database_path = tmp_path / "test.db"

    def get_test_connection():
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        return connection

    monkeypatch.setattr(database, "get_connection", get_test_connection)
    monkeypatch.setattr(match_repository, "get_connection", get_test_connection)
    monkeypatch.setattr(pit_repository, "get_connection", get_test_connection)

    database.initialize_database()
    return database_path
