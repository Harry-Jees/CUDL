from cudl import Severity, parse


def test_parses_nested_page_structure_without_text_quotes():
    result = parse(
        "page Home\n"
        "    header\n"
        "        title Hello CUDL\n"
        "    content\n"
        "        text Welcome\n"
    )

    assert not result.has_errors
    page = result.document.nodes[0]
    assert (page.kind, page.value) == ("page", "Home")
    assert [node.kind for node in page.children] == ["header", "content"]
    assert page.children[0].children[0].value == "Hello CUDL"


def test_preserves_hash_variables_and_at_functions():
    result = parse(
        "script\n"
        "    #name = Harry\n"
        "    @greet #person\n"
        "        print Hello #person\n"
        "    @greet #name\n"
    )

    assert not result.has_errors
    script = result.document.nodes[0]
    assert script.children[0].kind == "variable"
    assert script.children[0].value == "#name = Harry"
    function = script.children[1]
    assert (function.kind, function.value) == ("@greet", "#person")
    assert script.children[2].kind == "@greet"
    assert script.children[2].value == "#name"
    assert not script.children[2].children


def test_parses_indentation_scoped_layout_and_custom_component_tags():
    result = parse(
        "KIT\n"
        "    component WelcomeCard\n"
        "        property heading\n"
        "        <column>\n"
        "            <title heading>\n"
        "PAGES\n"
        "    <page Home>\n"
        "        <WelcomeCard>\n"
        "            heading = Welcome to CUDL\n"
    )

    assert not result.has_errors
    kit, pages = result.document.nodes
    component = kit.children[0]
    assert (component.kind, component.value) == ("component", "WelcomeCard")
    assert component.children[1].kind == "column"
    assert component.children[1].children[0].value == "heading"
    page = pages.children[0]
    assert (page.kind, page.value) == ("page", "Home")
    assert page.children[0].kind == "welcomecard"
    assert page.children[0].children[0].value == "= Welcome to CUDL"


def test_rejects_explicit_closing_layout_tags():
    result = parse("PAGES\n    <page Home>\n    </page>\n")
    assert result.has_errors
    assert result.diagnostics[0].code == "CUDL1009"


def test_reports_non_four_space_indentation():
    result = parse("page Home\n  title Bad indent\n")
    assert result.has_errors
    assert result.diagnostics[0].code == "CUDL1002"
    assert result.diagnostics[0].severity is Severity.ERROR


def test_reports_tabs_in_indentation():
    result = parse("page Home\n\ttitle Bad indent\n")
    assert result.has_errors
    assert result.diagnostics[0].code == "CUDL1001"


def test_ignores_double_hash_comments_but_keeps_hash_variables():
    result = parse("## comment\n\n#name = Harry\npage Home ## inline comment\n")
    assert not result.has_errors
    assert len(result.document.nodes) == 2
    assert result.document.nodes[0].kind == "variable"


def test_inline_comments_are_removed_without_changing_quoted_hashes():
    result = parse('page Home ## comment\n    title "Keep ## inside text"\n')
    assert not result.has_errors
    page = result.document.nodes[0]
    assert page.value == "Home"
    assert page.children[0].value == '"Keep ## inside text"'

def test_unquoted_apostrophes_preserve_inline_comments_and_tag_validation():
    valid = parse("PAGES\n    <text Don't panic> ## note\n")
    assert not valid.has_errors
    assert valid.document.nodes[0].children[0].value == "Don't panic"

    invalid = parse("PAGES\n    <text Don't value=red>\n")
    assert invalid.has_errors
    assert invalid.diagnostics[0].code == "CUDL1009"



def test_rejects_invalid_hash_variable_statements():
    for source in ("# = value\n", "#9name = value\n", "#name\n", "#name =\n"):
        result = parse(source)
        assert result.has_errors
        assert result.diagnostics[0].code == "CUDL1004"



def test_parser_rejects_source_over_resource_limit(monkeypatch):
    import cudl.parser as parser_module

    monkeypatch.setattr(parser_module, "MAX_SOURCE_CHARACTERS", 4)
    result = parse("page Home")

    assert result.has_errors
    assert result.diagnostics[0].code == "CUDL1005"
    assert result.document.nodes == []


def test_parser_rejects_oversized_lines(monkeypatch):
    import cudl.parser as parser_module

    monkeypatch.setattr(parser_module, "MAX_LINE_CHARACTERS", 8)
    result = parse("page TooLong")

    assert result.has_errors
    assert result.diagnostics[0].code == "CUDL1006"


def test_parser_rejects_excessive_nesting(monkeypatch):
    import cudl.parser as parser_module

    monkeypatch.setattr(parser_module, "MAX_NESTING_LEVEL", 1)
    result = parse("page Home\n    title Child\n        text TooDeep")

    assert result.has_errors
    assert any(item.code == "CUDL1007" for item in result.diagnostics)


def test_parser_stops_after_node_limit(monkeypatch):
    import cudl.parser as parser_module

    monkeypatch.setattr(parser_module, "MAX_NODES", 2)
    result = parse("first\nsecond\nthird")

    assert result.has_errors
    assert len(result.document.nodes) == 2
    assert result.diagnostics[-1].code == "CUDL1008"



