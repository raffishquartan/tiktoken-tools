#!/usr/bin/env bash
# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

dir1="$1"
dir2="$2"

# Compare base names relative to their roots
comm -23 \
  <(find "$dir1" -type f -name '*.pdf' | sed "s|^$dir1/||;s|\.pdf$||" | sort) \
  <(find "$dir2" -type f -name '*.ocred.pdf' | sed "s|^$dir2/||;s|\.ocred\.pdf$||" | sort)

