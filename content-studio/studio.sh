#!/bin/bash
# Runs the video studio with its own Python.  Example: ./studio.sh doctor
cd "$(dirname "$0")" && exec .venv/bin/python studio/studio.py "$@"
