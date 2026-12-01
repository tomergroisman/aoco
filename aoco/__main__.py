from aoco.app import App
from aoco.command_manager import CommandManager
from aoco.constants import STORAGE_FILENAME
from aoco.services.advent_of_code import AdventOfCodeService
from aoco.services.argument import ArgumentService
from aoco.services.storage import StorageService

def main():
    args = ArgumentService().parse_args()
    storage_service = StorageService(STORAGE_FILENAME)
    advent_of_code_service = AdventOfCodeService(storage_service)
    cmd = CommandManager(advent_of_code_service, storage_service)
    App(cmd=cmd, args=args).run()


if __name__ == "__main__":
    main()
