import asyncio
from contextlib import redirect_stderr, redirect_stdout
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from aoco.services.storage import StorageService
from aoco.command_manager import _confirm_or_change, _file_snapshot, _run_or_change
from aoco.services.runner import RunnerService
from aoco.services.network import NetworkService
from aoco.services.advent_of_code import AdventOfCodeService
import requests


class WorkflowsTest(unittest.TestCase):
    def test_storage_reads_final_line_and_equals_in_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / '.storage'
            path.write_text('session_token=a=b\nyear=2024')
            storage = StorageService(str(path))
            self.assertEqual(storage.get('session_token'), 'a=b')
            self.assertEqual(storage.get('year'), '2024')
            storage.set('answer', '42')
            self.assertEqual(StorageService(str(path)).get('answer'), '42')

    def test_solution_paths_with_spaces_and_failure(self):
        with tempfile.TemporaryDirectory(prefix='aoco space ') as directory:
            script = Path(directory) / 'solution.py'
            script.write_text('import sys\nprint(sys.argv[1])\n')
            self.assertEqual(asyncio.run(RunnerService.run_python_script(script, 'input test.txt')).answer, 'input test.txt')
            script.write_text('raise ValueError("broken")\n')
            stderr = io.StringIO()
            with redirect_stderr(stderr), self.assertRaisesRegex(RuntimeError, 'exited with code'):
                asyncio.run(RunnerService.run_python_script(script))
            self.assertIn('broken', stderr.getvalue())

    def test_only_final_stdout_line_is_answer_and_colors_are_preserved_for_display(self):
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / 'solution.py'
            script.write_text('import sys\nprint("\\x1b[32mdebug\\x1b[0m")\nprint("\\x1b[33m42\\x1b[0m")\nprint("warning", file=sys.stderr)\n')
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                output = asyncio.run(RunnerService.run_python_script(script))
            self.assertEqual(output.answer, '42')
            self.assertIn('\x1b[33m42\x1b[0m', output.display_answer)
            self.assertIn('\x1b[32mdebug\x1b[0m', stdout.getvalue())
            self.assertIn('warning', stderr.getvalue())

    def test_output_streams_and_change_stops_running_solution(self):
        async def scenario(path):
            snapshot = _file_snapshot((path,))
            output = io.StringIO()
            with redirect_stdout(output):
                task = asyncio.create_task(_run_or_change(
                    RunnerService.run_python_script(path), (path,), snapshot
                ))
                async def wait_for_output():
                    while 'working' not in output.getvalue():
                        await asyncio.sleep(0.01)
                await asyncio.wait_for(wait_for_output(), 3)
                self.assertFalse(task.done())
                path.write_text('print(42)\n')
                changed, result = await asyncio.wait_for(task, 3)
                self.assertTrue(changed)
                self.assertIsNone(result)
                restarted = await RunnerService.run_python_script(path)
            self.assertEqual(restarted.answer, '42')
            self.assertNotIn('stale answer', output.getvalue())

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'solution.py'
            path.write_text('import time\nprint("working")\ntime.sleep(20)\nprint("stale answer")\n')
            asyncio.run(scenario(path))

    def test_file_change_interrupts_confirmation(self):
        async def scenario(path):
            snapshot = _file_snapshot((path,))
            async def never_answer(message):
                await asyncio.Event().wait()
            with patch('aoco.command_manager.PromptService.confirm_async', never_answer):
                task = asyncio.create_task(_confirm_or_change('Continue?', (path,), snapshot))
                await asyncio.sleep(0)
                path.write_text('edited')
                self.assertIsNone(await asyncio.wait_for(task, timeout=2))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'solution.py'
            path.write_text('initial')
            asyncio.run(scenario(path))

    def test_failed_download_does_not_create_day_and_existing_files_survive(self):
        with tempfile.TemporaryDirectory() as directory:
            old = os.getcwd()
            os.chdir(directory)
            try:
                Path('template.py').write_text('template')
                storage = StorageService('.storage')
                service = AdventOfCodeService(storage)
                with patch.object(NetworkService, 'get', side_effect=RuntimeError('offline')):
                    with self.assertRaisesRegex(RuntimeError, 'offline'):
                        service.set_input_as_file('1')
                self.assertFalse(Path('days/day1').exists())
                with patch.object(NetworkService, 'get', return_value='puzzle'):
                    service.set_input_as_file('1')
                Path('days/day1/input.test.txt').write_text('example')
                Path('days/day1/solution.py').write_text('solution')
                with patch.object(NetworkService, 'get', side_effect=AssertionError('unexpected download')):
                    service.set_input_as_file('1')
                self.assertEqual(Path('days/day1/input.test.txt').read_text(), 'example')
                self.assertEqual(Path('days/day1/solution.py').read_text(), 'solution')
            finally:
                os.chdir(old)

    def test_http_error_is_not_returned_as_input(self):
        response = requests.Response()
        response.status_code = 400
        response.url = 'https://adventofcode.com/2024/day/1/input'
        with patch('aoco.services.network.requests.get', return_value=response):
            with self.assertRaises(RuntimeError):
                NetworkService.get(response.url, as_json=False)

    def test_help_does_not_create_storage(self):
        with tempfile.TemporaryDirectory() as directory:
            env = os.environ.copy()
            env['PYTHONPATH'] = os.pathsep.join([str(Path(__file__).resolve().parents[1]), env.get('PYTHONPATH', '')])
            result = subprocess.run([sys.executable, '-m', 'aoco', '--help'], cwd=directory,
                                    env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('--day', result.stdout)
            self.assertFalse(Path(directory, '.storage').exists())


if __name__ == '__main__':
    unittest.main()
