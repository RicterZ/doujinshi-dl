# coding: utf-8
import csv
import json
import os
import tempfile
import unittest

from doujinshi_dl.core.plugin import GalleryMeta
from doujinshi_dl.core.utils.export import (
    title_tags_entry, write_titles_and_tags, export_titles_and_tags,
)


def make_meta(id_, name, tags):
    return GalleryMeta(id=str(id_), name=name, pretty_name=name, img_id='1',
                       ext=['jpg'], pages=1, info={'tags': tags})


class FakeParser:
    def __init__(self, metas, fail_after=None):
        self.metas = metas
        self.fail_after = fail_after
        self.fetched = []

    def fetch(self, gallery_id):
        if self.fail_after is not None and len(self.fetched) >= self.fail_after:
            raise KeyboardInterrupt
        self.fetched.append(gallery_id)
        return self.metas.get(gallery_id)


class TestTitleTagsEntry(unittest.TestCase):
    def test_splits_comma_separated_tags(self):
        entry = title_tags_entry(make_meta(1, 'Title', 'big breasts, sole female,  '))
        self.assertEqual(entry, {'id': 1, 'title': 'Title', 'tags': ['big breasts', 'sole female']})

    def test_accepts_tag_list_and_missing_tags(self):
        self.assertEqual(title_tags_entry(make_meta(2, 'T', ['a', 'b']))['tags'], ['a', 'b'])
        meta = make_meta(3, 'T', '')
        meta.info = {}
        self.assertEqual(title_tags_entry(meta)['tags'], [])


class TestWriteTitlesAndTags(unittest.TestCase):
    entries = [{'id': 1, 'title': 'タイトル', 'tags': ['a', 'b']},
               {'id': 2, 'title': 'Two', 'tags': []}]

    def test_json(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'out.json')
            write_titles_and_tags(self.entries, path)
            with open(path, encoding='utf-8') as f:
                self.assertEqual(json.load(f), self.entries)

    def test_csv(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'out.csv')
            write_titles_and_tags(self.entries, path)
            with open(path, 'rb') as f:
                self.assertTrue(f.read().startswith(b'\xef\xbb\xbfid,'), 'CSV needs a UTF-8 BOM for Excel')
            with open(path, encoding='utf-8-sig', newline='') as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows, [['id', 'title', 'tags'], ['1', 'タイトル', 'a, b'], ['2', 'Two', '']])

    def test_creates_missing_parent_dir(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'sub', 'out.json')
            write_titles_and_tags(self.entries, path)
            self.assertTrue(os.path.exists(path))


class TestExportTitlesAndTags(unittest.TestCase):
    def test_fetches_each_id_once_and_skips_failures(self):
        parser = FakeParser({'1': make_meta(1, 'One', 'x'), '3': make_meta(3, 'Three', 'y, z')})
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'out.json')
            entries = export_titles_and_tags(parser, [1, 2, 1, 3], path)
            self.assertEqual(parser.fetched, ['1', '2', '3'])
            self.assertEqual([e['id'] for e in entries], [1, 3])
            with open(path, encoding='utf-8') as f:
                self.assertEqual(json.load(f), entries)

    def test_writes_partial_results_when_interrupted(self):
        parser = FakeParser({'1': make_meta(1, 'One', 'x'), '2': make_meta(2, 'Two', 'y')}, fail_after=1)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'out.json')
            with self.assertRaises(KeyboardInterrupt):
                export_titles_and_tags(parser, [1, 2], path)
            with open(path, encoding='utf-8') as f:
                self.assertEqual(json.load(f), [{'id': 1, 'title': 'One', 'tags': ['x']}])


if __name__ == '__main__':
    unittest.main()
