#!/bin/sh
set -eu

dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec uv tool run --python 3.15 --from "$dir"/jira_analytics-*.whl \
    jira-analytics --config "$dir/config.toml" "$@"
