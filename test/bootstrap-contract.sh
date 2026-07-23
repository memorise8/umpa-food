#!/usr/bin/env bash
set -euo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${root_dir}"

require_file() {
  test -f "$1" || {
    printf 'missing required file: %s\n' "$1" >&2
    exit 1
  }
}

require_text() {
  grep -Fq -- "$2" "$1" || {
    printf 'missing required text in %s: %s\n' "$1" "$2" >&2
    exit 1
  }
}

require_file package.json
require_file pnpm-workspace.yaml
require_file .node-version
require_file .npmrc
require_file .gitignore
require_file .env.example
require_file Makefile
require_file README.md

require_text package.json '"packageManager": "pnpm@10.14.0"'
require_text package.json '"node": "20.20.2"'
require_text package.json '"corepack": "0.34.6"'
require_text pnpm-workspace.yaml '  - "apps/mobile"'
require_text pnpm-workspace.yaml '  - "apps/coupang-extension"'
require_text pnpm-workspace.yaml '  - "services/api"'
require_text pnpm-workspace.yaml '  - "packages/shared"'
require_text .node-version '20.20.2'
require_text .npmrc 'manage-package-manager-versions=true'
require_text .gitignore '.venv/'
require_text .env.example 'OPENAI_API_KEY='
require_text Makefile '.venv/bin/python'
require_text README.md 'corepack enable'
require_text README.md '.venv/bin/python'

for package_dir in apps/mobile apps/coupang-extension services/api packages/shared; do
  require_file "${package_dir}/package.json"
done

printf 'bootstrap contract verified\n'
