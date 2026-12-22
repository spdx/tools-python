# SPDX-FileCopyrightText: 2023 spdx contributors
#
# SPDX-License-Identifier: Apache-2.0
from typing import Optional

from license_expression import Licensing, get_spdx_licensing

# this getter takes quite long so we only call it once in this singleton module
spdx_licensing = get_spdx_licensing()


def get_licensing(license_index_location: Optional[str] = None) -> Licensing:
    """Return a Licensing instance for the given license database index location.

    If no location is given, the shared default licensing instance is returned.
    """
    if license_index_location is None:
        return spdx_licensing
    return get_spdx_licensing(license_index_location)
