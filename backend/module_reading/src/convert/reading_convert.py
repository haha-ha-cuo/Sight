from moudles_common import iso

from ..model import ReadingRecord


def reading_to_vo(row: ReadingRecord) -> dict:
    return {
        "id": row.id,
        "title": row.title,
        "url": row.url,
        "source": row.source,
        "read_at": iso(row.read_at),
    }
