#!/usr/bin/env python3
"""本地 SVN 状态快照与比较；只调用只读命令，只向 stdout 输出 JSON。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import stat
import sys
import xml.etree.ElementTree as ET

VERSION = 1
BLOCK_ITEMS = {'conflicted', 'missing', 'obstructed', 'incomplete', 'replaced', 'deleted', 'external'}
KNOWN_ITEMS = {'normal', 'none', 'unversioned', 'ignored', 'modified', 'added', 'merged'} | BLOCK_ITEMS
PROTECTED_EXT = {'.meta', '.prefab', '.scene', '.anim', '.fire', '.mtl', '.effect', '.png', '.jpg', '.jpeg', '.webp', '.psd', '.atlas', '.fnt', '.skel', '.fui', '.bin', '.mp3', '.wav', '.ogg', '.pvr', '.ktx', '.fbx', '.ttf', '.otf'}


def svn(cwd, *args):
    proc = subprocess.run(['svn', *args], cwd=str(cwd), stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=120, check=False)
    if proc.returncode:
        raise RuntimeError('SVN 命令失败: ' + proc.stderr.decode('utf-8', 'replace').strip())
    if proc.stderr.strip():
        raise RuntimeError('SVN 输出警告，无法保证检查完整: ' + proc.stderr.decode('utf-8', 'replace').strip())
    return proc.stdout


def relative(scope, value):
    # 不 resolve 文件本身，避免跟随符号链接。
    p = Path(value)
    p = Path(os.path.abspath(str(p if p.is_absolute() else scope / p)))
    try:
        rel = p.relative_to(scope)
    except ValueError:
        raise ValueError('路径超出任务根: ' + str(value))
    if any(part.lower() == '.svn' for part in rel.parts):
        raise ValueError('禁止访问 .svn')
    return rel.as_posix()


def is_link(path):
    if path.is_symlink():
        return True
    if os.name == "nt":
        try:
            return bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        except FileNotFoundError:
            return False
    return False


def fingerprint(scope, rel):
    p = scope / rel
    # 检查每个祖先，防止通过链接读取外部文件（不构成 OS 沙箱）。
    for part in [p, *p.parents]:
        if is_link(part):
            return {'kind': 'link'}
        if part == scope:
            break
    try:
        if not p.exists():
            return {'kind': 'absent'}
        if p.is_dir():
            return {'kind': 'directory'}
        if not p.is_file():
            return {'kind': 'special'}
        h = hashlib.sha256()
        before = p.stat()
        with p.open('rb') as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b''):
                h.update(chunk)
        after = p.stat()
        if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
            return {'kind': 'unstable'}
        return {'kind': 'file', 'sha256': h.hexdigest(), 'size': after.st_size}
    except OSError as e:
        return {'kind': 'error', 'detail': str(e)}


def issue(path, reason):
    return {'path': path, 'reason': reason}


def snapshot(path, watches):
    original = Path(path).expanduser().absolute()
    if any(is_link(p) for p in [original, *original.parents]):
        raise ValueError('任务根或祖先是符号链接/junction，请选择明确的真实路径')
    scope = original.resolve(strict=True)
    if not scope.is_dir() or any(p.lower() == '.svn' for p in scope.parts):
        raise ValueError('任务根必须是有效 SVN 目录，不得为 .svn')
    info = ET.fromstring(svn(scope, 'info', '--xml', '--non-interactive', '--', '.'))
    root = info.findtext('./entry/wc-info/wcroot-abspath')
    uuid = info.findtext('./entry/repository/uuid')
    relurl = info.findtext('./entry/relative-url')
    if not root or not uuid or not relurl:
        raise ValueError('无法确认工作副本根或仓库身份')
    wc = Path(root).resolve(strict=True)
    scope.relative_to(wc)
    watch = []
    for val in watches:
        p = Path(val)
        if p.is_absolute() or p.drive or '..' in p.parts or not p.parts:
            raise ValueError('watch 必须为任务根相对文件路径: ' + val)
        rel = relative(scope, val)
        if rel not in watch:
            watch.append(rel)
    entries, blockers, warnings, watched = {}, [], [], {}
    doc = ET.fromstring(svn(scope, 'status', '--xml', '--ignore-externals', '--non-interactive', '--', '.'))
    if doc.tag != 'status' or doc.find('target') is None:
        raise ValueError('非预期的 SVN status XML')
    # SVN XML 还可能在独立 changelist 元素中列出变更。
    for e in doc.findall('.//entry'):
        if 'path' not in e.attrib:
            raise ValueError('SVN 状态缺失路径')
        rel = relative(scope, e.attrib['path'])
        st = e.find('wc-status')
        if st is None:
            raise ValueError('SVN 状态缺失 wc-status')
        a = st.attrib
        item, props = a.get('item', 'unknown'), a.get('props', 'unknown')
        record = {k: a.get(k) for k in ('item', 'props', 'revision', 'copied', 'switched', 'tree-conflicted', 'wc-locked', 'file-external', 'moved-from', 'moved-to') if k in a}
        record['local_lock'] = st.find('lock') is not None
        fp = fingerprint(scope, rel)
        record['fingerprint'] = fp
        if item in BLOCK_ITEMS or item not in KNOWN_ITEMS or props not in {'none', 'normal', 'modified'}:
            blockers.append(issue(rel, 'item=' + item + ', props=' + props))
        for flag in ('tree-conflicted', 'wc-locked', 'switched', 'file-external'):
            if a.get(flag) == 'true':
                blockers.append(issue(rel, flag))
        if record['local_lock']:
            blockers.append(issue(rel, 'local repository lock; verify ownership/needs-lock'))
        if fp['kind'] in {'link', 'special', 'unstable', 'error'}:
            blockers.append(issue(rel, 'fingerprint:' + fp['kind']))
        if fp['kind'] == 'directory' and item in {'unversioned', 'ignored', 'added'}:
            warnings.append(issue(rel, '目录内容未递归指纹化，请显式 watch 目标文件'))
        if props == 'modified' and not any(a.get(k) == 'true' for k in ('switched', 'file-external', 'tree-conflicted', 'wc-locked')) and fp['kind'] not in {'link', 'special', 'error', 'unstable'} and item not in BLOCK_ITEMS:
            # 仅本路径属性，不读取整个子树。
            raw = svn(scope, 'diff', '--internal-diff', '--properties-only', '--depth', 'empty', '--non-interactive', '--', rel + '@')
            record['property_diff_sha256'] = hashlib.sha256(raw).hexdigest()
        entries[rel] = record
    for rel in sorted(watch):
        fp = fingerprint(scope, rel)
        watched[rel] = fp
        if fp['kind'] not in {'file', 'absent'}:
            blockers.append(issue(rel, 'watch 必须为普通文件或不存在的文件: ' + fp['kind']))
    return {'schema': VERSION, 'scope': str(scope), 'wc_root': str(wc), 'repository_uuid': uuid,
            'relative_url': relurl, 'entries': entries, 'watched': watched, 'blockers': blockers, 'warnings': warnings}


def protected(path):
    p = Path(path)
    return p.suffix.lower() in PROTECTED_EXT or p.name.lower() == 'package.xml' or any(
        x.lower() in {'library', 'temp', 'build', 'node_modules', 'local'} for x in p.parts)


def compare(before, after):
    for key in ('schema', 'scope', 'wc_root', 'repository_uuid', 'relative_url'):
        if before[key] != after[key]:
            raise ValueError('快照身份不同: ' + key)
    if before['schema'] != VERSION or set(before['watched']) != set(after['watched']):
        raise ValueError('快照版本或 watch 清单不一致')
    b, a = before['entries'], after['entries']
    bw, aw = before['watched'], after['watched']
    paths = sorted(set(b) | set(a) | set(bw) | set(aw))
    changed = []
    for p in paths:
        if b.get(p) != a.get(p) or bw.get(p) != aw.get(p):
            changed.append({'path': p, 'before_status': b.get(p), 'after_status': a.get(p),
                            'before_watch': bw.get(p), 'after_watch': aw.get(p)})
    changed_paths = [c['path'] for c in changed]
    result = {'schema': VERSION, 'scope': before['scope'], 'changed': changed,
              'preexisting_changes_touched': [p for p in changed_paths if p in b and (b[p].get('item') not in {'normal', 'none'} or b[p].get('props') not in {'normal', 'none'})],
              'protected_changes': [p for p in changed_paths if protected(p)],
              'unwatched_changes': [p for p in changed_paths if p not in bw],
              'before_blockers': before['blockers'], 'after_blockers': after['blockers'],
              'before_warnings': before['warnings'], 'after_warnings': after['warnings'],
              'note': '仅表示两次观察之间的变化，不能证明作者归属或全部资源引用安全。'}
    return result


def load(path):
    data = Path(path).read_bytes()
    return json.loads(data.decode('utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    snap = sub.add_parser('snapshot')
    snap.add_argument('--path', default='.')
    snap.add_argument('--watch', action='append', default=[])
    comp = sub.add_parser('compare')
    comp.add_argument('before'); comp.add_argument('after')
    args = parser.parse_args()
    try:
        if args.action == 'snapshot':
            result = snapshot(args.path, args.watch)
            review = result['blockers'] or result['warnings']
        else:
            result = compare(load(args.before), load(args.after))
            review = any(result[k] for k in ('preexisting_changes_touched', 'protected_changes', 'unwatched_changes', 'before_blockers', 'after_blockers', 'before_warnings', 'after_warnings'))
        # ASCII JSON 保证 Windows 旧终端输出不因中文路径编码失败。
        print(json.dumps(result, ensure_ascii=True, indent=2, sort_keys=True))
        return 2 if review else 0
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, ET.ParseError, subprocess.SubprocessError) as e:
        print('SVN guard: ' + str(e), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
