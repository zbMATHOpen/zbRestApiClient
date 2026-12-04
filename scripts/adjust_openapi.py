"""
Adjust the openapi.json specification to be compatible with the
 OpenAPI Python generator.

The generator turns array-valued enums into string enums, for example:

["m", "manual"] -> '["m","manual"]'

Therefore, we
"""

from copy import deepcopy
import json
from pathlib import Path
from typing import Any

import click


def fix_enums(spec: dict[str, Any]) -> dict[str, Any]:
    prepared = deepcopy(spec)
    schemas = prepared.get("components", {}).get("schemas", {})
    for name in ("AuthorState", "DocumentState", "SerialState"):
        schema = schemas.get(name, {})
        enum_values = schema.get("enum", [])

        if not any(isinstance(value, list) for value in enum_values):
            # if no enum value is an array, there is nothing to do
            continue

        # we now expect every enum value to be an array of two strings
        # otherwise, the API schema has changed and this script needs to be
        # updated
        if not all(
            isinstance(value, list)
            and len(value) == 2
            and all(isinstance(item, str) for item in value)
            for value in enum_values
        ):
            raise ValueError(
                f"{name}: is not an array of pairs of strings as expected, "
                "the API schema has changed. Review the script."
            )

        schema.pop("enum")
        schema.update(
            type="array",
            minItems=2,
            maxItems=2,
            items={"type": "string"},
        )
        click.echo(f"Adjusted {name}: array enum -> pair of strings")

    return prepared


@click.command(
    help="Adjust the openapi.json specification to be compatible with the"
         " OpenAPI Python generator."
)
@click.argument(
    "source",
    type=click.Path(exists=True),
    default=Path(__file__).parent.parent / "openapi" / "openapi.json",
    help="Path to the original openapi.json file which should be adjusted."
)
@click.argument(
    "target",
    type=click.Path(),
    default=Path(__file__).parent.parent / "openapi" / "openapi-adjusted.json",
    help="Path to the adjusted openapi.json file."
)
def main(source: Path, target: Path) -> None:
    source = Path(source)
    target = Path(target)
    if source.resolve() == target.resolve():
        click.echo("source and target must be different files")
        return

    original_spec = json.loads(source.read_text(encoding="utf-8"))
    adjusted_spec = fix_enums(original_spec)
    target.write_text(
        json.dumps(
            adjusted_spec,
            indent=2,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )

    click.echo(f"Adjusted openapi schema: {source} -> {target}")


if __name__ == "__main__":
    main()
