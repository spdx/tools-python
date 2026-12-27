# SPDX-FileCopyrightText: 2022 spdx contributors
#
# SPDX-License-Identifier: Apache-2.0
import re

from beartype.typing import Match, Optional, Pattern, Tuple

from spdx_tools.spdx.model import Actor, ActorType
from spdx_tools.spdx.parser.error import SPDXParsingError
from spdx_tools.spdx.parser.parsing_functions import construct_or_raise_parsing_error


class ActorParser:
    @staticmethod
    def _split_name_and_email(actor: str, prefix: str) -> Optional[Tuple[str, Optional[str]]]:
        """Split "<prefix> name (email)" into name and email without regex backtracking.

        Returns None if the actor does not start with the prefix or spans several lines. The email is None if there
        is no trailing "(...)" group. The scan runs from the right and is linear, whereas a regex with two ".*"
        groups around the parentheses retries every "(" as the split point and is quadratic on a long run of "(".
        """
        if not actor.startswith(prefix):
            return None
        rest = actor[len(prefix) :].lstrip()
        if rest.endswith("\n"):
            rest = rest[:-1]
        if "\n" in rest:
            return None
        if rest.endswith(")"):
            start = rest.rfind("(", 0, len(rest) - 1)
            if start != -1:
                return rest[:start], rest[start + 1 : -1]
        return rest, None

    @staticmethod
    def parse_actor(actor: str) -> Actor:
        tool_re: Pattern = re.compile(r"^Tool:\s*(.+)", re.UNICODE)
        tool_match: Match = tool_re.match(actor)

        if tool_match:
            name: str = tool_match.group(1).strip()
            if not name:
                raise SPDXParsingError([f"No name for Tool provided: {actor}."])
            return construct_or_raise_parsing_error(Actor, dict(actor_type=ActorType.TOOL, name=name))

        person = ActorParser._split_name_and_email(actor, "Person:")
        organization = ActorParser._split_name_and_email(actor, "Organization:")
        if person is not None:
            actor_type = ActorType.PERSON
            name, email = person
        elif organization is not None:
            actor_type = ActorType.ORGANIZATION
            name, email = organization
        else:
            raise SPDXParsingError([f"Actor {actor} doesn't match any of person, organization or tool."])

        if not name:
            raise SPDXParsingError([f"No name for Actor provided: {actor}."])

        email = email.strip() if email is not None else None
        return construct_or_raise_parsing_error(
            Actor, dict(actor_type=actor_type, name=name.strip(), email=email if email else None)
        )
