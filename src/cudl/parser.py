"""A small, framework-neutral parser for the first CUDL syntax subset.

This parser intentionally builds a generic tree. Meaning and rendering belong
to later semantic passes and host adapters, not to the parser itself.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re

from .diagnostics import Diagnostic, Severity
from .limits import MAX_LINE_CHARACTERS, MAX_NESTING_LEVEL, MAX_NODES, MAX_SOURCE_CHARACTERS


@dataclass(slots=True)
class Node:
    kind: str
    value: str = ""
    children: list["Node"] = field(default_factory=list)
    line: int = 1
    raw_source: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind,
            "value": self.value,
            "line": self.line,
            "raw_source": self.raw_source,
            "children": [child.to_dict() for child in self.children],
        }


@dataclass(slots=True)
class Document:
    nodes: list[Node]
    source: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "type": "CUDLDocument",
            "version": 1,
            "source": self.source,
            "nodes": [node.to_dict() for node in self.nodes],
        }


@dataclass(slots=True)
class ParseResult:
    document: Document
    diagnostics: list[Diagnostic]

    @property
    def has_errors(self) -> bool:
        return any(item.severity is Severity.ERROR for item in self.diagnostics)


_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*")
_TAG = re.compile(r"^<([A-Za-z_][A-Za-z0-9_-]*)(?:\s+([^<>]*))?>$")
_FUNCTION_STATEMENT = re.compile(r"^@([A-Za-z_][A-Za-z0-9_-]*)(?:\s+(.*))?$")
_VARIABLE_ASSIGNMENT = re.compile(r"^#[A-Za-z_][A-Za-z0-9_]*\s*=\s*\S.*$")
_NATIVE_BLOCKS = {"js", "javascript", "ts", "typescript", "python", "java", "kotlin", "swift", "c", "cpp", "rust", "go", "json"}


def _strip_comment(text: str) -> str:
    """Remove an inline double-hash comment without touching quoted text."""
    quote: str | None = None
    escaped = False
    index = 0
    while index < len(text):
        char = text[index]
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char in ("'", '"') and (
            index == 0 or text[index - 1].isspace() or text[index - 1] in "=(,[+-*/%<>!"
        ):
            quote = char
        elif text.startswith("##", index):
            return text[:index].rstrip()
        index += 1
    return text.strip()


def _unterminated_string_column(text: str) -> int | None:
    """Return the opening column of an unterminated quoted value, if any.

    Quotes begin a literal only at a token boundary. This keeps apostrophes in
    ordinary unquoted text (for example, "don't") from being misread.
    """
    quote: str | None = None
    start = 0
    escaped = False
    for index, char in enumerate(text):
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char in ("'", '"') and (
            index == 0 or text[index - 1].isspace() or text[index - 1] in "=(,[+-*/%<>!"
        ):
            quote = char
            start = index
    return start + 1 if quote is not None else None


def _has_unquoted_assignment(value: str) -> bool:
    """Return whether tag text contains an unquoted name=value attribute."""
    quote: str | None = None
    escaped = False
    for index, char in enumerate(value):
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char in ("'", '"') and (
            index == 0 or value[index - 1].isspace() or value[index - 1] in "=(,[+-*/%<>!"
        ):
            quote = char
        elif char == "=":
            left = value[:index].rstrip()
            if re.search(r"(?:^|\s)[A-Za-z_][A-Za-z0-9_-]*$", left):
                return True
    return False


def _split_statement(text: str) -> tuple[str, str]:
    """Split a statement while preserving CUDL's special prefixes."""
    tag = _TAG.fullmatch(text)
    if tag:
        return tag.group(1).casefold(), (tag.group(2) or "").strip()
    if text.startswith("#"):
        return "variable", text
    if text.startswith("@"):
        match = _FUNCTION_STATEMENT.fullmatch(text)
        if match:
            return "@" + match.group(1).casefold(), (match.group(2) or "").strip()
        return text, ""
    match = _NAME.match(text)
    if not match:
        return text, ""
    return match.group(0).casefold(), text[match.end():].strip()


