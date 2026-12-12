"""The deterministic verifier: every check recounts the stream from its seed, with no model."""

from contract import Task, Tool

from . import tools

# task -> its output's check, verify_task(arguments, output, reference, workspace)
TASKS = {Task.FIND_HEAVY_HITTERS: tools.verify_task}


def verify_input(tool, value):
    return tools.verify_input(Tool(tool).value, value)


def verify_output(tool, input_value, output_value, workspace):
    return tools.verify_output(Tool(tool).value, input_value, output_value, workspace)


def verify_task(task, arguments, output, reference, workspace):
    return TASKS[Task(task)](arguments, output, reference, workspace)