def test_diagnostic_includes_source_span_and_line_context():
    result = parse("page Home\n  title Bad indent\n", source="sample.cudl")
    diagnostic = result.diagnostics[0]

    payload = diagnostic.to_dict()
    assert payload["source"] == "sample.cudl"
    assert payload["line"] == 2
    assert payload["column"] == 1
    assert payload["end_column"] == 3
    assert payload["line_text"] == "  title Bad indent"
    assert "sample.cudl:2:1: error CUDL1002" in diagnostic.format()
    assert "^^" in diagnostic.format()
    assert "help:" in diagnostic.format()


def test_diagnostic_span_points_at_invalid_hash_statement():
    result = parse("#name\n", source="variables.cudl")
    diagnostic = result.diagnostics[0]
    assert diagnostic.code == "CUDL1004"
    assert diagnostic.column == 1
    assert diagnostic.end_column == len("#name") + 1
    assert diagnostic.line_text == "#name"


def test_rejects_inline_tag_attributes_but_allows_quoted_equals_text():
    invalid = parse("PAGES\n    <button Start color=red>\n", source="button.cudl")
    diagnostic = invalid.diagnostics[0]
    assert diagnostic.code == "CUDL1009"
    assert diagnostic.source == "button.cudl"
    assert diagnostic.line == 2
    assert diagnostic.column == 5

    valid = parse('PAGES\n    <title "A = B">\n')
    assert not valid.has_errors
    assert valid.document.nodes[0].children[0].value == '"A = B"'



def test_nested_tag_diagnostic_span_tracks_indentation_and_source_line():
    raw_line = "        <button Start color=red> ## trailing note"
    statement = "<button Start color=red>"
    result = parse(
        "PAGES\n"
        "    <page Home>\n"
        f"{raw_line}\n",
        source="nested.cudl",
    )

    diagnostic = result.diagnostics[0]
    assert diagnostic.code == "CUDL1009"
    assert diagnostic.source == "nested.cudl"
    assert diagnostic.line == 3
    assert diagnostic.column == 9
    assert diagnostic.end_column == 9 + len(statement)
    assert diagnostic.line_text == raw_line
    rendered = diagnostic.format()
    assert "nested.cudl:3:9: error CUDL1009" in rendered
    assert "^" * len(statement) in rendered



def test_rejects_malformed_function_names_and_missing_argument_separator():
    for statement in ("@", "@9start", "@start!", "@start#person"):
        result = parse(f"SCRIPTS\n    {statement}\n", source="functions.cudl")
        diagnostic = result.diagnostics[0]
        assert diagnostic.code == "CUDL1010"
        assert diagnostic.source == "functions.cudl"
        assert diagnostic.line == 2
        assert diagnostic.column == 5


def test_accepts_function_without_arguments_and_with_whitespace_separated_arguments():
    result = parse("SCRIPTS\n    @start\n    @greet #person\n")
    assert not result.has_errors
    assert [node.kind for node in result.document.nodes[0].children] == ["@start", "@greet"]
    assert result.document.nodes[0].children[1].value == "#person"


def test_malformed_function_diagnostic_is_stable():
    first = parse("SCRIPTS\n    @bad!\n", source="stable.cudl").diagnostics[0].to_dict()
    second = parse("SCRIPTS\n    @bad!\n", source="stable.cudl").diagnostics[0].to_dict()
    assert first == second



def test_parser_reports_unterminated_quoted_values_with_source_span():
    result = parse('PAGES\n    <title "unfinished>\n', source="quotes.cudl")
    diagnostic = result.diagnostics[0]

    assert diagnostic.code == "CUDL1011"
    assert diagnostic.source == "quotes.cudl"
    assert diagnostic.line == 2
    assert diagnostic.column == 12
    assert diagnostic.end_column == 13
    assert diagnostic.line_text == '    <title "unfinished>'


def test_parser_accepts_escaped_quotes_and_apostrophes_in_unquoted_text():
    quoted = parse("""PAGES
    <title "say \\"hello\\"">
""")
    unquoted = parse("""PAGES
    <text Don't panic>
""")

    assert not quoted.has_errors
    assert not unquoted.has_errors


def test_parser_reports_unterminated_assignment_string_before_comment():
    result = parse('SCRIPTS\n    #message = "unfinished ## still in literal\n', source="script.cudl")

    assert result.has_errors
    assert result.diagnostics[0].code == "CUDL1011"
    assert result.diagnostics[0].line == 2
    assert result.diagnostics[0].column == 16


def test_parser_recognizes_quoted_operands_after_expression_operators():
    result = parse("""SCRIPTS
    #joined = #left+"x##y" ## trailing note
""")

    assert not result.has_errors
    assert result.document.nodes[0].children[0].value == '#joined = #left+"x##y"'

    unfinished = parse(
        """SCRIPTS
    #joined = #left+"unfinished
""",
        source="operator-quotes.cudl",
    )
    diagnostic = unfinished.diagnostics[0]
    assert diagnostic.code == "CUDL1011"
    assert diagnostic.source == "operator-quotes.cudl"
    assert diagnostic.line == 2
    assert diagnostic.column == 21
