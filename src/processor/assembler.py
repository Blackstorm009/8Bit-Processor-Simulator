"""
assembler.py - converts P01 assembly text into a memory image.

Input:  assembly source as a string
Output: AssemblyResult with a {address: byte} image, a listing for the GUI,
        and the label table. Errors raise AssemblerError with a line number.

Two passes:
  Pass 1 - assign an address to every instruction and data byte, record the
           address of every label, and check that no address is used twice
           and that nothing runs past address 0xFF.
  Pass 2 - encode every instruction using the now-known label addresses.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .instruction_set import (
    ADDRESS_MASK,
    DIR,
    IDX,
    IMM,
    MEMORY_SIZE,
    NONE,
    lookup,
)

# Mnemonics that take no operand. Written without an operand in source,
# they still occupy two bytes; the second byte is 00.
NO_OPERAND = frozenset({"NOP", "HLT", "INX", "TXA"})


class AssemblerError(Exception):
    """An error in the assembly source, with the line number where it occurred."""

    def __init__(self, line_no: int, message: str, line_text: str = "") -> None:
        self.line_no = line_no
        self.message = message
        self.line_text = line_text
        super().__init__(f"Line {line_no}: {message}")


@dataclass
class ListingLine:
    """One line of the assembled output, for the machine-code viewer."""
    line_no: int
    address: int | None       # None for lines that produce no bytes
    data: list[int]           # bytes emitted by this line
    source: str               # original source text, comment included
    label: str | None = None


@dataclass
class AssemblyResult:
    image: dict[int, int]                 # {address: byte}, used by CPU.load_image()
    labels: dict[str, int]                # label name -> address
    listing: list[ListingLine] = field(default_factory=list)
    code_bytes: int = 0                   # bytes produced by instructions
    data_bytes: int = 0                   # bytes produced by DB


# ----------------------------------------------------------------------
# Lexing helpers
# ----------------------------------------------------------------------
def _strip_comment(line: str) -> str:
    """Remove everything after ';' and surrounding whitespace."""
    return line.split(";", 1)[0].strip()


def _parse_number(text: str, line_no: int, allow_negative: bool) -> int:
    """Parse a decimal or 0x-prefixed hex number. Returns the Python int."""
    token = text.strip()
    negative = token.startswith("-")
    if negative:
        if not allow_negative:
            raise AssemblerError(line_no, f"Negative value '{text}' is not allowed here")
        token = token[1:]
    try:
        value = int(token, 16) if token.lower().startswith("0x") else int(token, 10)
    except ValueError:
        raise AssemblerError(line_no, f"'{text}' is not a valid number") from None
    return -value if negative else value


def _to_byte(value: int, line_no: int, what: str) -> int:
    """Convert a value to an 8-bit byte. Negative values use two's complement."""
    if -128 <= value <= 255:
        return value & 0xFF
    raise AssemblerError(line_no, f"{what} {value} is out of range (must be -128 to 255)")


def _is_identifier(text: str) -> bool:
    return bool(text) and (text[0].isalpha() or text[0] == "_") and \
        all(ch.isalnum() or ch == "_" for ch in text)


# ----------------------------------------------------------------------
# Operand resolution
# ----------------------------------------------------------------------
def _resolve_address(token: str, labels: dict[str, int], line_no: int) -> int:
    """Turn an address operand (number or label) into an address 0-255."""
    if _is_identifier(token) and not token.lower().startswith("0x"):
        if token not in labels:
            raise AssemblerError(line_no, f"Undefined label '{token}'")
        return labels[token]
    value = _parse_number(token, line_no, allow_negative=False)
    if not 0 <= value <= ADDRESS_MASK:
        raise AssemblerError(line_no, f"Address {value} is out of range (must be 0-255)")
    return value


def _resolve_immediate(token: str, labels: dict[str, int], line_no: int) -> int:
    """Turn an immediate operand (#value) into a byte. Labels are allowed as values."""
    if _is_identifier(token) and not token.lower().startswith("0x"):
        if token not in labels:
            raise AssemblerError(line_no, f"Undefined label '{token}'")
        return _to_byte(labels[token], line_no, "Label value")
    value = _parse_number(token, line_no, allow_negative=True)
    return _to_byte(value, line_no, "Immediate value")


# ----------------------------------------------------------------------
# Parsing one source line
# ----------------------------------------------------------------------
@dataclass
class _Parsed:
    line_no: int
    source: str
    label: str | None
    mnemonic: str | None      # upper-case, None for label-only or directive lines
    operand: str | None       # raw operand text, None if absent
    directive: str | None     # "ORG" or "DB" or None
    directive_args: str | None


def _parse_line(line_no: int, raw: str) -> _Parsed:
    body = _strip_comment(raw)
    label = None

    if ":" in body:
        head, rest = body.split(":", 1)
        head = head.strip()
        if not _is_identifier(head):
            raise AssemblerError(line_no, f"Invalid label name '{head}'", raw)
        label = head
        body = rest.strip()

    if not body:
        return _Parsed(line_no, raw, label, None, None, None, None)

    parts = body.split(None, 1)
    word = parts[0].upper()
    rest = parts[1].strip() if len(parts) > 1 else None

    if word in ("ORG", "DB"):
        if rest is None:
            raise AssemblerError(line_no, f"{word} needs a value", raw)
        return _Parsed(line_no, raw, label, None, None, word, rest)

    return _Parsed(line_no, raw, label, word, rest, None, None)


