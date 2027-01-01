# SPDX-FileCopyrightText: 2023 spdx contributors
#
# SPDX-License-Identifier: Apache-2.0
from importlib import resources

import pytest
from click.testing import CliRunner

from spdx_tools.spdx.clitools import pyspdxtools
from spdx_tools.spdx.clitools.pyspdxtools import main


@pytest.mark.parametrize(
    "options",
    [
        ("--infile", str(resources.files("tests.spdx.data").joinpath("SPDXJSONExample-v2.3.spdx.json"))),
        ("-i", str(resources.files("tests.spdx.data").joinpath("SPDXJSONExample-v2.3.spdx.json")), "--novalidation"),
        (
            "-i",
            str(resources.files("tests.spdx.data").joinpath("SPDXJSONExample-v2.3.spdx.json")),
            "--novalidation",
            "--version",
            "SPDX-2.3",
        ),
        ("-i", str(resources.files("tests.spdx.data").joinpath("SPDXJSONExample-v2.3.spdx.json")), "-o", "-"),
    ],
)
def test_cli_with_system_exit_code_0(options):
    runner = CliRunner()

    result = runner.invoke(main, options)

    assert result.exit_code == 0


@pytest.mark.parametrize(
    "options",
    [
        (
            "-i",
            str(
                resources.files("tests.spdx.data.invalid").joinpath(
                    "spdx-trivy-vmware_log-intelligence-fluentd-"
                    "sha256_086af034f561f343f633be9d9f9e95f65ae6c61b8ddb2c6755ef5bb25b40f53a.json"
                )
            ),
        ),
        ("-i", "non_existent_file.spdx"),
    ],
)
def test_cli_with_system_exit_code_1(options):
    runner = CliRunner()

    result = runner.invoke(main, options)

    assert result.exit_code == 1


@pytest.mark.parametrize(
    "options",
    [
        (),
        ("-i", str(resources.files("tests.spdx.data").joinpath("SPDXJSONExample-v2.3.spdx.json")), "--version"),
        ("-i", str(resources.files("tests.spdx.data").joinpath("SPDXJSONExample-v2.3.spdx.json")), "-o"),
    ],
)
def test_cli_with_system_exit_code_2(options):
    runner = CliRunner()

    result = runner.invoke(main, options)

    assert result.exit_code == 2


@pytest.mark.parametrize(
    "extra_options, expected_exclude_files",
    [
        ((), False),
        (("--exclude-files",), True),
    ],
)
def test_cli_graph_exclude_files(monkeypatch, extra_options, expected_exclude_files):
    recorded = {}

    def fake_export(document, outfile, exclude_files=False):
        recorded["document"] = document
        recorded["outfile"] = outfile
        recorded["exclude_files"] = exclude_files

    monkeypatch.setattr(pyspdxtools, "export_graph_from_document", fake_export)

    runner = CliRunner()
    input_file = str(resources.files("tests.spdx.data").joinpath("SPDXJSONExample-v2.3.spdx.json"))
    result = runner.invoke(main, ["-i", input_file, "-o", "graph.png", "--graph", *extra_options])

    assert result.exit_code == 0
    assert recorded["document"].creation_info.spdx_id == "SPDXRef-DOCUMENT"
    assert recorded["outfile"] == "graph.png"
    assert recorded["exclude_files"] is expected_exclude_files
