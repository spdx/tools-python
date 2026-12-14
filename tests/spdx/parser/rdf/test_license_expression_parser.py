# SPDX-FileCopyrightText: 2023 spdx contributors
#
# SPDX-License-Identifier: Apache-2.0
import os
from unittest import TestCase

import pytest
from rdflib import RDF, BNode, Graph, URIRef

from spdx_tools.common.spdx_licensing import spdx_licensing
from spdx_tools.spdx.parser.rdf import rdf_parser
from spdx_tools.spdx.parser.rdf.license_expression_parser import parse_license_expression
from spdx_tools.spdx.rdfschema.namespace import SPDX_NAMESPACE
from spdx_tools.spdx.writer.rdf.license_expression_writer import add_license_expression_to_graph


def test_license_expression_parser():
    graph = Graph().parse(os.path.join(os.path.dirname(__file__), "data/file_to_test_rdf_parser.rdf.xml"))
    package_node = graph.value(predicate=RDF.type, object=SPDX_NAMESPACE.Package)
    license_expression_node = graph.value(subject=package_node, predicate=SPDX_NAMESPACE.licenseConcluded)

    license_expression = parse_license_expression(license_expression_node, graph, "https://some.namespace#")

    assert license_expression == spdx_licensing.parse("GPL-2.0 AND MIT")


def test_license_expression_parser_with_coupled_licenses():
    doc = rdf_parser.parse_from_file(
        os.path.join(os.path.dirname(__file__), "../../data/SPDXRdfExample-v2.3.spdx.rdf.xml")
    )

    packages_by_spdx_id = {package.spdx_id: package for package in doc.packages}
    files_by_spdx_id = {file.spdx_id: file for file in doc.files}

    assert packages_by_spdx_id["SPDXRef-Package"].license_declared == spdx_licensing.parse(
        "LGPL-2.0-only AND LicenseRef-3"
    )
    assert packages_by_spdx_id["SPDXRef-Package"].license_concluded == spdx_licensing.parse(
        "LGPL-2.0-only OR LicenseRef-3"
    )
    TestCase().assertCountEqual(
        packages_by_spdx_id["SPDXRef-Package"].license_info_from_files,
        [
            spdx_licensing.parse("GPL-2.0"),
            spdx_licensing.parse("LicenseRef-1"),
            spdx_licensing.parse("LicenseRef-2"),
        ],
    )

    assert files_by_spdx_id["SPDXRef-JenaLib"].license_concluded == spdx_licensing.parse("LicenseRef-1")


def _license_set_node(graph: Graph, set_type: URIRef, *members: URIRef) -> BNode:
    node = BNode()
    graph.add((node, RDF.type, set_type))
    for member in members:
        graph.add((node, SPDX_NAMESPACE.member, member))
    return node


def test_license_expression_parser_conjunctive_set_with_nested_disjunctive_set():
    # (MIT OR Apache-2.0) AND BSD-3-Clause
    graph = Graph()
    disjunctive_set = _license_set_node(
        graph,
        SPDX_NAMESPACE.DisjunctiveLicenseSet,
        URIRef("http://spdx.org/licenses/MIT"),
        URIRef("http://spdx.org/licenses/Apache-2.0"),
    )
    conjunctive_set = _license_set_node(
        graph,
        SPDX_NAMESPACE.ConjunctiveLicenseSet,
        disjunctive_set,
        URIRef("http://spdx.org/licenses/BSD-3-Clause"),
    )

    license_expression = parse_license_expression(conjunctive_set, graph, "https://some.namespace#")

    assert license_expression == spdx_licensing.parse("(MIT OR Apache-2.0) AND BSD-3-Clause")
    assert license_expression != spdx_licensing.parse("MIT OR (Apache-2.0 AND BSD-3-Clause)")


