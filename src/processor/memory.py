"""
memory.py - the processor's 256-byte memory.

Holds both program code and data (von Neumann style). It knows nothing
about instructions; it only stores and returns byte values.
"""
from __future__ import annotations

from typing import Mapping

from .instruction_set import BYTE_MASK, MEMORY_SIZE


class Memory:
    """256 cells, addresses 0x00-0xFF, each holding one byte (0-255)."""

    def __init__(self) -> None:
        self._cells = bytearray(MEMORY_SIZE)

    def read(self, address: int) -> int:
        self._check_address(address)
        return self._cells[address]

    def write(self, address: int, value: int) -> None:
        self._check_address(address)
        self._check_value(value)
        self._cells[address] = value

    def load(self, image: Mapping[int, int]) -> None:
        """Write many bytes at once, e.g. {0x00: 0x11, 0x01: 0x80}.

        Every entry is validated before anything is written, so a bad
        image leaves memory unchanged.
        """
        for address, value in image.items():
            self._check_address(address)
            self._check_value(value)
        for address, value in image.items():
            self._cells[address] = value

    def clear(self) -> None:
        """Set every cell to 0."""
        self._cells[:] = bytes(MEMORY_SIZE)

    def snapshot(self) -> list[int]:
        """Return a copy of all 256 cells as a list of ints."""
        return list(self._cells)

    @staticmethod
    def _check_address(address: int) -> None:
        if not isinstance(address, int) or not 0 <= address < MEMORY_SIZE:
            raise ValueError(f"Memory address out of range: {address!r} (must be 0-255)")

    @staticmethod
    def _check_value(value: int) -> None:
        if not isinstance(value, int) or not 0 <= value <= BYTE_MASK:
            raise ValueError(f"Memory value out of range: {value!r} (must be 0-255)")