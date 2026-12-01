import tkinter as tk
import customtkinter as ctk

from enum import Enum

class DriveTrainType(Enum):
    SWERVE = 0
    TANK = 1
    OTHER = 2
    NONE = 3

class ShooterType(Enum):
    TURRET = 0
    FIXED = 1
    OTHER = 2
    NONE = 3

class AddTeamView(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.controller = None

        self.heading = ctk.CTkLabel(
            self,
            text="Undefined",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        self.heading.pack(pady=(20, 12), anchor="w")

        self.image_frame = ctk.CTkFrame(self, fg_color=("gray90", "gray16"))
        self.image_frame.pack(fill="both") # set expand=True, pady=(4, 12) if you want it to take up entire screen even when there is no img
        self.image_label = tk.Label(
            self.image_frame,
            text="Undefined",
            background="#242424",
            foreground="white",
        )
        self.image_label.pack(fill="both", expand=True, padx=4, pady=4)

        self.capture_button = ctk.CTkButton(
            self,
            text="Undefined"
        )
        self.capture_button.pack(anchor="w", pady=(8, 8))
        self.camera_status = ctk.CTkLabel(self, text="Undefined")
        self.camera_status.pack(anchor="w", pady=(0, 12))

        self.pit_scouting_grid = ctk.CTkFrame(self, height=90, corner_radius=8)
        self.pit_scouting_grid.pack(fill="x", expand=False, pady=(0, 12))

        self.match_grid = ctk.CTkScrollableFrame(self, height=220, orientation = "vertical", corner_radius=8)
        self.match_grid.pack(fill="both", expand=True, pady=(0, 12))

        button_row = ctk.CTkFrame(self, fg_color="transparent")
        button_row.pack(fill="x", expand=False, pady=(0, 12))

        self.save_button = ctk.CTkButton(
            button_row,
            text="Save Team Data",
            fg_color=("#2d8a4e", "#24753e"),
            hover_color=("#256f43", "#1d6034"),
            state="disabled",
        )
        self.save_button.pack(side="right", padx=(0, 8))

        self.cancel_button = ctk.CTkButton(
            button_row,
            text="Cancel",
            fg_color=("#b53a3a", "#8f3030"),
            hover_color=("#963131", "#742727"),
        )
        self.cancel_button.pack(side="right", padx=(0, 8))

    def set_save_enabled(self, enabled):
        self.save_button.configure(state="normal" if enabled else "disabled")

    def set_controller(self, controller):
        self.controller = controller 
        self.capture_button.configure(command=controller.open_camera)
        self.save_button.configure(command=controller.save_team_data)
        self.cancel_button.configure(command=controller.cancel)

    def add_team(self):
        self.controller.reset_state()
        self.heading.configure(text="Add Team")
        self.capture_button.configure(text="Scan QR Code")
        self.camera_status.configure(text="")

    def edit_team(self, team_number):
        self.controller.reset_state()
        self.heading.configure(text=f"Edit Team #{team_number}")
        self.capture_button.configure(text="Retake QR Code")
        self.camera_status.configure(text="Scan the team's QR code to quickly update the in-app database with any new information.")

        self.controller.load_team(team_number)

    def display_team_matches(self, matches):
        for child in self.match_grid.winfo_children():
            child.destroy()
        
        if not matches:
            ctk.CTkLabel(self.match_grid, text="No match data found.").grid(
                row=1, column=0, columnspan=2, sticky="w", padx=8, pady=6
            )
            return

        headings = [
            "Match",
            "Auton Fuel Scored",
            "Teleop Fuel Scored",
            "No Show",
            "Robot Disabled",
            "Beached",
            "Stuck on Bump",
            "Other Problem",
            "Climbed"
        ]

        for col, heading in enumerate(headings):
            #self.match_grid.grid_columnconfigure(col, weight=1)
            ctk.CTkLabel(self.match_grid, text=heading, font=ctk.CTkFont(weight="bold")).grid(
                row=0, column=col, sticky="w", padx=8, pady=6
            )

        for row, match in enumerate(matches, start=1):
            ctk.CTkLabel(self.match_grid, text=str(match.match_number)).grid(
                row=row, column=0, sticky="w", padx=8, pady=4
            )
            ctk.CTkLabel(self.match_grid, text=str(match.auton_fuel_scored)).grid(
                row=row, column=1, sticky="w", padx=8, pady=4
            )
            ctk.CTkLabel(self.match_grid, text=str(match.teleop_fuel_scored)).grid(
                row=row, column=2, sticky="w", padx=8, pady=4
            )

            boolean_fields = (
                ("no_show", 3),
                ("robot_disabled", 4),
                ("beached", 5),
                ("stuck_on_bump", 6),
                ("other_problem", 7),
                ("climbed", 8),
            )

            for field_name, column in boolean_fields:
                check_box = ctk.CTkCheckBox(
                    self.match_grid,
                    text="",
                    width=100,
                )

                def update_field(match=match, field_name=field_name, box=check_box):
                    setattr(match, field_name, bool(box.get()))

                check_box.configure(command=update_field)
                check_box.grid(row=row, column=column, sticky="w", padx=8, pady=4)
                
                if getattr(match, field_name):
                    check_box.select()
                else:
                    check_box.deselect()
    
    def display_team_pit_scouting(self, pit_scouting):
        for child in self.pit_scouting_grid.winfo_children():
            child.destroy()
        
        if not pit_scouting:
            ctk.CTkLabel(self.pit_scouting_grid, text="No pit scouting data found.").grid(
                row=1, column=0, columnspan=2, sticky="w", padx=8, pady=6
            )
            return

        headings = [
            "Team Number",
            "Robot Width",
            "Robot Length",
            "Robot Height",
            "Drive Train Type",
            "Shooter Type",
            "Max Fuel Capacity",
            "Navigates Bump",
            "Navigates Trench",
            "Has Auto",
            "Scores Moving",
            "Can Climb"
        ]

        for col, heading in enumerate(headings):
            ctk.CTkLabel(self.pit_scouting_grid, text=heading, font=ctk.CTkFont(weight="bold")).grid(
                row=0, column=col, sticky="w", padx=8, pady=6
            )
        ctk.CTkEntry(self.pit_scouting_grid, textvariable=tk.StringVar(value=str(pit_scouting.team_number)), state="readonly").grid(
            row=1, column=0, sticky="w", padx=8, pady=4
        )
        ctk.CTkEntry(self.pit_scouting_grid, textvariable=tk.StringVar(value=str(pit_scouting.robot_width))).grid(
            row=1, column=1, sticky="w", padx=8, pady=4
        )
        #ctk.CTkLabel(self.pit_scouting_grid, text=str(pit_scouting.team_number)).grid(
        #    row=1, column=0, sticky="w", padx=8, pady=4
        #)
        #ctk.CTkLabel(self.pit_scouting_grid, text=str(pit_scouting.robot_width)).grid(
        #    row=1, column=1, sticky="w", padx=8, pady=4
        #)
        ctk.CTkLabel(self.pit_scouting_grid, text=str(pit_scouting.robot_length)).grid(
            row=1, column=2, sticky="w", padx=8, pady=4
        )
        ctk.CTkLabel(self.pit_scouting_grid, text=str(pit_scouting.robot_height)).grid(
            row=1, column=3, sticky="w", padx=8, pady=4
        )

        drive_train_menu = ctk.CTkOptionMenu(
            self.pit_scouting_grid,
            values=[drive_type.name.title() for drive_type in DriveTrainType],
            command=lambda value: setattr(
                pit_scouting,
                "drive_train_type",
                next(
                    drive_type.value
                    for drive_type in DriveTrainType
                    if drive_type.name.title() == value
                ),
            ),
            width=100,
        )
        drive_train_menu.grid(row=1, column=4, sticky="w", padx=8, pady=4)
        try:
            drive_train_label = DriveTrainType(pit_scouting.drive_train_type).name.title()
        except ValueError:
            drive_train_label = DriveTrainType.OTHER.name.title()
        drive_train_menu.set(drive_train_label)

        shooter_menu = ctk.CTkOptionMenu(
            self.pit_scouting_grid,
            values=[shooter_type.name.title() for shooter_type in ShooterType],
            command=lambda value: setattr(
                pit_scouting,
                "shooter_type",
                next(
                    shooter_type.value
                    for shooter_type in ShooterType
                    if shooter_type.name.title() == value
                ),
            ),
            width=100,
        )
        shooter_menu.grid(row=1, column=5, sticky="w", padx=8, pady=4)
        try:
            shooter_label = ShooterType(pit_scouting.shooter_type).name.title()
        except ValueError:
            shooter_label = ShooterType.OTHER.name.title()
        shooter_menu.set(shooter_label)

        ctk.CTkLabel(self.pit_scouting_grid, text=str(pit_scouting.max_fuel_capacity)).grid(
            row=1, column=6, sticky="w", padx=8, pady=4
        )
        
        boolean_fields = (
                ("navigates_bump", 7),
                ("navigates_trench", 8),
                ("has_auto", 9),
                ("score_while_moving", 10),
                ("can_climb", 11)
            )

        for field_name, column in boolean_fields:
            check_box = ctk.CTkCheckBox(
                self.pit_scouting_grid,
                text="",
                width=100,
            )

            def update_field(pit_scouting=pit_scouting, field_name=field_name, box=check_box):
                setattr(pit_scouting, field_name, bool(box.get()))

            check_box.configure(command=update_field)
            check_box.grid(row=1, column=column, sticky="w", padx=8, pady=4)
                
            if getattr(pit_scouting, field_name):
                check_box.select()
            else:
                check_box.deselect()