def parse(text: str, source: str | None = None) -> ParseResult:
    """Parse the supported indentation-based CUDL subset.

    Four spaces form one indentation level. Blank lines and full-line comments
    beginning with double hash are ignored. A single hash starts a variable
    declaration/reference and is never treated as a comment.
    """
    if len(text) > MAX_SOURCE_CHARACTERS:
        return ParseResult(
            document=Document(nodes=[], source=source),
            diagnostics=[Diagnostic(
                code="CUDL1005",
                message=f"Source exceeds the {MAX_SOURCE_CHARACTERS}-character safety limit.",
                severity=Severity.ERROR,
                line=1,
                column=1,
                source=source,
                suggestion="Split the source into smaller CUDL modules.",
                end_column=2,
                line_text=text.splitlines()[0] if text.splitlines() else "",
            )],
        )

    roots: list[Node] = []
    diagnostics: list[Diagnostic] = []
    stack: list[tuple[int, Node]] = []
    native_node: Node | None = None
    native_indent: int | None = None
    native_lines: list[str] = []
    node_count = 0

    def finish_native_block() -> None:
        nonlocal native_node, native_indent, native_lines
        if native_node is not None:
            native_node.raw_source = "\n".join(native_lines).rstrip("\n")
        native_node = None
        native_indent = None
        native_lines = []

    for line_number, raw in enumerate(text.splitlines(), start=1):
        if len(raw) > MAX_LINE_CHARACTERS:
            finish_native_block()
            diagnostics.append(Diagnostic(
                code="CUDL1006",
                message=f"Line exceeds the {MAX_LINE_CHARACTERS}-character safety limit.",
                severity=Severity.ERROR,
                line=line_number,
                column=MAX_LINE_CHARACTERS + 1,
                source=source,
                suggestion="Split long text or native code across multiple indented lines.",
                end_column=MAX_LINE_CHARACTERS + 2,
                line_text=raw,
            ))
            continue

        if native_node is not None:
            leading_native = raw[: len(raw) - len(raw.lstrip(" "))]
            native_width = len(leading_native)
            if not raw.strip() or native_width > (native_indent or 0):
                if not raw.strip():
                    native_lines.append("")
                else:
                    base = (native_indent or 0) + 4
                    native_lines.append(raw[base:] if len(raw) >= base else "")
                continue
            finish_native_block()

        if not raw.strip() or raw.lstrip().startswith("##"):
            continue

        leading = raw[: len(raw) - len(raw.lstrip(" \t"))]
        if "\t" in leading:
            diagnostics.append(Diagnostic(
                code="CUDL1001",
                message="Tabs are not allowed for indentation; use four spaces.",
                severity=Severity.ERROR,
                line=line_number,
                column=1,
                source=source,
                suggestion="Replace indentation tabs with spaces.",
                end_column=2,
                line_text=raw,
            ))
            continue

        indent = len(leading)
        if indent % 4:
            diagnostics.append(Diagnostic(
                code="CUDL1002",
                message="Indentation must use multiples of four spaces.",
                severity=Severity.ERROR,
                line=line_number,
                column=1,
                source=source,
                suggestion="Align this statement to a four-space indentation level.",
                end_column=indent + 1,
                line_text=raw,
            ))
            continue
        if indent // 4 > MAX_NESTING_LEVEL:
            diagnostics.append(Diagnostic(
                code="CUDL1007",
                message=f"Nesting exceeds the {MAX_NESTING_LEVEL}-level safety limit.",
                severity=Severity.ERROR,
                line=line_number,
                column=1,
                source=source,
                suggestion="Flatten deeply nested content or split it into smaller components.",
                end_column=indent + 2,
                line_text=raw,
            ))
            continue

        statement = _strip_comment(raw[indent:])
        if not statement:
            continue

        unterminated_column = _unterminated_string_column(statement)
        if unterminated_column is not None:
            column = indent + unterminated_column
            diagnostics.append(Diagnostic(
                code="CUDL1011",
                message="Quoted text must close on the same source line.",
                severity=Severity.ERROR,
                line=line_number,
                column=column,
                source=source,
                suggestion="Close the quote on this line or use unquoted text for an ordinary phrase.",
                end_column=column + 1,
                line_text=raw,
            ))
            continue

        tag_match = _TAG.fullmatch(statement)
        if statement.startswith("<") and (
            tag_match is None or _has_unquoted_assignment(tag_match.group(2) or "")
        ):
            diagnostics.append(Diagnostic(
                code="CUDL1009",
                message="Layout tags use <tag optional text>; closing tags and inline name=value attributes are not supported.",
                severity=Severity.ERROR,
                line=line_number,
                column=indent + 1,
                source=source,
                suggestion="Use one opening tag per line, put properties in indented assignments, and let indentation close the block.",
                end_column=indent + len(statement) + 1,
                line_text=raw,
            ))
            continue

        if statement.startswith("@") and _FUNCTION_STATEMENT.fullmatch(statement) is None:
            diagnostics.append(Diagnostic(
                code="CUDL1010",
                message="A function statement must use @name followed by optional whitespace-separated arguments.",
                severity=Severity.ERROR,
                line=line_number,
                column=indent + 1,
                source=source,
                suggestion="Use @greet or @greet #person; separate the function name from its arguments with whitespace.",
                end_column=indent + len(statement) + 1,
                line_text=raw,
            ))
            continue

        if statement.startswith("#") and not _VARIABLE_ASSIGNMENT.fullmatch(statement):
            diagnostics.append(Diagnostic(
                code="CUDL1004",
                message="A variable statement must assign a value to a valid hash-prefixed name.",
                severity=Severity.ERROR,
                line=line_number,
                column=indent + 1,
                source=source,
                suggestion="Use: #name = value",
                end_column=indent + len(statement) + 1,
                line_text=raw,
            ))
            continue

        if node_count >= MAX_NODES:
            diagnostics.append(Diagnostic(
                code="CUDL1008",
                message=f"Document exceeds the {MAX_NODES}-node safety limit.",
                severity=Severity.ERROR,
                line=line_number,
                column=indent + 1,
                source=source,
                suggestion="Split the application into smaller CUDL modules.",
                end_column=indent + len(statement) + 1,
                line_text=raw,
            ))
            break
        node_count += 1

        kind, value = _split_statement(statement)
        node = Node(kind=kind, value=value, line=line_number)

        while stack and stack[-1][0] >= indent:
            stack.pop()

        expected_indent = stack[-1][0] + 4 if stack else 0
        if indent > expected_indent:
            diagnostics.append(Diagnostic(
                code="CUDL1003",
                message="Unexpected indentation level.",
                severity=Severity.ERROR,
                line=line_number,
                column=indent + 1,
                source=source,
                suggestion="Indent nested statements by exactly four spaces.",
                end_column=indent + 2,
                line_text=raw,
            ))
            indent = expected_indent

        if stack and indent == stack[-1][0] + 4:
            stack[-1][1].children.append(node)
        else:
            roots.append(node)

        stack.append((indent, node))
        if kind.casefold() in _NATIVE_BLOCKS:
            native_node = node
            native_indent = indent
            native_lines = []

    finish_native_block()

    return ParseResult(
        document=Document(nodes=roots, source=source),
        diagnostics=diagnostics,
    )
