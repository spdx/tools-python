# SPDX-FileCopyrightText: 2022 spdx contributors
#
# SPDX-License-Identifier: Apache-2.0
import time
from unittest import TestCase

import pytest

from spdx_tools.spdx.model import ActorType
from spdx_tools.spdx.parser.actor_parser import ActorParser
from spdx_tools.spdx.parser.error import SPDXParsingError


@pytest.mark.parametrize(
    "actor_string,expected_type,expected_name,expected_mail",
    [
        ("Person: Jane Doe (jane.doe@example.com)", ActorType.PERSON, "Jane Doe", "jane.doe@example.com"),
        (
            "Organization: Example organization (organization@example.com)",
            ActorType.ORGANIZATION,
            "Example organization",
            "organization@example.com",
        ),
        ("Organization: Example organization ( )", ActorType.ORGANIZATION, "Example organization", None),
        ("Person: Example person ()", ActorType.PERSON, "Example person", None),
        ("Person: Example person ", ActorType.PERSON, "Example person", None),
        ("Tool: Example tool ", ActorType.TOOL, "Example tool", None),
        ("Tool: Example tool (email@mail.com)", ActorType.TOOL, "Example tool (email@mail.com)", None),
        (
            "Organization: (c) Chris Sainty (chris@sainty.com)",
            ActorType.ORGANIZATION,
            "(c) Chris Sainty",
            "chris@sainty.com",
        ),
        ("Person: Jane (Doe) (jane@example.com)", ActorType.PERSON, "Jane (Doe)", "jane@example.com"),
        ("Organization: ACME ((x))", ActorType.ORGANIZATION, "ACME (", "x)"),
        ("Person: Jane (unclosed", ActorType.PERSON, "Jane (unclosed", None),
        ("Person: ((((", ActorType.PERSON, "((((", None),
        ("Person: Jane Doe\n", ActorType.PERSON, "Jane Doe", None),
        ("Person: Jane Doe (jane@example.com)\n", ActorType.PERSON, "Jane Doe", "jane@example.com"),
    ],
)
def test_parse_actor(actor_string, expected_type, expected_name, expected_mail):
    actor_parser = ActorParser()

    actor = actor_parser.parse_actor(actor_string)

    assert actor.actor_type == expected_type
    assert actor.name == expected_name
    assert actor.email == expected_mail


@pytest.mark.parametrize(
    "actor_string,expected_message",
    [
        (
            "Perso: Jane Doe (jane.doe@example.com)",
            ["Actor Perso: Jane Doe (jane.doe@example.com) doesn't match any of person, organization or tool."],
        ),
        ("Toole Example Tool ()", ["Actor Toole Example Tool () doesn't match any of person, organization or tool."]),
        ("Organization:", ["No name for Actor provided: Organization:."]),
        ("Person: ( )", ["No name for Actor provided: Person: ( )."]),
        (
            "Person: Jane\nDoe",
            ["Actor Person: Jane\nDoe doesn't match any of person, organization or tool."],
        ),
    ],
)
def test_parse_invalid_actor(actor_string, expected_message):
    actor_parser = ActorParser()
    actor_string = actor_string

    with pytest.raises(SPDXParsingError) as err:
        actor_parser.parse_actor(actor_string)

    TestCase().assertCountEqual(err.value.get_messages(), expected_message)


@pytest.mark.parametrize("prefix", ["Person: ", "Organization: "])
def test_parse_actor_with_many_unclosed_parentheses_is_fast(prefix):
    # A long run of "(" without a closing ")" used to make the actor regexes backtrack quadratically
    # (about a minute for 160 kB), so a crafted Creator line could stall the parser.
    actor_string = prefix + "(" * 100_000

    start = time.perf_counter()
    actor = ActorParser().parse_actor(actor_string)
    elapsed = time.perf_counter() - start

    assert actor.name == "(" * 100_000
    assert actor.email is None
    assert elapsed < 5
