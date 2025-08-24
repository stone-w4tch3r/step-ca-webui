import os
import shlex
import subprocess
from typing import Tuple


class CLIWrapper:
    @staticmethod
    def sanitize_input(input_str: str) -> str:
        return shlex.quote(input_str)

    @staticmethod
    def execute_command(command: str) -> Tuple[str, int]:
        try:
            # Set environment variables to prevent terminal allocation issues
            env = os.environ.copy()
            env.update({
                "TERM": "dumb",
                "DEBIAN_FRONTEND": "noninteractive",
                "STEP_DEBUG": "0"
            })
            
            result = subprocess.run(
                command, shell=True, check=True, text=True, capture_output=True,
                env=env
            )
            return result.stdout, result.returncode
        except subprocess.CalledProcessError as e:
            # Return stderr for error cases, not stdout
            error_output = e.stderr if e.stderr else e.stdout
            return error_output, e.returncode
