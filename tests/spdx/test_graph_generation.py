# SPDX-FileCopyrightText: 2023 spdx contributors
#
# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
from typing import List
from unittest import TestCase

import pytest

from spdx_tools.spdx.graph_generation import export_graph_from_document, generate_relationship_graph_from_spdx
from spdx_tools.spdx.model import Document, Relationship, RelationshipType, SpdxNoAssertion
from spdx_tools.spdx.parser.parse_anything import parse_file
from tests.spdx.fixtures import document_fixture, file_fixture, package_fixture

try:
    import networkx as nx
except ImportError:
    pytest.skip("Skip this module as the tests need optional dependencies to run.", allow_module_level=True)


@pytest.mark.parametrize(
    "file_name, nodes_count, edges_count, relationship_node_keys",
    [
        (
            "SPDXJSONExample-v2.3.spdx.json",
            22,
            22,
            ["SPDXRef-Package_DYNAMIC_LINK", "SPDXRef-JenaLib_CONTAINS"],
        ),
        (
            "SPDXJSONExample-v2.2.spdx.json",
            20,
            19,
            ["SPDXRef-Package_DYNAMIC_LINK", "SPDXRef-JenaLib_CONTAINS"],
        ),
        (
            "SPDXRdfExample-v2.3.spdx.rdf.xml",
            22,
            22,
            ["SPDXRef-Package_DYNAMIC_LINK", "SPDXRef-JenaLib_CONTAINS"],
        ),
        (
            "SPDXRdfExample-v2.2.spdx.rdf.xml",
            20,
            19,
            ["SPDXRef-Package_DYNAMIC_LINK", "SPDXRef-JenaLib_CONTAINS"],
        ),
        (
            "SPDXTagExample-v2.3.spdx",
            22,
            22,
            ["SPDXRef-Package_DYNAMIC_LINK", "SPDXRef-JenaLib_CONTAINS"],
        ),
    ],
)
def test_generate_graph_from_spdx(
    file_name: str,
    nodes_count: int,
    edges_count: int,
    relationship_node_keys: List[str],
) -> None:
    document = parse_file(str(Path(__file__).resolve().parent.parent / "spdx" / "data" / file_name))
    graph = generate_relationship_graph_from_spdx(document)

    assert document.creation_info.spdx_id in graph.nodes()
    assert graph.number_of_nodes() == nodes_count
    assert graph.number_of_edges() == edges_count
    assert "SPDXRef-DOCUMENT_DESCRIBES" in graph.nodes()
    for relationship_node_key in relationship_node_keys:
        assert relationship_node_key in graph.nodes()


def test_complete_connected_graph() -> None:
    document = _create_minimal_document()

    graph = generate_relationship_graph_from_spdx(document)

    TestCase().assertCountEqual(
        graph.nodes(),
        [
            "SPDXRef-DOCUMENT",
            "SPDXRef-Package-A",
            "SPDXRef-Package-B",
            "SPDXRef-File",
            "SPDXRef-DOCUMENT_DESCRIBES",
            "SPDXRef-Package-A_CONTAINS",
            "SPDXRef-Package-B_CONTAINS",
        ],
    )
    TestCase().assertCountEqual(
        graph.edges(),
        [
            ("SPDXRef-DOCUMENT", "SPDXRef-DOCUMENT_DESCRIBES"),
            ("SPDXRef-DOCUMENT_DESCRIBES", "SPDXRef-Package-A"),
            ("SPDXRef-DOCUMENT_DESCRIBES", "SPDXRef-Package-B"),
            ("SPDXRef-Package-A", "SPDXRef-Package-A_CONTAINS"),
            ("SPDXRef-Package-A_CONTAINS", "SPDXRef-File"),
            ("SPDXRef-Package-B", "SPDXRef-Package-B_CONTAINS"),
            ("SPDXRef-Package-B_CONTAINS", "SPDXRef-File"),
        ],
    )


def test_complete_unconnected_graph() -> None:
    document = _create_minimal_document()
    document.packages += [package_fixture(spdx_id="SPDXRef-Package-C", name="Package without connection to document")]

    graph = generate_relationship_graph_from_spdx(document)

    TestCase().assertCountEqual(
        graph.nodes(),
        [
            "SPDXRef-DOCUMENT",
            "SPDXRef-Package-A",
            "SPDXRef-Package-B",
            "SPDXRef-File",
            "SPDXRef-DOCUMENT_DESCRIBES",
            "SPDXRef-Package-A_CONTAINS",
            "SPDXRef-Package-B_CONTAINS",
            "SPDXRef-Package-C",
        ],
    )
    TestCase().assertCountEqual(
        graph.edges(),
        [
            ("SPDXRef-DOCUMENT", "SPDXRef-DOCUMENT_DESCRIBES"),
            ("SPDXRef-DOCUMENT_DESCRIBES", "SPDXRef-Package-A"),
            ("SPDXRef-DOCUMENT_DESCRIBES", "SPDXRef-Package-B"),
            ("SPDXRef-Package-A", "SPDXRef-Package-A_CONTAINS"),
            ("SPDXRef-Package-A_CONTAINS", "SPDXRef-File"),
            ("SPDXRef-Package-B", "SPDXRef-Package-B_CONTAINS"),
            ("SPDXRef-Package-B_CONTAINS", "SPDXRef-File"),
        ],
    )


