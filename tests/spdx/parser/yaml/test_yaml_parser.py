# SPDX-FileCopyrightText: 2026 spdx contributors
#
# SPDX-License-Identifier: Apache-2.0
from datetime import datetime

from spdx_tools.spdx.parser.yaml import yaml_parser

DOCUMENT_WITH_UNQUOTED_TIMESTAMPS = """\
SPDXID: SPDXRef-DOCUMENT
spdxVersion: SPDX-2.3
dataLicense: CC0-1.0
name: requests-2.32.3
documentNamespace: https://example.com/spdxdocs/requests-2.32.3
creationInfo:
  created: 2025-01-15T12:00:00Z
  creators:
    - "Tool: sbom-export-1.0"
packages:
  - SPDXID: SPDXRef-Package-requests
    name: requests
    versionInfo: "2.32.3"
    downloadLocation: NOASSERTION
    filesAnalyzed: false
    releaseDate: 2024-05-29T00:00:00Z
annotations:
  - annotationDate: 2025-01-16T08:30:00Z
    annotationType: REVIEW
    annotator: "Person: Jane Doe"
    comment: Looks fine
"""


def test_parse_unquoted_timestamps(tmp_path):
    file_name = tmp_path / "sbom.spdx.yml"
    file_name.write_text(DOCUMENT_WITH_UNQUOTED_TIMESTAMPS, encoding="utf-8")

    document = yaml_parser.parse_from_file(str(file_name))

    assert document.creation_info.created == datetime(2025, 1, 15, 12, 0, 0)
    assert document.packages[0].release_date == datetime(2024, 5, 29, 0, 0, 0)
    assert document.annotations[0].annotation_date == datetime(2025, 1, 16, 8, 30, 0)
