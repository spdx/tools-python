# SPDX-FileCopyrightText: 2026 spdx contributors
#
# SPDX-License-Identifier: Apache-2.0
import json
import os

import pytest

from spdx_tools.spdx.parser.error import SPDXParsingError
from spdx_tools.spdx.parser.parse_anything import parse_file

EXAMPLE_JSON_PATH = os.path.join(os.path.dirname(__file__), "../../data/SPDXJSONExample-v2.3.spdx.json")


@pytest.mark.parametrize(
    "field",
    [
        "packages",
        "files",
        "snippets",
        "annotations",
        "relationships",
        "hasExtractedLicensingInfos",
    ],
)
def test_malformed_string_element_raises_spdx_parsing_error(tmp_path, field):
    with open(EXAMPLE_JSON_PATH, encoding="utf-8") as infile:
        data = json.load(infile)

    data[field][0] = "bad value"
    malformed_file = tmp_path / f"malformed_{field}.spdx.json"
    malformed_file.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(SPDXParsingError) as err:
        parse_file(str(malformed_file))

    messages = err.value.get_messages()
    assert len(messages) >= 1
    assert any("dict" in msg and "str" in msg for msg in messages)


def test_multiple_malformed_elements_in_list_all_reported(tmp_path):
    with open(EXAMPLE_JSON_PATH, encoding="utf-8") as infile:
        data = json.load(infile)

    data["packages"][0] = "bad value"
    data["packages"].append(123)
    malformed_file = tmp_path / "malformed_multiple_packages.spdx.json"
    malformed_file.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(SPDXParsingError) as err:
        parse_file(str(malformed_file))

    messages = err.value.get_messages()
    assert any("dict" in msg and "str" in msg for msg in messages)
    assert any("dict" in msg and "int" in msg for msg in messages)
