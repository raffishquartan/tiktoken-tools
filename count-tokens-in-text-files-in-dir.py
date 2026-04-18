#!/usr/bin/env python3
# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from tiktoken_tools.text import dir_main

if __name__ == "__main__":
    dir_main()

