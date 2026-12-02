import pytest

from cudl.lexer import LexError, TokenKind, tokenize


def test_tokenizes_page_and_nested_content():
    tokens = tokenize('page Home\n    title Welcome\n')
    kinds = [token.kind for token in tokens]
    assert kinds == [
        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.NEWLINE,
        TokenKind.INDENT,
        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.NEWLINE,
        TokenKind.DEDENT,
        TokenKind.EOF,
    ]


def test_tokenizes_angle_bracket_layout_tags():
    tokens = tokenize("<button Get Started>\n    <WelcomeCard>")
    tags = [token for token in tokens if token.kind is TokenKind.TAG]
    assert [token.value for token in tags] == ["button Get Started", "WelcomeCard"]


def test_tokenizes_navigation_arrow_and_component_reference():
    tokens = tokenize('@Profile -> open')
    assert [token.kind for token in tokens[:-2]] == [
        TokenKind.AT,
        TokenKind.IDENTIFIER,
        TokenKind.ARROW,
        TokenKind.IDENTIFIER,
    ]


def test_tokenizes_hash_variable_and_ignores_double_hash_comment():
    tokens = tokenize("## comment\n#name = Harry ## inline comment\n")
    assert [token.kind for token in tokens] == [
        TokenKind.HASH,
        TokenKind.IDENTIFIER,
        TokenKind.OPERATOR,
        TokenKind.IDENTIFIER,
        TokenKind.NEWLINE,
        TokenKind.EOF,
    ]


def test_decodes_string_escapes():
    tokens = tokenize('text "line\\nnext"')
    string = next(token for token in tokens if token.kind is TokenKind.STRING)
    assert string.value == "line\nnext"


def test_rejects_unclosed_string():
    with pytest.raises(LexError, match="Unterminated string"):
        tokenize('title "unfinished')



def test_unclosed_string_reports_exact_location_in_nested_multiline_source():
    source = 'PAGES\n    <page Home>\n        <text "unfinished\n'

    with pytest.raises(LexError, match="Unterminated string") as error:
        tokenize(source)

    assert error.value.line == 3
    assert error.value.column == 15


def test_rejects_indentation_jump():
    with pytest.raises(LexError, match="Unexpected indentation"):
        tokenize("page Home\n        title jump")



def test_tokenizer_rejects_source_over_resource_limit(monkeypatch):
    import cudl.lexer as lexer_module

    monkeypatch.setattr(lexer_module, "MAX_SOURCE_CHARACTERS", 4)
    with pytest.raises(LexError, match="Source exceeds"):
        tokenize("page Home")


def test_tokenizer_rejects_oversized_lines(monkeypatch):
    import cudl.lexer as lexer_module

    monkeypatch.setattr(lexer_module, "MAX_LINE_CHARACTERS", 4)
    with pytest.raises(LexError, match="Line exceeds"):
        tokenize("page Home")


def test_tokenizer_rejects_excessive_nesting(monkeypatch):
    import cudl.lexer as lexer_module

    monkeypatch.setattr(lexer_module, "MAX_NESTING_LEVEL", 1)
    with pytest.raises(LexError, match="Nesting exceeds"):
        tokenize("page Home\n    title Child\n        text TooDeep")


def test_tokenizer_stops_at_token_limit(monkeypatch):
    import cudl.lexer as lexer_module

    monkeypatch.setattr(lexer_module, "MAX_TOKENS", 4)
    with pytest.raises(LexError, match="Token count exceeds"):
        tokenize("one two three")


def test_preserves_double_hash_inside_quoted_string_before_trailing_comment():
    tokens = tokenize('text "keep ## inside" ## discard this\n')
    string = next(token for token in tokens if token.kind is TokenKind.STRING)
    assert string.value == "keep ## inside"
    assert not any(token.value == "discard" for token in tokens)

def test_tokenizer_preserves_apostrophes_in_unquoted_words_before_comments():
    tokens = tokenize("Don't panic ## discard this\n")
    identifiers = [token.value for token in tokens if token.kind is TokenKind.IDENTIFIER]

    assert identifiers == ["Don't", "panic"]
    assert not any(token.value == "discard" for token in tokens)


def test_tokenizer_recognizes_single_quoted_literals_at_token_boundaries():
    tokens = tokenize("text 'quoted value'")
    string = next(token for token in tokens if token.kind is TokenKind.STRING)

    assert string.value == "quoted value"


def test_tokenizer_recognizes_quoted_operands_after_expression_operators():
    source = """script
    #joined = #left+"x"
"""
    tokens = tokenize(source)
    string = next(token for token in tokens if token.kind is TokenKind.STRING)

    assert string.value == "x"
