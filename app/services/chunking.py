def fixed_size_chunks(text: str, size: int, overlap: int) -> list[str]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if overlap >= size:
        raise ValueError("chunk overlap must be smaller than chunk size")
    chunks: list[str] = []
    step = size - overlap
    start = 0
    while start < len(cleaned):
        chunk = cleaned[start : start + size].strip()
        if chunk:
            chunks.append(chunk)
        if start + size >= len(cleaned):
            break
        start += step
    return chunks


def recursive_chunks(text: str, size: int, overlap: int) -> list[str]:
    """Split on paragraph/sentence/word boundaries, then apply overlap."""
    if overlap >= size:
        raise ValueError("chunk overlap must be smaller than chunk size")
    separators = ["\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " "]
    segments = [text.strip()]
    for separator in separators:
        next_segments: list[str] = []
        for segment in segments:
            if len(segment) <= size:
                next_segments.append(segment)
            else:
                next_segments.extend(part.strip() for part in segment.split(separator) if part.strip())
        segments = next_segments
    chunks: list[str] = []
    current = ""
    for segment in segments:
        candidate = f"{current}\n{segment}".strip() if current else segment
        if len(candidate) <= size:
            current = candidate
            continue
        if current:
            chunks.append(current)
        tail = current[-overlap:] if overlap and current else ""
        current = f"{tail} {segment}".strip()
        while len(current) > size:
            chunks.append(current[:size].strip())
            current = current[size - overlap :].strip() if overlap else current[size:]
    if current:
        chunks.append(current)
    return [chunk for chunk in chunks if chunk]


def split_text(text: str, strategy: str) -> list[str]:
    from app.core.config import get_settings

    settings = get_settings()
    if strategy == "fixed_size":
        return fixed_size_chunks(text, settings.chunk_size, settings.chunk_overlap)
    if strategy == "recursive":
        return recursive_chunks(text, settings.chunk_size, settings.chunk_overlap)
    raise ValueError(f"Unsupported chunking strategy: {strategy}")