def _split_values(text: str, line_no: int) -> list[str]:
    values = [v.strip() for v in text.split(",")]
    if any(v == "" for v in values):
        raise AssemblerError(line_no, "Empty value in list (check for extra commas)")
    return values


# ----------------------------------------------------------------------
# Main entry point
# ----------------------------------------------------------------------
def assemble(source: str) -> AssemblyResult:
    """Assemble P01 source text. Raises AssemblerError on the first problem found."""
    lines = source.splitlines()
    parsed = [_parse_line(i, raw) for i, raw in enumerate(lines, start=1)]

    # ---------- Pass 1: addresses, labels, overlap and bounds checks ----------
    labels: dict[str, int] = {}
    owner: dict[int, int] = {}                    # address -> line that claimed it
    address = 0
    layout: list[tuple[_Parsed, int, int]] = []   # (line, start address, byte count)

    def claim(start: int, count: int, line_no: int) -> None:
        """Mark `count` bytes from `start` as used by `line_no`.

        Rejects anything that runs past 0xFF and any address that another
        line already claimed.
        """
        if start + count > MEMORY_SIZE:
            raise AssemblerError(
                line_no,
                f"Program is too large: runs past address 0xFF (address {start + count})",
            )
        for a in range(start, start + count):
            if a in owner:
                raise AssemblerError(
                    line_no,
                    f"Address 0x{a:02X} overlaps data or code already placed by line {owner[a]}",
                )
            owner[a] = line_no

    for p in parsed:
        if p.label is not None:
            if p.label in labels:
                raise AssemblerError(p.line_no, f"Label '{p.label}' is defined twice", p.source)
            labels[p.label] = address

        if p.directive == "ORG":
            value = _parse_number(p.directive_args, p.line_no, allow_negative=False)
            if not 0 <= value < MEMORY_SIZE:
                raise AssemblerError(p.line_no, f"ORG address {value} is out of range", p.source)
            address = value
            layout.append((p, address, 0))
            if p.label is not None:
                labels[p.label] = address

        elif p.directive == "DB":
            count = len(_split_values(p.directive_args, p.line_no))
            claim(address, count, p.line_no)
            layout.append((p, address, count))
            address += count

        elif p.mnemonic is not None:
            claim(address, 2, p.line_no)
            layout.append((p, address, 2))
            address += 2

        else:
            layout.append((p, address, 0))

    # ---------- Pass 2: encode ----------
    image: dict[int, int] = {}
    listing: list[ListingLine] = []
    code_bytes = 0
    data_bytes = 0

    for p, start, count in layout:
        emitted: list[int] = []

        if p.directive == "DB":
            for token in _split_values(p.directive_args, p.line_no):
                emitted.append(_to_byte(_parse_number(token, p.line_no, True),
                                        p.line_no, "Data value"))
            data_bytes += len(emitted)

        elif p.mnemonic is not None:
            emitted = _encode_instruction(p, labels)
            code_bytes += len(emitted)

        for offset, value in enumerate(emitted):
            image[start + offset] = value

        listing.append(ListingLine(
            line_no=p.line_no,
            address=start if (emitted or p.label or p.directive == "ORG") else None,
            data=emitted,
            source=p.source,
            label=p.label,
        ))

    if not image:
        raise AssemblerError(0, "The program is empty: there is nothing to assemble")

    return AssemblyResult(image=image, labels=labels, listing=listing,
                          code_bytes=code_bytes, data_bytes=data_bytes)


def _encode_instruction(p: _Parsed, labels: dict[str, int]) -> list[int]:
    """Encode one instruction line into two bytes."""
    mnemonic = p.mnemonic
    operand = p.operand

    if mnemonic in NO_OPERAND:
        if operand is not None:
            raise AssemblerError(p.line_no, f"{mnemonic} takes no operand", p.source)
        spec = lookup(mnemonic, NONE)
        if spec is None:
            raise AssemblerError(p.line_no, f"Unknown mnemonic '{mnemonic}'", p.source)
        return [spec.opcode, 0x00]

    if operand is None:
        raise AssemblerError(p.line_no, f"{mnemonic} needs an operand", p.source)

    if operand.startswith("#"):
        spec = lookup(mnemonic, IMM)
        if spec is None:
            raise AssemblerError(p.line_no,
                                 f"{mnemonic} does not support immediate values (#)", p.source)
        value = _resolve_immediate(operand[1:].strip(), labels, p.line_no)
        return [spec.opcode, value]

    if mnemonic in ("LDAX", "ADDX"):
        spec = lookup(mnemonic, IDX)
        address = _resolve_address(operand, labels, p.line_no)
        return [spec.opcode, address]

    spec = lookup(mnemonic, DIR)
    if spec is None:
        if lookup(mnemonic, IMM) is not None:
            raise AssemblerError(p.line_no,
                                 f"{mnemonic} needs an immediate value, written as #{operand}",
                                 p.source)
        raise AssemblerError(p.line_no, f"Unknown mnemonic '{mnemonic}'", p.source)
    address = _resolve_address(operand, labels, p.line_no)
    return [spec.opcode, address]