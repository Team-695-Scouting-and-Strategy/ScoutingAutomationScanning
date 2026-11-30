from repositories.match_scouting_repository import MatchScoutingRepository
from repositories.pit_scouting_repository import PitScoutingRepository
from camera import Camera
from qr_decoder import QRDecoder
from models.match_model import MatchModel
from models.pit_scouting_model import PitScoutingModel

class AddTeamController:
    def __init__(self, view, main_app):
        self.main_app = main_app
        self.match_scouting_repository = MatchScoutingRepository()
        self.pit_scouting_repository = PitScoutingRepository()
        self.view = view
        self.view.camera = Camera(self.view.winfo_toplevel(), on_scan=self.on_qr_scanned)

        self.pit_scouting_data = None
        self.match_scouting_data = None
    
    def open_camera(self):
        self.view.camera.show_video()

    def on_qr_scanned(self, qr_bytes):
        qr_decoder = QRDecoder()
        decoded = qr_decoder.decode(qr_bytes)

        pit_scouting = PitScoutingModel(
            team_number=decoded["team_number"],
            robot_width=decoded["robot_width"],
            robot_length=decoded["robot_length"],
            robot_height=decoded["robot_height"],
            can_climb=decoded["can_climb"],
            drive_train_type=decoded["drive_train"],
            shooter_type=decoded["shooter"],
            max_fuel_capacity=decoded["max_fuel_capacity"],
            navigates_bump=decoded["navigates_bump"],
            navigates_trench=decoded["navigates_trench"],
            has_auto=decoded["has_auto"],
            score_while_moving=decoded["score_while_moving"])
        
        match_scouting = []
        for match in decoded["matches"]:
            match_scouting.append(
                MatchModel(
                    team_number=decoded["team_number"],
                    match_number=match["match_number"],
                    auton_fuel_scored=match["auton_fuel_scored"],
                    teleop_fuel_scored=match["teleop_fuel_scored"],
                    no_show=match["no_show"],
                    robot_disabled=match["robot_disabled"],
                    beached=match["beached"],
                    stuck_on_bump=match["stuck_on_bump"],
                    other_problem=match["other_problem"],
                    climbed=match["climbed"]
                )
            )

        self.pit_scouting_data = pit_scouting
        self.match_scouting_data = match_scouting

        self.view.display_team_pit_scouting(pit_scouting)
        self.view.display_team_matches(match_scouting)

        self.view.image_label.configure(image="", text="QR code decoded")
        self.view.image_label.image = None
        self.view.camera_status.configure(text="QR code scanned.")
        self.view.set_save_enabled(True)

    def save_team_data(self):
        if self.pit_scouting_data is not None:
            existing_team = self.pit_scouting_repository.get_team(
                self.pit_scouting_data.team_number
            )
            if existing_team is None:
                self.pit_scouting_repository.add(self.pit_scouting_data)
            else:
                self.pit_scouting_repository.edit(
                    self.pit_scouting_data.team_number,
                    self.pit_scouting_data,
                )

        if self.match_scouting_data is not None:
            for match in self.match_scouting_data:
                match_id = self.match_scouting_repository.get_id_from_team_and_match_number(
                    match.team_number,
                    match.match_number,
                )
                if match_id is None:
                    self.match_scouting_repository.add(match)
                else:
                    self.match_scouting_repository.edit(match_id, match)

        self.reset_state()
        self.main_app.show_main_menu()

    def reset_state(self):
        self.pit_scouting_data = None
        self.match_scouting_data = None
        self.view.image_label.configure(text="No QR code captured")
        self.view.image_label.image = None
        self.view.camera_status.configure(text="")
        self.view.set_save_enabled(False)
        self.view.display_team_matches([])
        self.view.display_team_pit_scouting(None)

    # load existing team and draw in edit menu
    def load_team(self, team_number):
        matches = self.match_scouting_repository.get_by_team_number(team_number)
        self.match_scouting_data = matches
        self.view.display_team_matches(matches)

        pit_scouting_data = self.pit_scouting_repository.get_team(team_number)
        self.pit_scouting_data = pit_scouting_data
        self.view.display_team_pit_scouting(pit_scouting_data)
        self.view.set_save_enabled(pit_scouting_data is not None or bool(matches))

    def edit_team(self):
        pass
        

    def cancel(self):
        self.reset_state()
        self.main_app.show_main_menu()



