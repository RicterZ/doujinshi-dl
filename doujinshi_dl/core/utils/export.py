# coding: utf-8
"""Export only the title and tags of galleries, without downloading any images."""
import csv
import json
import os
import time

from doujinshi_dl.core.logger import logger


def title_tags_entry(meta) -> dict:
    """Reduce a GalleryMeta to ``{'id', 'title', 'tags'}``."""
    tags = meta.info.get('tags') or []
    if isinstance(tags, str):
        tags = tags.split(',')
    tags = [t.strip() for t in tags if t and t.strip()]

    try:
        id_ = int(meta.id)
    except (TypeError, ValueError):
        id_ = meta.id

    return {'id': id_, 'title': meta.name or meta.pretty_name, 'tags': tags}


def write_titles_and_tags(entries, path) -> None:
    """Write entries to ``path`` as CSV if it ends with ``.csv``, otherwise as JSON."""
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    if path.lower().endswith('.csv'):
        # The BOM makes Excel read the file as UTF-8 instead of garbling non-ASCII titles.
        with open(path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['id', 'title', 'tags'])
            for e in entries:
                writer.writerow([e['id'], e['title'], ', '.join(e['tags'])])
    else:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)


def export_titles_and_tags(parser, ids, path, delay=0) -> list:
    """Fetch metadata for each id and write its title and tags to ``path``.

    Only gallery metadata is requested; no images are downloaded. Whatever
    was collected is still written if the run is interrupted part-way.
    """
    ids = list(dict.fromkeys(str(i) for i in ids))
    entries = []
    try:
        for n, gallery_id in enumerate(ids, 1):
            if n > 1 and delay:
                time.sleep(delay)
            meta = parser.fetch(gallery_id)
            if not meta:
                logger.warning(f'Skip doujinshi {gallery_id}: failed to fetch metadata')
                continue
            entries.append(title_tags_entry(meta))
    finally:
        write_titles_and_tags(entries, path)
        logger.log(16, f'Titles and tags of {len(entries)}/{len(ids)} doujinshis written to "{path}"')
    return entries
