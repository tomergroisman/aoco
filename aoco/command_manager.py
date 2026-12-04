import asyncio
import re
from pathlib import Path
from termcolor import colored
from termcolor._types import Color

import aoco.strings as s
from aoco.constants import SESSION_TOKEN_KEY, YEAR_KEY, CONSUMER_ROOT_DIRNAME
from aoco.services.advent_of_code import AdventOfCodeService
from aoco.services.file import FileService
from aoco.services.logger import LoggerService
from aoco.services.prompt import PromptService
from aoco.services.runner import SolutionExecutionError
from aoco.services.storage import StorageService
from aoco.utils import (
    get_blueprint_dir,
    get_consumer_days_dir,
    clear,
    get_consumer_day_dir,
    get_consumer_day_solution_file,
    get_consumer_day_input_file,
    get_consumer_day_input_test_file,
)


class CommandManager:
    def __init__(
        self,
        advent_of_code_service: AdventOfCodeService,
        storage_service: StorageService,
    ):
        self.advent_of_code_service = advent_of_code_service
        self.storage_service = storage_service

    def verify_initialization(self, force_init: bool):
        should_initialize = force_init or self._has_prerequisites_violation
        if should_initialize:
            self._initialize()

    def select_day(self, day: int | None = None) -> str:
        initial_date = min(self._get_last_finished_day() + 1, 25)
        selected_day = day or PromptService.select(
            text=s.day_selection_select_day,
            options=[(day, s.day_selection_day(str(day))) for day in range(1, 26)],
            initial_value=initial_date,
        )
        selected_day = str(selected_day)
        self.advent_of_code_service.set_input_as_file(selected_day)
        return selected_day

    def watch_solutions(self, day: str):
        asyncio.run(self._watch_solutions(day))

    async def _watch_solutions(self, day: str):
        paths = (get_consumer_day_solution_file(day), get_consumer_day_input_file(day),
                 get_consumer_day_input_test_file(day))
        while True:
            snapshot = _file_snapshot(paths)
            clear()
            self._print_solution_run_header(day)
            try:
                LoggerService.log(colored("OUTPUT", color="cyan", attrs=["bold"]))
                changed, result = await _run_or_change(
                    self.advent_of_code_service.run_solution(day), paths, snapshot
                )
                if changed:
                    continue
            except SolutionExecutionError as exc:
                LoggerService.log(str(exc))
                LoggerService.log("\nWaiting for a file change (Ctrl+C to quit)...")
                await _wait_for_change(paths, snapshot)
                continue
            if result is None:
                return LoggerService.log(s.run_phase_well_done)

            self._print_answer(result.display_answer)
            message = s.run_phase_should_continue if result.is_test else s.run_phase_should_submit
            choice = await _confirm_or_change(message, paths, snapshot)
            if choice is True and _file_snapshot(paths) == snapshot:
                self.advent_of_code_service.advance_solution(day, answer=result.answer)
            elif choice is False:
                LoggerService.log("Waiting for a file change (Ctrl+C to quit)...")
                await _wait_for_change(paths, snapshot)

    def _initialize(self):
        self._set_storage()
        self._set_blueprint()

    def _set_year(self):
        year = PromptService.text(s.init_selection_year)
        self.storage_service.set(YEAR_KEY, year)

    def _set_session_token(self):
        session_token = PromptService.text(s.init_selection_session)
        self.storage_service.set(SESSION_TOKEN_KEY, session_token)

    def _set_storage(self):
        self._set_session_token()
        self._set_year()

    def _print_solution_run_header(self, day: str):
        color: Color = "blue"
        solution_run_state = self.advent_of_code_service.get_solution_run_state(day)
        text = colored(s.run_phase_header_prefix, color=color, attrs=["bold", "reverse"])
        text += colored(f"\t{s.run_phase_header(solution_run_state.part, day)}", color=color, attrs=["bold"])
        if solution_run_state.is_test:
            text += colored(f" {s.run_phase_header_suffix}", color=color)
        LoggerService.log(text)

    @staticmethod
    def _print_answer(answer: str):
        LoggerService.log(f"\t{s.run_phase_answer(colored(answer, attrs=["bold"]))}\n")


    @staticmethod
    def _set_blueprint():
        blueprint_dir = get_blueprint_dir()
        consumer_days_dir = get_consumer_days_dir()
        FileService.create_dir_gracefully(consumer_days_dir)
        template = blueprint_dir / "template.py"
        target = Path(CONSUMER_ROOT_DIRNAME) / "template.py"
        if not target.exists():
            FileService.copy(template, target)
        gitignore = Path(CONSUMER_ROOT_DIRNAME) / ".gitignore"
        if not gitignore.exists():
            FileService.copy(blueprint_dir / ".gitignore", gitignore)

    @staticmethod
    def _get_last_finished_day() -> int:
        days_dir = get_consumer_days_dir()
        if not days_dir.is_dir():
            return 0
        days = [int(match.group(1)) for entry in days_dir.iterdir()
                if entry.is_dir() and (match := re.fullmatch(r"day(\d+)", entry.name))
                and 1 <= int(match.group(1)) <= 25]
        return max(days, default=0)

    @property
    def _has_prerequisites_violation(self):
        session_token = self.storage_service.get(SESSION_TOKEN_KEY)
        year = self.storage_service.get(YEAR_KEY)
        has_session_token_not_set = session_token is None
        has_year_not_set = year is None
        return has_session_token_not_set or has_year_not_set


def _file_snapshot(paths):
    snapshot = []
    for path in paths:
        try:
            stat = path.stat()
            snapshot.append((stat.st_mtime_ns, stat.st_size, stat.st_ino))
        except FileNotFoundError:
            snapshot.append(None)
    return tuple(snapshot)


async def _wait_for_change(paths, snapshot):
    while _file_snapshot(paths) == snapshot:
        await asyncio.sleep(0.25)


async def _confirm_or_change(message, paths, snapshot):
    prompt = asyncio.create_task(PromptService.confirm_async(message))
    changed = asyncio.create_task(_wait_for_change(paths, snapshot))
    try:
        done, _ = await asyncio.wait((prompt, changed), return_when=asyncio.FIRST_COMPLETED)
        if changed in done:
            return None
        return prompt.result()
    finally:
        for task in (prompt, changed):
            if not task.done():
                task.cancel()
        await asyncio.gather(prompt, changed, return_exceptions=True)


async def _run_or_change(run, paths, snapshot):
    solution = asyncio.create_task(run)
    changed = asyncio.create_task(_wait_for_change(paths, snapshot))
    try:
        done, _ = await asyncio.wait((solution, changed), return_when=asyncio.FIRST_COMPLETED)
        if changed in done or _file_snapshot(paths) != snapshot:
            return True, None
        return False, solution.result()
    finally:
        for task in (solution, changed):
            if not task.done():
                task.cancel()
        await asyncio.gather(solution, changed, return_exceptions=True)
