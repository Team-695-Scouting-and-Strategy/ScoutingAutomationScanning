from models.match_model import MatchModel
from models.pit_scouting_model import PitScoutingModel
from repositories.match_scouting_repository import MatchScoutingRepository
from repositories.pit_scouting_repository import PitScoutingRepository


def make_match(team_number=695, match_number=12):
    return MatchModel(
        team_number=team_number,
        match_number=match_number,
        auton_fuel_scored=21,
        teleop_fuel_scored=34,
        no_show=False,
        robot_disabled=True,
        beached=False,
        stuck_on_bump=True,
        other_problem=False,
        climbed=True,
    )


def make_pit_team(team_number=695):
    return PitScoutingModel(
        team_number=team_number,
        robot_width=27.5,
        robot_length=30.25,
        robot_height=18.75,
        can_climb=True,
        drive_train_type=0,
        shooter_type=1,
        max_fuel_capacity=24,
        navigates_bump=True,
        navigates_trench=False,
        has_auto=True,
        score_while_moving=False,
    )


def test_match_repository_crud(temp_database):
    repository = MatchScoutingRepository()
    match = make_match()

    repository.add(match)
    match_id = repository.get_id_from_team_and_match_number(695, 12)

    assert match_id is not None
    stored = repository.get_by_id(match_id)
    assert stored.team_number == 695
    assert stored.match_number == 12
    assert stored.robot_disabled is True
    assert stored.climbed is True

    stored.auton_fuel_scored = 99
    stored.no_show = True
    repository.edit(match_id, stored)

    edited = repository.get_by_id(match_id)
    assert edited.auton_fuel_scored == 99
    assert edited.no_show is True

    repository.remove(match_id)
    assert repository.get_by_id(match_id) is None


def test_match_repository_queries(temp_database):
    repository = MatchScoutingRepository()
    repository.add(make_match(team_number=695, match_number=1))
    repository.add(make_match(team_number=695, match_number=2))
    repository.add(make_match(team_number=696, match_number=1))

    assert repository.get_all_teams() == [695, 696]
    assert len(repository.get_by_team_number(695)) == 2
    assert len(repository.get_by_match_number(1)) == 2


def test_pit_repository_crud(temp_database):
    repository = PitScoutingRepository()
    team = make_pit_team()

    repository.add(team)
    stored = repository.get_team(695)

    assert stored.robot_width == 27.5
    assert stored.drive_train_type == 0
    assert stored.shooter_type == 1
    assert stored.can_climb is True

    stored.shooter_type = 3
    stored.max_fuel_capacity = 40
    repository.edit(695, stored)

    edited = repository.get_team(695)
    assert edited.shooter_type == 3
    assert edited.max_fuel_capacity == 40

    repository.remove(695)
    assert repository.get_team(695) is None


def test_pit_only_team_is_enumerated(temp_database):
    repository = PitScoutingRepository()
    repository.add(make_pit_team(team_number=700))
    assert repository.get_all_team_numbers() == [700]


def test_save_team_state_removes_stale_matches(temp_database):
    match_repository = MatchScoutingRepository()
    pit_repository = PitScoutingRepository()

    pit_repository.add(make_pit_team(team_number=695))
    match_repository.add(make_match(team_number=695, match_number=1))
    match_repository.add(make_match(team_number=695, match_number=2))

    match_repository.save_team_state(
        pit_team=make_pit_team(team_number=695),
        matches=[make_match(team_number=695, match_number=2)],
        original_team_number=695,
    )

    matches = match_repository.get_by_team_number(695)
    assert len(matches) == 1
    assert matches[0].match_number == 2


def test_save_team_state_moves_team_on_edit(temp_database):
    match_repository = MatchScoutingRepository()
    pit_repository = PitScoutingRepository()

    pit_repository.add(make_pit_team(team_number=695))
    match_repository.add(make_match(team_number=695, match_number=12))

    match_repository.save_team_state(
        pit_team=make_pit_team(team_number=696),
        matches=[make_match(team_number=696, match_number=12)],
        original_team_number=695,
    )

    assert pit_repository.get_team(695) is None
    assert match_repository.get_by_team_number(695) == []
    assert pit_repository.get_team(696) is not None
    assert match_repository.get_by_team_number(696)[0].match_number == 12
