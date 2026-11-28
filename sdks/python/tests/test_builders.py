import pytest

from pressjet import document, image, page, page_number, text, view


def test_unset_properties_are_omitted() -> None:
    assert dict(view()) == {"type": "view", "properties": {}, "children": []}
    assert dict(page()) == {"type": "page", "properties": {}, "children": []}
    assert dict(document()) == {"type": "document", "properties": {}, "children": []}


def test_none_and_false_children_are_dropped_and_sequences_flattened() -> None:
    items = ["a", "b"]
    node = view(
        None,
        False,
        [text(item) for item in items],
        (text("c"), [None, text("d")]),
    )
    assert [child["children"] for child in node["children"]] == [["a"], ["b"], ["c"], ["d"]]


def test_numbers_in_text_become_strings() -> None:
    assert text("Total: ", 3, " ", 1.5, " ", 2.0)["children"] == [
        "Total: ",
        "3",
        " ",
        "1.5",
        " ",
        "2",
    ]


def test_true_is_refused_as_a_child() -> None:
    with pytest.raises(TypeError, match="True"):
        text(True)


def test_strings_outside_text_are_refused() -> None:
    with pytest.raises(TypeError, match="view holds"):
        view("loose text")


def test_image_passes_strings_through_and_encodes_bytes() -> None:
    assert image("data:image/png;base64,AAAA")["properties"] == {
        "src": "data:image/png;base64,AAAA"
    }
    assert image(b"\x00\x01\x02\x03")["properties"]["src"] == "AAECAw=="
    assert image(bytearray(b"\xff"), wrap=False)["properties"] == {"src": "/w==", "wrap": False}


def test_view_can_keep_a_section_together() -> None:
    assert view(keep_together=True)["properties"] == {"keepTogether": True}


def test_break_is_the_schema_key() -> None:
    assert text("x", break_=True)["properties"] == {"break": True}


def test_page_number_defaults() -> None:
    assert page_number() == {
        "type": "text",
        "properties": {"fixed": True, "pageNumberText": "{pageNumber} / {totalPages}"},
        "children": [],
    }
    assert page_number(fixed=False)["properties"]["fixed"] is False


def test_document_holds_pages_only() -> None:
    with pytest.raises(TypeError, match="document holds page"):
        document(view())  # type: ignore[arg-type]