def test_license_expression_parser_disjunctive_set_with_nested_conjunctive_set():
    # (MIT AND Apache-2.0) OR BSD-3-Clause
    graph = Graph()
    conjunctive_set = _license_set_node(
        graph,
        SPDX_NAMESPACE.ConjunctiveLicenseSet,
        URIRef("http://spdx.org/licenses/MIT"),
        URIRef("http://spdx.org/licenses/Apache-2.0"),
    )
    disjunctive_set = _license_set_node(
        graph,
        SPDX_NAMESPACE.DisjunctiveLicenseSet,
        conjunctive_set,
        URIRef("http://spdx.org/licenses/BSD-3-Clause"),
    )

    license_expression = parse_license_expression(disjunctive_set, graph, "https://some.namespace#")

    assert license_expression == spdx_licensing.parse("(MIT AND Apache-2.0) OR BSD-3-Clause")
    assert license_expression != spdx_licensing.parse("MIT AND (Apache-2.0 OR BSD-3-Clause)")


@pytest.mark.parametrize(
    "set_type", [SPDX_NAMESPACE.ConjunctiveLicenseSet, SPDX_NAMESPACE.DisjunctiveLicenseSet], ids=["AND", "OR"]
)
def test_license_expression_parser_set_with_single_member(set_type):
    graph = Graph()
    license_set = _license_set_node(graph, set_type, URIRef("http://spdx.org/licenses/MIT"))

    license_expression = parse_license_expression(license_set, graph, "https://some.namespace#")

    assert license_expression == spdx_licensing.parse("MIT")


@pytest.mark.parametrize(
    "set_type", [SPDX_NAMESPACE.ConjunctiveLicenseSet, SPDX_NAMESPACE.DisjunctiveLicenseSet], ids=["AND", "OR"]
)
def test_license_expression_parser_set_without_members(set_type):
    graph = Graph()
    license_set = _license_set_node(graph, set_type)

    assert parse_license_expression(license_set, graph, "https://some.namespace#") is None


def test_license_expression_parser_nested_set_with_single_member():
    # (MIT OR MIT) AND Apache-2.0, where the inner set only has one member
    graph = Graph()
    inner_set = _license_set_node(graph, SPDX_NAMESPACE.DisjunctiveLicenseSet, URIRef("http://spdx.org/licenses/MIT"))
    outer_set = _license_set_node(
        graph, SPDX_NAMESPACE.ConjunctiveLicenseSet, inner_set, URIRef("http://spdx.org/licenses/Apache-2.0")
    )

    license_expression = parse_license_expression(outer_set, graph, "https://some.namespace#")

    assert license_expression == spdx_licensing.parse("MIT AND Apache-2.0")


@pytest.mark.parametrize(
    "expression",
    [
        "MIT",
        "MIT AND Apache-2.0",
        "MIT OR Apache-2.0",
        "MIT AND Apache-2.0 AND BSD-3-Clause",
        "(MIT OR Apache-2.0) AND BSD-3-Clause",
        "MIT AND (Apache-2.0 OR BSD-3-Clause)",
        "(MIT AND Apache-2.0) OR BSD-3-Clause",
        "MIT OR (Apache-2.0 AND BSD-3-Clause)",
        "(MIT OR Apache-2.0) AND (GPL-2.0-only OR BSD-3-Clause)",
        "(MIT AND Apache-2.0) OR (GPL-2.0-only AND BSD-3-Clause)",
        "(MIT WITH Classpath-exception-2.0) AND (Apache-2.0 OR BSD-3-Clause)",
        # the writer emits a set with a single member for these, so existing files contain such sets
        "MIT OR MIT",
        "MIT AND MIT",
        "(MIT OR MIT) AND Apache-2.0",
        "MIT AND (Apache-2.0 OR Apache-2.0)",
        "(MIT AND MIT) OR (Apache-2.0 AND Apache-2.0)",
    ],
)
def test_license_expression_round_trip_through_rdf_graph(expression):
    original_expression = spdx_licensing.parse(expression)
    graph = Graph()
    parent_node = URIRef("https://some.namespace#SPDXRef-Package")
    add_license_expression_to_graph(
        original_expression, graph, parent_node, SPDX_NAMESPACE.licenseConcluded, "https://some.namespace"
    )
    license_expression_node = graph.value(parent_node, SPDX_NAMESPACE.licenseConcluded)

    parsed_expression = parse_license_expression(license_expression_node, graph, "https://some.namespace#")

    # the writer drops repeated licenses within a set (e.g. "MIT OR MIT"), so compare the simplified expressions
    assert parsed_expression.simplify() == original_expression.simplify()
