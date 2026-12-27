"""Check for academic-ppt releases before authoring. Python standard library only."""
import argparse
from contextlib import contextmanager
from datetime import date
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import ZipFile, BadZipFile


ROOT = Path(__file__).resolve().parents[1]
REPO = 'jinovium/academic-ppt'
ORIGIN = f'https://github.com/{REPO}.git'
MANIFEST = 'release.json'
MODES = ('notify', 'auto', 'pinned')
MAX_SIZE = 128 * 1024 * 1024
NO_GIT_ENV = ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR',
              'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES')


class Blocked(Exception):
    """Keep the existing installation intact."""


def require(condition, reason):
    if not condition:
        raise Blocked(reason)


def version(value):
    require(isinstance(value, str) and re.fullmatch(r'(0|[1-9]\d{0,7})(\.(0|[1-9]\d{0,7})){2}', value),
            '版本号应为三段数字')
    return tuple(map(int, value.split('.')))


def metadata(doc):
    require(isinstance(doc, dict) and isinstance(doc.get('files'), dict), '版本清单缺失')
    version(doc.get('version'))
    changes = doc.get('changes')
    require(isinstance(changes, list) and changes and all(
        isinstance(item, str) and item.isprintable() and 0 < len(item) <= 240 for item in changes),
        '缺少有效的更新说明')
    files = doc['files']
    require({'SKILL.md', 'scripts/check_skill.py', 'scripts/update_skill.py', 'scripts/academic_deck.py'} <= files.keys(),
            '清单缺少入口或检查脚本')
    seen = set()
    for name, sha in files.items():
        parts = name.split('/')
        require(all(x and not x.endswith(('.', ' ')) and x.casefold() != '.git'
                    and not re.fullmatch(r'(?i)(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?', x)
                    and not re.search(r'[\\:\x00-\x1f*?"<>|]', x) for x in parts)
                and name.casefold() not in seen and name.casefold() != MANIFEST
                and isinstance(sha, str) and re.fullmatch('[a-f0-9]{64}', sha),
                '清单含无效或重复路径或摘要')
        seen.add(name.casefold())
    return doc


def read_json(path):
    return json.loads(path.read_text('utf-8-sig'))


def write_json(path, data):
    text = json.dumps(data, indent=2, ensure_ascii=False) + '\n'
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        handle.write(text.encode('utf-8'))
    tmp = Path(handle.name)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def digest(path):
    data = path.read_bytes()
    if path.suffix in {'.md', '.json', '.yaml', '.py', '.mjs', '.ps1'} or path.name in (
            '.gitignore', '.gitattributes'):
        data = data.replace(b'\r\n', b'\n')
    return hashlib.sha256(data).hexdigest()


def local_file(root, name):
    path = root / name
    require(path.resolve() == path.absolute() and not path.is_symlink(), '检测到链接或重定向目录')
    return path


def check_local(root, release, incoming):
    require(read_json(local_file(root, MANIFEST)) == release, '检查期间版本清单发生变化')
    for name, expected in release['files'].items():
        path = local_file(root, name)
        require(path.is_file() and digest(path) == expected, f'本地修改或缺少 {name}，请先核对')
    for name in incoming['files'].keys() - release['files'].keys():
        require(not local_file(root, name).exists(), f'新文件与本地 {name} 同名，已保留本地文件')


def remote_manifest():
    with urlopen(f'https://raw.githubusercontent.com/{REPO}/main/{MANIFEST}', timeout=5) as response:
        return json.loads(response.read(256 * 1024))


def download_zip(path):
    with urlopen(f'https://codeload.github.com/{REPO}/zip/refs/heads/main', timeout=20) as src:
        with path.open('wb') as dest:
            while block := src.read(1024 * 1024):
                require(dest.tell() + len(block) <= MAX_SIZE, '下载包超出限制')
                dest.write(block)


