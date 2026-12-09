# SPDX-FileCopyrightText: 2022 spdx contributors
#
# SPDX-License-Identifier: Apache-2.0

from collections import defaultdict

from beartype.typing import Dict, List, Optional, Set, Tuple

from spdx_tools.spdx.model import Document, Package, Relationship, RelationshipType
from spdx_tools.spdx.model.relationship_filters import filter_by_type_and_origin, filter_by_type_and_target
from spdx_tools.spdx.validation.checksum_validator import validate_checksums
from spdx_tools.spdx.validation.external_package_ref_validator import validate_external_package_refs
from spdx_tools.spdx.validation.license_expression_validator import (
    validate_license_expression,
    validate_license_expressions,
)
from spdx_tools.spdx.validation.package_verification_code_validator import validate_verification_code
from spdx_tools.spdx.validation.spdx_id_validators import get_set_of_all_file_spdx_ids, validate_spdx_id
from spdx_tools.spdx.validation.uri_validators import validate_download_location, validate_url
from spdx_tools.spdx.validation.validation_message import SpdxElementType, ValidationContext, ValidationMessage


def group_relationships_by_origin_and_target(
    relationships: List[Relationship],
) -> Tuple[Dict[str, List[Relationship]], Dict[str, List[Relationship]]]:
    """Group the relationships by origin resp. target, to look them up without scanning all of them.
    The result is a snapshot: build it again after modifying the document."""
    relationships_by_origin: Dict[str, List[Relationship]] = defaultdict(list)
    relationships_by_target: Dict[str, List[Relationship]] = defaultdict(list)
    for relationship in relationships:
        relationships_by_origin[relationship.spdx_element_id].append(relationship)
        if isinstance(relationship.related_spdx_element_id, str):
            relationships_by_target[relationship.related_spdx_element_id].append(relationship)

    return relationships_by_origin, relationships_by_target


def validate_packages(
    packages: List[Package], spdx_version: str, document: Optional[Document] = None
) -> List[ValidationMessage]:
    validation_messages: List[ValidationMessage] = []
    if document:
        file_spdx_ids: Set[str] = get_set_of_all_file_spdx_ids(document)
        relationships_by_origin, relationships_by_target = group_relationships_by_origin_and_target(
            document.relationships
        )
        for package in packages:
            validation_messages.extend(
                validate_package_within_document(
                    package,
                    spdx_version,
                    document,
                    file_spdx_ids=file_spdx_ids,
                    relationships_by_origin=relationships_by_origin,
                    relationships_by_target=relationships_by_target,
                )
            )
    else:
        for package in packages:
            validation_messages.extend(validate_package(package, spdx_version))

    return validation_messages


def validate_package_within_document(
    package: Package,
    spdx_version: str,
    document: Document,
    file_spdx_ids: Optional[Set[str]] = None,
    relationships_by_origin: Optional[Dict[str, List[Relationship]]] = None,
    relationships_by_target: Optional[Dict[str, List[Relationship]]] = None,
) -> List[ValidationMessage]:
    validation_messages: List[ValidationMessage] = []
    context = ValidationContext(
        spdx_id=package.spdx_id,
        parent_id=document.creation_info.spdx_id,
        element_type=SpdxElementType.PACKAGE,
        full_element=package,
    )

    for message in validate_spdx_id(package.spdx_id, document):
        validation_messages.append(ValidationMessage(message, context))

    if not package.files_analyzed:
        if file_spdx_ids is None:
            file_spdx_ids = get_set_of_all_file_spdx_ids(document)
        if relationships_by_origin is None or relationships_by_target is None:
            relationships_by_origin, relationships_by_target = group_relationships_by_origin_and_target(
                document.relationships
            )

        package_contains_relationships = filter_by_type_and_origin(
            relationships_by_origin.get(package.spdx_id, []), RelationshipType.CONTAINS, package.spdx_id
        )
        package_contains_file_relationships = [
            relationship
            for relationship in package_contains_relationships
            if isinstance(relationship.related_spdx_element_id, str)
            and relationship.related_spdx_element_id in file_spdx_ids
        ]

        contained_in_package_relationships = filter_by_type_and_target(
            relationships_by_target.get(package.spdx_id, []), RelationshipType.CONTAINED_BY, package.spdx_id
        )
        file_contained_in_package_relationships = [
            relationship
            for relationship in contained_in_package_relationships
            if relationship.spdx_element_id in file_spdx_ids
        ]

        combined_relationships: List[Relationship] = (
            package_contains_file_relationships + file_contained_in_package_relationships
        )

        if combined_relationships:
            validation_messages.append(
                ValidationMessage(
                    f"package must contain no elements if files_analyzed is False, but found {combined_relationships}",
                    context,
                )
            )

    validation_messages.extend(validate_license_expression(package.license_concluded, document, package.spdx_id))

    license_info_from_files = package.license_info_from_files
    if license_info_from_files:
        if not package.files_analyzed:
            validation_messages.append(
                ValidationMessage(
                    f"license_info_from_files must be None if files_analyzed is False, but is: "
                    f"{license_info_from_files}",
                    context,
                )
            )
        else:
            validation_messages.extend(
                validate_license_expressions(license_info_from_files, document, package.spdx_id)
            )

    validation_messages.extend(validate_license_expression(package.license_declared, document, package.spdx_id))

    validation_messages.extend(validate_package(package, spdx_version, context))

    return validation_messages


def validate_package(
    package: Package, spdx_version: str, context: Optional[ValidationContext] = None
) -> List[ValidationMessage]:
    validation_messages: List[ValidationMessage] = []
    if not context:
        context = ValidationContext(
            spdx_id=package.spdx_id, element_type=SpdxElementType.PACKAGE, full_element=package
        )

    download_location = package.download_location
    if isinstance(download_location, str):
        for message in validate_download_location(download_location):
            validation_messages.append(ValidationMessage("package download_location " + message, context))

    homepage = package.homepage
    if isinstance(homepage, str):
        for message in validate_url(homepage):
            validation_messages.append(ValidationMessage("homepage " + message, context))

    verification_code = package.verification_code
    if verification_code:
        if not package.files_analyzed:
            validation_messages.append(
                ValidationMessage(
                    f"verification_code must be None if files_analyzed is False, but is: {verification_code}", context
                )
            )
        else:
            validation_messages.extend(validate_verification_code(verification_code, package.spdx_id))

    validation_messages.extend(validate_checksums(package.checksums, package.spdx_id, spdx_version))

    validation_messages.extend(
        validate_external_package_refs(package.external_references, package.spdx_id, spdx_version)
    )

    if spdx_version == "SPDX-2.2":
        if package.primary_package_purpose is not None:
            validation_messages.append(
                ValidationMessage("primary_package_purpose is not supported in SPDX-2.2", context)
            )
        if package.built_date is not None:
            validation_messages.append(ValidationMessage("built_date is not supported in SPDX-2.2", context))
        if package.release_date is not None:
            validation_messages.append(ValidationMessage("release_date is not supported in SPDX-2.2", context))
        if package.valid_until_date is not None:
            validation_messages.append(ValidationMessage("valid_until_date is not supported in SPDX-2.2", context))

        if package.license_concluded is None:
            validation_messages.append(ValidationMessage("license_concluded is mandatory in SPDX-2.2", context))
        if package.license_declared is None:
            validation_messages.append(ValidationMessage("license_declared is mandatory in SPDX-2.2", context))
        if package.copyright_text is None:
            validation_messages.append(ValidationMessage("copyright_text is mandatory in SPDX-2.2", context))

    return validation_messages
