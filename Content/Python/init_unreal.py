"""Runs at editor startup: registers the Allies project toolsets (MCP) and their tests."""

import unreal

from allies_toolset import toolsets
from allies_toolset import tests

toolsets.registration.register()

tests._test_runner = unreal.PythonTestRunner.create(
    'AI.Toolsets.Allies',
    unreal.PythonTestRunnerSearchOptions(root_module=tests.__name__))