def git(root, *args):
    require(not any(os.environ.get(key) for key in NO_GIT_ENV), '存在 Git 目录覆盖变量')
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='Never')
    cmd = ['git', '-c', 'core.hooksPath=' + os.devnull, '-c', 'submodule.recurse=false', *args]
    p = subprocess.run(cmd, cwd=root, capture_output=True, timeout=45, env=env)
    require(p.returncode == 0, f'Git {args[0]} 未完成，请检查网络、工作区与分支')
    return p.stdout.decode('utf-8').rstrip('\r\n')


def git_base(root):
    require(Path(git(root, 'rev-parse', '--show-toplevel')).resolve() == root
            and git(root, 'branch', '--show-current') == 'main', '需要独立的 main 分支')
    remote = git(root, 'remote', 'get-url', 'origin').removesuffix('/').removesuffix('.git')
    require(remote in (ORIGIN.removesuffix('.git'), f'git@github.com:{REPO}'), '非官方 origin，保留本地副本')
    require(git(root, 'ls-remote', '--get-url', ORIGIN) == ORIGIN, 'Git 下载地址被重写')
    require(not git(root, 'status', '--porcelain', '--untracked-files=normal'), '有本地修改或未跟踪文件')
    git_dir = Path(git(root, 'rev-parse', '--absolute-git-dir'))
    for flag in ('MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-apply', 'rebase-merge', 'BISECT_START'):
        require(not (git_dir/flag).exists(), 'Git 操作尚未完成')
    return git(root, 'rev-parse', 'HEAD')


def git_candidate(root, base, archive, release):
    git(root, 'fetch', '--no-tags', '--no-recurse-submodules', '--no-write-fetch-head',
        ORIGIN, 'refs/heads/main:refs/remotes/origin/main')
    target = git(root, 'rev-parse', 'refs/remotes/origin/main')
    require(base != target and git(root, 'merge-base', base, target) == base, '分支不能快进，保留本地版本')
    entries = git(root, 'ls-tree', '-rz', target).split('\0')
    require(all(row.startswith(('100644 blob ', '100755 blob ')) for row in entries if row),
            '暂不支持含符号链接或子模块的版本')
    require({row.split('\t', 1)[1] for row in entries if row} == {*release['files'], MANIFEST},
            'Git 目标文件与清单不一致')
    git(root, 'archive', '--format=zip', '--prefix=academic-ppt-main/', f'--output={archive}', target)
    return target


def unpack(archive, stage, release):
    # Never extract arbitrary ZIP paths. Only regular files in the published list are read.
    prefix = 'academic-ppt-main/'
    names = {*release['files'], MANIFEST}
    with ZipFile(archive) as z:
        files = [f for f in z.infolist() if not f.is_dir()]
        require(len(files) == len(names) and {f.filename for f in files} == {prefix+n for n in names}
                and sum(f.file_size for f in files) <= MAX_SIZE, '下载内容与版本清单不符')
        for name in names:
            dest = local_file(stage, name)
            dest.parent.mkdir(exist_ok=True, parents=True)
            with z.open(prefix + name) as src, dest.open('xb') as out:
                shutil.copyfileobj(src, out)
    check_local(stage, release, release)


def validate(stage):
    for args in (['scripts/check_skill.py'], ['scripts/academic_deck.py', 'plan', '--help'],
                 ['scripts/update_skill.py', '--help']):
        p = subprocess.run([sys.executable, '-B', '-X', 'utf8', *args],
                           env=dict(os.environ, ACADEMIC_PPT_OFFLINE='1'),
                           cwd=stage, timeout=60, capture_output=True)
        require(p.returncode == 0, f'新版未通过 {args[0]} 检查，请核对依赖或版本')


def replace_file(source, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=dest.parent)
    os.close(fd)
    temp = Path(name)
    try:
        shutil.copy2(source, temp)
        temp.replace(dest)
    finally:
        temp.unlink(missing_ok=True)


