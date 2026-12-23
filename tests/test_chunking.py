from app.services.chunking import fixed_size_chunks, recursive_chunks


def test_fixed_size_chunks_respect_limit() -> None:
    chunks = fixed_size_chunks("abcdefghij", size=4, overlap=1)
    assert chunks == ["abcd", "defg", "ghij"]
    assert all(len(chunk) <= 4 for chunk in chunks)


def test_recursive_chunks_preserve_content() -> None:
    text = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph."
    chunks = recursive_chunks(text, size=25, overlap=3)
    assert chunks
    assert "First paragraph." in " ".join(chunks)
    assert "Second paragraph." in " ".join(chunks)
    assert "Third paragraph." in " ".join(chunks)