def test_generate_graph_excluding_files_minimal() -> None:
    document = _create_minimal_document()

    graph = generate_relationship_graph_from_spdx(document, exclude_files=True)

    TestCase().assertCountEqual(
        graph.nodes(),
        [
            "SPDXRef-DOCUMENT",
            "SPDXRef-Package-A",
            "SPDXRef-Package-B",
            "SPDXRef-DOCUMENT_DESCRIBES",
        ],
    )
    TestCase().assertCountEqual(
        graph.edges(),
        [
            ("SPDXRef-DOCUMENT", "SPDXRef-DOCUMENT_DESCRIBES"),
            ("SPDXRef-DOCUMENT_DESCRIBES", "SPDXRef-Package-A"),
            ("SPDXRef-DOCUMENT_DESCRIBES", "SPDXRef-Package-B"),
        ],
    )


def test_generate_graph_excluding_files_keeps_package_relationships() -> None:
    document = _create_minimal_document()
    document.relationships += [
        Relationship("SPDXRef-Package-A", RelationshipType.CONTAINS, "SPDXRef-Package-B"),
        Relationship("SPDXRef-File", RelationshipType.GENERATED_FROM, SpdxNoAssertion()),
        Relationship("SPDXRef-File", RelationshipType.CONTAINED_BY, "SPDXRef-Package-A"),
    ]

    graph = generate_relationship_graph_from_spdx(document, exclude_files=True)

    TestCase().assertCountEqual(
        graph.nodes(),
        [
            "SPDXRef-DOCUMENT",
            "SPDXRef-Package-A",
            "SPDXRef-Package-B",
            "SPDXRef-DOCUMENT_DESCRIBES",
            "SPDXRef-Package-A_CONTAINS",
        ],
    )
    TestCase().assertCountEqual(
        graph.edges(),
        [
            ("SPDXRef-DOCUMENT", "SPDXRef-DOCUMENT_DESCRIBES"),
            ("SPDXRef-DOCUMENT_DESCRIBES", "SPDXRef-Package-A"),
            ("SPDXRef-DOCUMENT_DESCRIBES", "SPDXRef-Package-B"),
            ("SPDXRef-Package-A", "SPDXRef-Package-A_CONTAINS"),
            ("SPDXRef-Package-A_CONTAINS", "SPDXRef-Package-B"),
        ],
    )


def test_generate_graph_excluding_files_from_spdx_example() -> None:
    document = parse_file(
        str(Path(__file__).resolve().parent.parent / "spdx" / "data" / "SPDXJSONExample-v2.3.spdx.json")
    )

    graph = generate_relationship_graph_from_spdx(document, exclude_files=True)

    for file in document.files:
        assert file.spdx_id not in graph.nodes()
    for package in document.packages:
        assert package.spdx_id in graph.nodes()
    assert document.creation_info.spdx_id in graph.nodes()
    assert "SPDXRef-DOCUMENT_DESCRIBES" in graph.nodes()
    assert "SPDXRef-Package_DYNAMIC_LINK" in graph.nodes()
    assert "SPDXRef-Package_CONTAINS" not in graph.nodes()
    assert "SPDXRef-JenaLib_CONTAINS" not in graph.nodes()
    assert "NOASSERTION" not in graph.nodes()


@pytest.mark.parametrize("exclude_files", [False, True])
def test_export_graph_from_document_exclude_files(monkeypatch, exclude_files: bool) -> None:
    document = _create_minimal_document()
    recorded = {}

    class FakeAGraph:
        def draw(self, path, prog=None):
            recorded["path"] = path
            recorded["prog"] = prog

    def fake_to_agraph(graph):
        recorded["graph"] = graph
        return FakeAGraph()

    monkeypatch.setattr(nx.drawing.nx_agraph, "to_agraph", fake_to_agraph)

    export_graph_from_document(document, "graph.png", exclude_files=exclude_files)

    assert recorded["path"] == "graph.png"
    assert recorded["prog"] == "dot"
    if exclude_files:
        assert "SPDXRef-File" not in recorded["graph"].nodes()
    else:
        assert "SPDXRef-File" in recorded["graph"].nodes()


def _create_minimal_document() -> Document:
    packages = [
        package_fixture(spdx_id="SPDXRef-Package-A", name="Package-A"),
        package_fixture(spdx_id="SPDXRef-Package-B", name="Package-B"),
    ]
    files = [
        file_fixture(spdx_id="SPDXRef-File", name="File"),
    ]
    relationships = [
        Relationship("SPDXRef-DOCUMENT", RelationshipType.DESCRIBES, "SPDXRef-Package-A"),
        Relationship("SPDXRef-DOCUMENT", RelationshipType.DESCRIBES, "SPDXRef-Package-B"),
        Relationship("SPDXRef-Package-A", RelationshipType.CONTAINS, "SPDXRef-File"),
        Relationship("SPDXRef-Package-B", RelationshipType.CONTAINS, "SPDXRef-File"),
    ]
    document = document_fixture(packages=packages, files=files, relationships=relationships, snippets=[])

    return document
