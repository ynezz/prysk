"""Shared test utilities for unit tests"""
from pathlib import Path


def create_directory(root, name):
    """Create a directory and return its path"""
    _dir = Path(root) / name
    _dir.mkdir()
    return _dir


def create_file(directory, name, data):
    """Create a file with data and return its path"""
    file = Path(directory) / name
    file.write_text(data)
    return file
