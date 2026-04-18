# Copyright (c) 2026 Chris Fogelberg. All rights reserved.
# Licensed for personal use only.

import tiktoken

DEFAULT_MODEL = "gpt-4o-mini"


def get_encoder(model: str = DEFAULT_MODEL):
    """Get a tiktoken encoder for the given model, falling back to o200k_base."""
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError:
        return tiktoken.get_encoding("o200k_base")
