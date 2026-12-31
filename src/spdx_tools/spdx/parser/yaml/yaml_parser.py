# SPDX-FileCopyrightText: 2023 spdx contributors
#
# SPDX-License-Identifier: Apache-2.0
import yaml
from beartype.typing import Dict

from spdx_tools.spdx.model import Document
from spdx_tools.spdx.parser.jsonlikedict.json_like_dict_parser import JsonLikeDictParser


class _SafeLoaderWithoutTimestamps(yaml.SafeLoader):
    """SafeLoader that keeps unquoted timestamps as strings.

    PyYAML follows YAML 1.1 and turns an unquoted value such as 2025-01-15T12:00:00Z
    into a datetime, but the SPDX parser expects the same string it gets from JSON.
    """


_SafeLoaderWithoutTimestamps.yaml_implicit_resolvers = {
    first_char: [(tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:timestamp"]
    for first_char, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def parse_from_file(file_name: str, encoding: str = "utf-8") -> Document:
    with open(file_name, encoding=encoding) as file:
        input_doc_as_dict: Dict = yaml.load(file, Loader=_SafeLoaderWithoutTimestamps)

    return JsonLikeDictParser().parse(input_doc_as_dict)