def install_copy(root, stage, old, new, state_dir):
    # Preserve private and ignored assets. Only the manifest's changed files are replaced.
    before, after = old['files'], new['files']
    names = sorted(n for n in before.keys() | after.keys() if before.get(n) != after.get(n)) + [MANIFEST]
    backup = Path(tempfile.mkdtemp(prefix='backup-', dir=state_dir))
    done = []
    try:
        for name in names:
            dest = local_file(root, name)
            if name == MANIFEST or name in before:
                replace_file(dest, backup/name)
                require((read_json(backup/name) == old if name == MANIFEST else digest(backup/name) == before[name]),
                        '安装时本地文件发生变化')
            else:
                require(not dest.exists(), '安装时出现同名本地文件')
            if name == MANIFEST or name in after:
                replace_file(stage/name, dest)
            else:
                dest.unlink()
            done.append(name)
        check_local(root, new, new)
    except BaseException:
        try:
            for name in reversed(done):
                path = local_file(root, name)
                if name == MANIFEST or name in after:
                    require((read_json(path) == new if name == MANIFEST else digest(path) == after[name]),
                            '回退时文件已被修改')
                else:
                    require(not path.exists(), '回退时发现同名文件')
                if (backup/name).exists():
                    replace_file(backup/name, path)
                else:
                    path.unlink()
        except Exception as error:
            raise Blocked(f'自动恢复未完成，保留备份 {backup}，请人工核对') from error
        shutil.rmtree(backup, ignore_errors=True)
        raise
    shutil.rmtree(backup, ignore_errors=True)


def install(root, state_dir, old, new):
    check_local(root, old, new)
    base = git_base(root) if (root/'.git').exists() else None
    with tempfile.TemporaryDirectory() as tmp:
        archive, stage = Path(tmp)/'candidate.zip', Path(tmp).resolve()/'candidate'
        if base:
            target = git_candidate(root, base, archive, new)
        else:
            download_zip(archive)
        unpack(archive, stage, new)
        validate(stage)
        check_local(stage, new, new)
        check_local(root, old, new)
        if base:
            require(git_base(root) == base, '检查期间 Git 分支发生变化')
            git(root, 'merge', '--ff-only', '--no-overwrite-ignore', target)
        else:
            install_copy(root, stage, old, new, state_dir)


def state_folder(root):
    key = hashlib.sha256(os.path.normcase(str(root.resolve())).encode()).hexdigest()[:20]
    return Path.home()/'.academic-ppt'/key


@contextmanager
def exclusive(folder):
    folder.mkdir(parents=True, exist_ok=True)
    # The OS releases this lock even if the checking process is terminated.
    with (folder/'update.lock').open('a+b') as handle:
        try:
            if os.name == 'nt':
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise BlockingIOError('another update is running') from exc
        yield


def run(root, state_dir, action='run', mode=None):
    root = root.resolve()
    config = state_dir/'update.json'
    try:
        if action == 'status':
            saved = read_json(config) if config.is_file() else {}
            require(isinstance(saved, dict) and saved.get('mode','notify') in MODES, '请重新设置更新模式')
            return dict(status='status', mode=saved.get('mode','notify'), last=saved.get('last'),
                        version=metadata(read_json(root/MANIFEST))['version'],
                        install='git' if (root/'.git').exists() else 'copy', config=str(config))
        with exclusive(state_dir):
            if action == 'mode':
                require(mode in MODES, '请选择 notify、auto 或 pinned')
                setting = dict(mode=mode)
                if config.is_file():
                    try:
                        previous = read_json(config)
                        if isinstance(previous, dict) and isinstance(previous.get('last'), str):
                            setting['last'] = previous['last']
                    except ValueError:
                        pass  # Explicit configuration also recovers an unreadable preferences file.
                write_json(config, setting)
                return dict(status='configured', mode=mode)
            require(action in ('run', 'check', 'apply'), '未知操作')
            saved = read_json(config) if config.is_file() else {}
            require(isinstance(saved, dict) and saved.get('mode', 'notify') in MODES, '请重新设置更新模式')
            policy = saved.get('mode', 'notify')
            if policy == 'pinned':
                return dict(status='pinned')
            if os.environ.get('ACADEMIC_PPT_OFFLINE') == '1':
                return dict(status='offline', reason='已设置离线运行')
            today = date.today().isoformat()
            if action == 'run':
                if saved.get('last') == today:
                    return dict(status='cached')
                # Cache attempts, including failed checks, so offline use does not keep retrying.
                write_json(config, dict(mode=policy, last=today))
            old = metadata(read_json(root/MANIFEST))
            new = metadata(remote_manifest())
            info = dict(version=old['version'], latest=new['version'])
            if version(new['version']) <= version(old['version']):
                require(old['version'] != new['version'] or old == new, '同版本清单不一致，请核对本地版本')
                return dict(status='current', **info)
            info['changes'] = new['changes']
            if action == 'apply' or (action == 'run' and policy == 'auto'):
                install(root, state_dir, old, new)
                return dict(status='updated', **info)
            return dict(status='available', **info)
    except BlockingIOError:
        return dict(status='busy', reason='另一更新正在运行')
    except (URLError, HTTPException, TimeoutError, ConnectionError, subprocess.TimeoutExpired) as error:
        return dict(status='offline', reason=f'连接或检查未完成（{type(error).__name__}）')
    except Blocked as error:
        return dict(status='blocked', reason=str(error))
    except (OSError, ValueError, BadZipFile, KeyError, TypeError, AttributeError, RuntimeError, EOFError) as error:
        return dict(status='error', reason=f'请核对版本文件、权限或安装环境（{type(error).__name__}）')


