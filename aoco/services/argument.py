import argparse

import aoco.strings as s
from aoco.constants import INIT_CLI_ARGUMENT


class ArgumentService:
    def __init__(self):
        self.parser = argparse.ArgumentParser(
            prog=s.help_app_name,
            description=s.help_app_description,
        )
        self.parser.add_argument(
            "-i",
            f"--{INIT_CLI_ARGUMENT}",
            action="store_true",
            help=s.help_init_command_description,
        )

        self.parser.add_argument(
            "-d", "--day", type=int, choices=range(1, 26),
            help="select a day directly (1–25)",
        )

    def parse_args(self) -> dict:
        return self.parser.parse_args().__dict__
