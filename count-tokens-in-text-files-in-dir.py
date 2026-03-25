#!/usr/bin/env python3
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from tiktoken_tools.text import dir_main

if __name__ == "__main__":
    dir_main()

