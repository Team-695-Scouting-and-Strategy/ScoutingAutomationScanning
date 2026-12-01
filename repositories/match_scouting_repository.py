from contextlib import closing

from models.match_model import MatchModel
from database.database import get_connection

# repository layer between database and controller
# implements basic operations like
# add, remove, edit, get_all, get_by_id, get_by_team_number, get_by_match_number, get_by_team_and_match_number, etc. and allat jazz
class MatchScoutingRepository:
    @staticmethod
    def _from_row(row):
        return MatchModel(
            team_number=row["team_number"],
            match_number=row["match_number"],
            auton_fuel_scored=row["auton_fuel_scored"],
            teleop_fuel_scored=row["teleop_fuel_scored"],
            no_show=bool(row["no_show"]),
            robot_disabled=bool(row["robot_disabled"]),
            beached=bool(row["beached"]),
            stuck_on_bump=bool(row["stuck_on_bump"]),
            other_problem=bool(row["other_problem"]),
            climbed=bool(row["climbed"]),
        )

    @staticmethod
    def _values(match: MatchModel):
        return (
            match.team_number,
            match.match_number,
            match.auton_fuel_scored,
            match.teleop_fuel_scored,
            match.no_show,
            match.robot_disabled,
            match.beached,
            match.stuck_on_bump,
            match.other_problem,
            match.climbed,
        )

    def add(self, match: MatchModel):
        with closing(get_connection()) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT INTO match_scouting (
                        team_number, match_number, auton_fuel_scored, teleop_fuel_scored,
                        no_show, robot_disabled, beached, stuck_on_bump, other_problem, climbed
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    self._values(match)
                )
    
    def remove(self, match_id: int):
        with closing(get_connection()) as connection:
            with connection:
                connection.execute(
                    """
                    DELETE FROM match_scouting WHERE id = ?
                    """,
                    (match_id,)
                )

    def edit(self, match_id: int, updated_match: MatchModel):
        with closing(get_connection()) as connection:
            with connection:
                connection.execute(
                    """
                    UPDATE match_scouting
                    SET team_number = ?, match_number = ?, auton_fuel_scored = ?,
                        teleop_fuel_scored = ?, no_show = ?, robot_disabled = ?,
                        beached = ?, stuck_on_bump = ?, other_problem = ?, climbed = ?
                    WHERE id = ?
                    """,
                    (*self._values(updated_match), match_id)
                )

    def get_all(self):
        with closing(get_connection()) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    SELECT * FROM match_scouting
                    ORDER BY team_number, match_number, id
                    """
                )
                return [self._from_row(row) for row in cursor.fetchall()]
    
    def get_all_teams(self):
        with closing(get_connection()) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    SELECT DISTINCT team_number FROM match_scouting
                    ORDER BY team_number
                    """
                )
                return [row["team_number"] for row in cursor.fetchall()]

    def get_all_team_numbers(self):
        with closing(get_connection()) as connection:
            cursor = connection.execute(
                "SELECT DISTINCT team_number FROM match_scouting ORDER BY team_number"
            )
            return [row["team_number"] for row in cursor.fetchall()]

    def get_id_from_team_and_match_number(self, team_number: int, match_number: int):
        with closing(get_connection()) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    SELECT id FROM match_scouting WHERE team_number = ? AND match_number = ?
                    """,
                    (team_number, match_number)
                )
                row = cursor.fetchone()
                if row:
                    return row["id"]
                return None

    def get_by_id(self, match_id: int):
        with closing(get_connection()) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    SELECT * FROM match_scouting WHERE id = ?
                    """,
                    (match_id,)
                )
                row = cursor.fetchone()
                if row:
                    return self._from_row(row)
                return None

    def get_by_team_number(self, team_number: int):
        with closing(get_connection()) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    SELECT * FROM match_scouting WHERE team_number = ?
                    ORDER BY match_number, id
                    """,
                    (team_number,)
                )
                return [self._from_row(row) for row in cursor.fetchall()]

    def get_by_match_number(self, match_number: int):
        with closing(get_connection()) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    SELECT * FROM match_scouting WHERE match_number = ?
                    """,
                    (match_number,)
                )
                return [self._from_row(row) for row in cursor.fetchall()]

    def get_by_team_and_match_number(self, team_number: int, match_number: int):
        with closing(get_connection()) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    SELECT * FROM match_scouting WHERE team_number = ? AND match_number = ?
                    """,
                    (team_number, match_number)
                )
                row = cursor.fetchone()
                if row:
                    return self._from_row(row)
                return None

    def save_team_state(self, pit_team, matches, original_team_number=None):
        """Atomically reconcile pit and match data for a team."""
        new_team_number = pit_team.team_number if pit_team is not None else (
            matches[0].team_number if matches else original_team_number
        )

        with closing(get_connection()) as connection:
            with connection:
                if original_team_number is not None and original_team_number != new_team_number:
                    connection.execute(
                        "DELETE FROM match_scouting WHERE team_number = ?",
                        (original_team_number,),
                    )
                    connection.execute(
                        "DELETE FROM pit_scouting WHERE team_number = ?",
                        (original_team_number,),
                    )

                if pit_team is not None:
                    connection.execute(
                        """
                        INSERT INTO pit_scouting (
                            team_number, robot_width, robot_length, robot_height,
                            can_climb, drive_train_type, shooter_type, max_fuel_capacity,
                            navigates_bump, navigates_trench, has_auto, score_while_moving
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(team_number) DO UPDATE SET
                            robot_width = excluded.robot_width,
                            robot_length = excluded.robot_length,
                            robot_height = excluded.robot_height,
                            can_climb = excluded.can_climb,
                            drive_train_type = excluded.drive_train_type,
                            shooter_type = excluded.shooter_type,
                            max_fuel_capacity = excluded.max_fuel_capacity,
                            navigates_bump = excluded.navigates_bump,
                            navigates_trench = excluded.navigates_trench,
                            has_auto = excluded.has_auto,
                            score_while_moving = excluded.score_while_moving
                        """,
                        (
                            pit_team.team_number,
                            pit_team.robot_width,
                            pit_team.robot_length,
                            pit_team.robot_height,
                            pit_team.can_climb,
                            pit_team.drive_train_type,
                            pit_team.shooter_type,
                            pit_team.max_fuel_capacity,
                            pit_team.navigates_bump,
                            pit_team.navigates_trench,
                            pit_team.has_auto,
                            pit_team.score_while_moving,
                        ),
                    )

                match_numbers = [match.match_number for match in (matches or [])]
                if new_team_number is not None:
                    if match_numbers:
                        placeholders = ",".join("?" for _ in match_numbers)
                        connection.execute(
                            f"DELETE FROM match_scouting WHERE team_number = ? "
                            f"AND match_number NOT IN ({placeholders})",
                            (new_team_number, *match_numbers),
                        )
                    else:
                        connection.execute(
                            "DELETE FROM match_scouting WHERE team_number = ?",
                            (new_team_number,),
                        )

                for match in (matches or []):
                    connection.execute(
                        """
                        INSERT INTO match_scouting (
                            team_number, match_number, auton_fuel_scored, teleop_fuel_scored,
                            no_show, robot_disabled, beached, stuck_on_bump, other_problem, climbed
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(team_number, match_number) DO UPDATE SET
                            auton_fuel_scored = excluded.auton_fuel_scored,
                            teleop_fuel_scored = excluded.teleop_fuel_scored,
                            no_show = excluded.no_show,
                            robot_disabled = excluded.robot_disabled,
                            beached = excluded.beached,
                            stuck_on_bump = excluded.stuck_on_bump,
                            other_problem = excluded.other_problem,
                            climbed = excluded.climbed
                        """,
                        self._values(match),
                    )

