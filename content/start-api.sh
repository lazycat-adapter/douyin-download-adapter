#!/bin/sh
set -eu

# Only the API container migrates. A failed migration must stop API startup.
dtk-entrypoint migrate
exec dtk-entrypoint api