def prepare_release(root, number, changes):
    """Package the Git index, never include workstation-only inputs or ignored material."""
    require((root/'.git').exists(), '请在技能仓库中执行')
    if (root/MANIFEST).exists() and git(root, 'ls-tree', '--name-only', 'HEAD', MANIFEST):
        previous = metadata(json.loads(git(root, 'show', 'HEAD:'+MANIFEST)))
        require(version(number) > version(previous['version']), '发布时请递增版本号')
    paths = git(root, 'ls-files', '-z').rstrip('\0').split('\0')
    require(not git(root, 'diff', '--name-only', '--', '.', ':(exclude)release.json'),
            '请先审阅并暂存本次要发布的修改')
    files = {p: digest(local_file(root, p)) for p in paths if p != MANIFEST}
    doc = metadata(dict(version=number, changes=changes, files=files))
    write_json(root/MANIFEST, doc)
    return dict(status='prepared', version=number, files=len(files))


def daily():
    """This hook never writes to stdout, which belongs to the plan command."""
    try:
        result = run(ROOT, state_folder(ROOT))
    except Exception as error:
        # A damaged cache or failed transport must not prevent local authoring.
        print(f'academic-ppt 更新检查未完成（{type(error).__name__}）', file=sys.stderr)
        return False
    status = result['status']
    if status in ('updated', 'available'):
        label = '已更新' if status == 'updated' else '有新版'
        print(f"academic-ppt {label}  {result['version']} → {result['latest']}", file=sys.stderr)
        if status == 'available':
            print('可运行 python -B scripts/update_skill.py apply 更新', file=sys.stderr)
    elif status in ('blocked', 'error', 'busy'):
        print('academic-ppt  ' + result['reason'], file=sys.stderr)
    return status == 'updated'


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmds = cli.add_subparsers(dest='action', required=True)
    for action, desc in [('run','按当天的更新策略运行'),('check','只检查新版'),
                         ('apply','检查并安装新版'),('status','查看本地状态')]:
        cmds.add_parser(action, help=desc)
    cmds.add_parser('mode', help='设置本副本的更新模式').add_argument('mode', choices=MODES)
    publish = cmds.add_parser('release', help='维护者根据已暂存文件生成发布清单')
    publish.add_argument('version')
    publish.add_argument('changes', nargs='+')
    args = cli.parse_args()
    if args.action == 'release':
        try:
            result = prepare_release(ROOT, args.version, args.changes)
        except (Blocked, OSError, ValueError) as exc:
            cli.error(str(exc))
    else:
        result = run(ROOT, state_folder(ROOT), args.action, getattr(args, 'mode', None))
    print(json.dumps(result, ensure_ascii=False))
    if args.action != 'run' and result['status'] in ('busy','blocked','error','offline','pinned'):
        sys.exit(1)


if __name__ == '__main__':
    main()
