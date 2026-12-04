#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(dirname -- "${BASH_SOURCE[0]}")

SPEC_FILE="$ROOT_DIR/openapi/openapi.json"
PACKAGE_VERSION="1.0.0"
PACKAGE_NAME="zbmath_client.generated"

TEMP_DIR="$(mktemp -d)"
TARGET_DIR="$ROOT_DIR/src/zbmath_client/generated"
METADATA_DIR="$ROOT_DIR/generated-client-metadata"
GENERATED_PACKAGE_DIR="$TEMP_DIR/zbmath_client/generated"
ADJUSTED_SPEC_FILE="$TEMP_DIR/openapi.json"

cleanup() {
    rm -rf "$TEMP_DIR"
}

trap cleanup EXIT

if [[ ! -f "$SPEC_FILE" ]]; then
    echo "OpenAPI specification was not found:"
    echo "$SPEC_FILE"
    exit 1
fi

echo "Adjusting OpenAPI specification for OpenAPI Python generator..."
"${PYTHON:-python3}" "$ROOT_DIR/scripts/adjust_openapi.py" \
    "$SPEC_FILE" "$ADJUSTED_SPEC_FILE"

echo "Generating client..."

npx @openapitools/openapi-generator-cli generate \
    -i "$ADJUSTED_SPEC_FILE" \
    -g python \
    --library urllib3 \
    -o "$TEMP_DIR" \
    --additional-properties="packageName=$PACKAGE_NAME,packageVersion=$PACKAGE_VERSION,disallowAdditionalPropertiesIfNotPresent=false" \
    --openapitools "$ROOT_DIR/openapitools.json"

if [[ ! -d "$GENERATED_PACKAGE_DIR" ]]; then
    echo "Generated package was not found:"
    echo "$GENERATED_PACKAGE_DIR"
    exit 1
fi

echo "Replacing generated Python package..."

rm -rf "$TARGET_DIR"
mkdir -p "$TARGET_DIR"
cp -R "$GENERATED_PACKAGE_DIR/." "$TARGET_DIR/"

echo "Copying generated project metadata..."

rm -rf "$METADATA_DIR"
mkdir -p "$METADATA_DIR"

for file in \
    pyproject.toml \
    setup.py \
    setup.cfg \
    requirements.txt \
    test-requirements.txt \
    README.md
do
    if [[ -f "$TEMP_DIR/$file" ]]; then
        cp "$TEMP_DIR/$file" "$METADATA_DIR/"
    fi
done

echo "Generated package:"
echo "$TARGET_DIR"

echo "Generated metadata:"
echo "$METADATA_DIR"

echo "Client generation completed."
