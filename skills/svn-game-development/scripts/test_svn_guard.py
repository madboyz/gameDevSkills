#!/usr/bin/env python3
"""不依赖真实 SVN 的回归测试：使用模拟 XML 和真实临时文件。"""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import svn_guard as g


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.addCleanup(self.tmp.cleanup)
        self.status = '<status><target path="."/></status>'
        self.calls = []

    def write(self, rel, body):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding='utf-8')

    def fake_svn(self, cwd, *args):
        self.calls.append(args)
        self.assertEqual(cwd, self.root)
        self.assertIn(args[0], ('info', 'status', 'diff'))
        if args[0] == 'info':
            root = ET.Element('info'); e = ET.SubElement(root, 'entry')
            ET.SubElement(e, 'relative-url').text = '^/trunk'
            ET.SubElement(ET.SubElement(e, 'repository'), 'uuid').text = 'fixture'
            ET.SubElement(ET.SubElement(e, 'wc-info'), 'wcroot-abspath').text = str(self.root)
            return ET.tostring(root)
        if args[0] == 'status':
            return self.status.encode()
        return b'property diff fixture'

    def snap(self, *watches):
        with patch.object(g, 'svn', side_effect=self.fake_svn):
            return g.snapshot(self.root, watches)

    def status_of(self, path, attrs):
        self.status = f'<status><target path="."><entry path="{path}"><wc-status {attrs}/></entry></target></status>'

    def test_clean_and_scoped_edit(self):
        self.write('登录 @.xml', 'before')
        b = self.snap('登录 @.xml')
        self.write('登录 @.xml', 'after')
        self.status_of('登录 @.xml', 'item="modified" props="none"')
        result = g.compare(b, self.snap('登录 @.xml'))
        self.assertEqual([c['path'] for c in result['changed']], ['登录 @.xml'])
        self.assertFalse(result['preexisting_changes_touched'])
        self.assertFalse(result['unwatched_changes'])

    def test_dirty_same_status_and_meta(self):
        self.write('a.ts.meta', '{"uuid":"a"}')
        self.status_of('a.ts.meta', 'item="modified" props="none"')
        b = self.snap('a.ts.meta')
        self.write('a.ts.meta', '{"uuid":"b"}')
        result = g.compare(b, self.snap('a.ts.meta'))
        self.assertEqual(result['protected_changes'], ['a.ts.meta'])
        self.assertEqual(result['preexisting_changes_touched'], ['a.ts.meta'])

    def test_conflicts_locks_and_changelist(self):
        self.status = '<status><target path="."/><changelist name="work"><entry path="a"><wc-status item="conflicted" props="conflicted" tree-conflicted="true" wc-locked="true" switched="true"><lock/></wc-status></entry></changelist></status>'
        r = self.snap('a')
        self.assertIn('a', r['entries'])
        self.assertGreaterEqual(len(r['blockers']), 5)

    def test_property_change(self):
        self.write('a@.ts', 'x')
        self.status_of('a@.ts', 'item="normal" props="modified"')
        r = self.snap('a@.ts')
        self.assertIn('property_diff_sha256', r['entries']['a@.ts'])
        self.assertEqual(self.calls[-1][-1], 'a@.ts@')

    def test_untracked_directory_and_unwatched_changes(self):
        b = self.snap()
        self.write('new/file', 'x')
        self.status_of('new', 'item="unversioned" props="none"')
        a = self.snap()
        self.assertTrue(a['warnings'])
        self.assertEqual(g.compare(b, a)['unwatched_changes'], ['new'])

    def test_outside_and_invalid_watch(self):
        for path in ('../outside', '.svn/wc.db', str(self.root / 'a')):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.snap(path)
        self.status_of('../outside', 'item="modified" props="none"')
        with self.assertRaises(ValueError):
            self.snap()

    def test_symlink(self):
        self.write('target', 'x')
        try:
            (self.root / 'link').symlink_to(self.root / 'target')
        except (OSError, NotImplementedError):
            self.skipTest('环境不允许符号链接')
        self.assertEqual(self.snap('link')['watched']['link']['kind'], 'link')

    def test_compare_scope_and_watch(self):
        a = self.snap()
        with self.assertRaises(ValueError):
            g.compare(a, self.snap('file'))
        with self.assertRaises(ValueError):
            g.compare(a, {**a, 'repository_uuid': 'different'})

    def test_utf16_baseline(self):
        a = self.snap()
        p = self.root / 'snapshot.json'
        p.write_text(json.dumps(a), encoding='utf-16')
        self.assertEqual(g.load(p), a)

    def test_missing_file(self):
        self.status_of('a.meta', 'item="missing" props="none"')
        self.assertTrue(self.snap('a.meta')['blockers'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
