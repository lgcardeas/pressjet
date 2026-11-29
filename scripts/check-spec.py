"""Checks the specification: the schemas are valid JSON Schema 2020-12, the fixtures follow them,
and the OpenAPI document is valid OpenAPI 3.1 with its schema references resolved.

    pip install jsonschema openapi-spec-validator
    python scripts/check-spec.py
"""

import json
import pathlib
import sys

import jsonschema
from referencing import Registry, Resource
from openapi_spec_validator import validate
from openapi_spec_validator.readers import read_from_filename

SPEC = pathlib.Path(__file__).resolve().parent.parent / "spec"

# defects.document.json is absent on purpose: it holds a keyword the document schema refuses, which
# is one of the defects its report must name.
FIXTURES = {
    "invoice.document.json": "document.schema.json",
    "lease.document.json": "document.schema.json",
    "verified.document.json": "document.schema.json",
    "terms.flow.json": "flow.schema.json",
    "defects.report.json": "check.schema.json",
}


def main() -> int:
    for fixture, schema_name in FIXTURES.items():
        schema = json.loads((SPEC / schema_name).read_text())
        jsonschema.Draft202012Validator.check_schema(schema)
        document = json.loads((SPEC / "fixtures" / fixture).read_text())
        jsonschema.Draft202012Validator(schema).validate(document)
        print(f"{fixture} follows {schema_name}")

    native = json.loads((SPEC / "document.schema.json").read_text())
    registry = Registry().with_resource(native["$id"], Resource.from_contents(native))
    template = json.loads((SPEC / "template.schema.json").read_text())
    jsonschema.Draft202012Validator.check_schema(template)
    validator = jsonschema.Draft202012Validator(template, registry=registry)
    for path in sorted((SPEC.parent / "sdks/typescript/templates").glob("*.json")):
        validator.validate(json.loads(path.read_text()))
        print(f"{path.name} follows template.schema.json")

    specification, base_uri = read_from_filename(str(SPEC / "openapi.yaml"))
    validate(specification, base_uri=base_uri)
    print("openapi.yaml is valid OpenAPI")

    return 0


if __name__ == "__main__":
    sys.exit(main())
