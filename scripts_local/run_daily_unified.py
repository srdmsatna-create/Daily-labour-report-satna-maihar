"""One entry point: isolated refresh, validation, then one publication."""
# status-conflict-retry-v9-single-pass
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]

def acquire_daily_lock(path):
    """Hold a real OS lock; a stale lock file must never block tomorrow's run."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(path, 'a+b')
    handle.seek(0)
    if handle.read(1) != b'0':
        handle.seek(0)
        handle.write(b'0')
        handle.flush()
    handle.seek(0)
    try:
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (OSError, IOError):
        handle.close()
        raise SystemExit('Another daily update is running; no second copy started.')
    return handle

def release_daily_lock(handle):
    if handle is None:
        return
    try:
        handle.seek(0)
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    finally:
        handle.close()

def run(args, root=ROOT):
    subprocess.run(args, cwd=root, check=True)

def publish(stage):
    # A refresh can take hours; main may advance while sources are fetched.
    # Only the validated output set has been committed at this point. Fetchers
    # may leave screenshots/logs or failed-group scratch changes behind; those
    # must not block the isolated worktree's rebase or leak into publication.
    run(['git', 'reset', '--hard', 'HEAD'], stage)
    run(['git', 'clean', '-fd'], stage)
    for attempt in range(3):
        run(['git', 'fetch', 'origin', '+refs/heads/main:refs/remotes/origin/main'], stage)
        result = subprocess.run(['git', 'rebase', 'origin/main'], cwd=stage)
        if result.returncode:
            conflict = subprocess.run(
                ['git', 'diff', '--name-only', '--diff-filter=U'],
                cwd=stage, capture_output=True, text=True
            )
            paths = sorted(line.strip().replace('\\\\', '/') for line in conflict.stdout.splitlines() if line.strip())
            # This generated status file changes on every daily run. If that is
            # the only conflict, keep this run's status; never guess on report data.
            if paths == ['all-tabs-auto-status.json']:
                print('Resolving concurrent status-only conflict; keeping this run status.', flush=True)
                resolved = subprocess.run(
                    ['git', 'checkout', '--theirs', '--', 'all-tabs-auto-status.json'],
                    cwd=stage
                )
                if resolved.returncode == 0:
                    subprocess.run(['git', 'add', '--', 'all-tabs-auto-status.json'], cwd=stage, check=True)
                    # Git's rebase continuation invokes the editor for the replayed
                    # commit message. A shell no-op can leave that message empty on
                    # Windows, which makes Git reject the otherwise-resolved rebase.
                    editor = stage.parent / 'srdm_rebase_editor.py'
                    editor.write_text(
                        "from pathlib import Path\n"
                        "import sys\n"
                        "p = Path(sys.argv[1])\n"
                        "try: text = p.read_text(encoding='utf-8')\n"
                        "except OSError: text = ''\n"
                        "meaningful = [line for line in text.splitlines() if line.strip() and not line.lstrip().startswith('#')]\n"
                        "if not meaningful: p.write_text('Verified daily report groups\n', encoding='utf-8')\n",
                        encoding='utf-8'
                    )
                    env = os.environ.copy()
                    env['GIT_EDITOR'] = subprocess.list2cmdline([sys.executable, str(editor)])
                    continued = subprocess.run(['git', 'rebase', '--continue'], cwd=stage, env=env)
                    if continued.returncode == 0:
                        result = continued
                    else:
                        subprocess.run(['git', 'rebase', '--abort'], cwd=stage)
                        raise RuntimeError('Could not finish status-only rebase. Validated commit retained at ' + str(stage))
                else:
                    subprocess.run(['git', 'rebase', '--abort'], cwd=stage)
                    raise RuntimeError('Could not resolve status-only conflict. Validated commit retained at ' + str(stage))
            else:
                subprocess.run(['git', 'rebase', '--abort'], cwd=stage)
                raise RuntimeError(
                    'Remote report conflict in ' + (', '.join(paths) if paths else 'unknown files') +
                    '. No reports overwritten; validated commit retained at ' + str(stage)
                )
        result = subprocess.run(['git', 'push', 'origin', 'HEAD:main'], cwd=stage)
        if result.returncode == 0:
            return
        print('Publication failed; fetching latest main before retry ' + str(attempt + 1), flush=True)
    raise RuntimeError('Publication failed after 3 attempts. Validated commit retained at ' + str(stage))
def prevent_console_pause():
    # Quick Edit selection pauses a Windows console process until Esc.
    if os.name != 'nt':return
    try:
        import ctypes
        kernel = ctypes.windll.kernel32
        mode = ctypes.c_uint()
        handle = kernel.GetStdHandle(-10)
        if kernel.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel.SetConsoleMode(handle, (mode.value | 0x0080) & ~0x0040)
    except (AttributeError, OSError):pass

def published_successes(feeds, stage):
    """Resume only the verified portion of today's published partial refresh."""
    try:
        previous = json.loads((stage / 'all-tabs-auto-status.json').read_text(encoding='utf-8'))
        ist = ZoneInfo('Asia/Kolkata')
        checked = datetime.fromisoformat(previous['checkedAt']).astimezone(ist).date()
        if checked != datetime.now(ist).date() or previous.get('success') is not False:
            return {}
        reports = previous['reports']
        return {
            group: {**reports[group], 'resumed': True}
            for group, _, outputs in feeds.GROUPS
            if reports.get(group, {}).get('success') is True
            and reports[group].get('files') == outputs
            and all((stage / output).is_file() for output in outputs)
        }
    except (OSError, KeyError, ValueError, TypeError, AttributeError):
        return {}


def refresh_reports(feeds, stage, sleep=time.sleep, resume=False):
    """Run each pending group once.

    Individual fetchers already own their network retry policy. Re-running a
    whole group here duplicated those retries and could turn one portal outage
    into a multi-hour daily run. A later same-day run resumes only failed
    groups through published_successes().
    """
    states = published_successes(feeds, stage) if resume else {}
    if states:
        print(f'Resuming today’s published update: {len(states)} verified groups already live; fetching outstanding groups only.', flush=True)
    pending = [(g,c,f) for g,c,f in feeds.GROUPS if not states.get(g,{}).get('success')]
    for group, commands, files in pending:
        print(f'[{group}] single daily attempt (fetcher handles network retries)', flush=True)
        state = feeds.refresh_group(group, commands, files, root=stage)
        state['attempts'] = 1
        states[group] = state
        print(group + ': ' + ('VERIFIED' if state['success'] else 'FAILED; previous verified group retained'), flush=True)
    return states


def report_inventory(root=ROOT):
    """Check every registered updater before starting a long daily run."""
    spec = importlib.util.spec_from_file_location('inventory_feeds', root / 'scripts_local/update_all_tabs.py')
    feeds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(feeds)
    missing = []
    print('AUTOMATIC REPORT GROUPS: ' + str(len(feeds.GROUPS)), flush=True)
    for index, (group, commands, outputs) in enumerate(feeds.GROUPS, 1):
        print(str(index) + '. ' + group + ': ' + ', '.join(c[0] for c in commands), flush=True)
        missing.extend(c[0] for c in commands if not (root / c[0]).is_file())
    print('SOURCE FILE / SEPARATE UPDATER REQUIRED: SIPRI Planning Summary Excel import; '
          'R10.3 Work Demand; Phase-II After Geotag; AwaasPlus installments. '
          'These are not marked refreshed by this daily run.', flush=True)
    if missing:
        raise RuntimeError('Missing updater scripts: ' + ', '.join(sorted(set(missing))))
    return feeds

def print_report_summary(status):
    print('\\nREPORT-WISE RESULT', flush=True)
    for name, state in status['reports'].items():
        print(('OK: ' if state['success'] else 'FAILED / OLD DATA RETAINED: ') + name, flush=True)
        if not state['success']:
            tail = state.get('errorTail', '').strip().splitlines()
            cause = tail[-1] if tail and 'returned non-zero exit status' in state.get('message', '') else state.get('message', '')
            if cause:
                print('  Cause: ' + cause, flush=True)
    good = sum(bool(s['success']) for s in status['reports'].values())
    print(str(good) + '/' + str(len(status['reports'])) + ' automatic groups verified.', flush=True)

def main():
    prevent_console_pause()
    os.environ.setdefault('PMAY_FETCH_CACHE_DIR', str(ROOT / 'data' / 'pmayg-fetch-cache'))
    parser = argparse.ArgumentParser()
    parser.add_argument('--publish', action='store_true')
    parser.add_argument('--publish-verified', action='store_true', help='Publish only fully validated independent groups even when another group fails')
    parser.add_argument('--list-reports', action='store_true', help='List and verify all registered updater scripts without fetching data')
    args = parser.parse_args()
    if args.list_reports:
        report_inventory()
        return 0
    failure_root = Path(os.environ.get('SRDM_DAILY_REPO') or ROOT)
    lock = failure_root / '.unified-daily.lock'
    lock_handle = acquire_daily_lock(lock)
    stage = None
    cleanup = False
    try:
        run(['git', 'fetch', 'origin', '+refs/heads/main:refs/remotes/origin/main'])
        stage = Path(tempfile.mkdtemp(prefix='SRDM_DAILY_')) / 'report'
        run(['git', 'worktree', 'add', '--detach', '--no-checkout', str(stage), 'origin/main'])
        # An outer low-disk launcher may enable sparse checkout. Scope full
        # checkout to this disposable reporting worktree only, otherwise
        # scripts/ and data/ can be omitted and the inventory aborts before refresh.
        run(['git', 'sparse-checkout', 'set', '--no-cone', '/*'], stage)
        run(['git', 'checkout', '--force', '--detach', 'origin/main'], stage)
        print('Full report worktree ready (including scripts/, scripts_local/, data/).', flush=True)
        spec = importlib.util.spec_from_file_location('daily_feeds', stage / 'scripts_local/update_all_tabs.py')
        feeds = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(feeds)
        report_inventory(stage)
        states = refresh_reports(feeds, stage, resume=args.publish and args.publish_verified)
        status = {'checkedAt':datetime.now(timezone.utc).isoformat(), 'schedule':'08:00 Asia/Kolkata',
                  'reports':states, 'success':all(x['success'] for x in states.values())}
        print_report_summary(status)
        try:
            (failure_root / 'daily-all-reports-latest.json').write_text(
                json.dumps(status, ensure_ascii=False, indent=2), encoding='utf-8')
        except OSError as exc:
            print('WARNING: Could not save local current-run status: ' + str(exc), flush=True)
        (stage / 'all-tabs-auto-status.json').write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding='utf-8')
        # Failed groups remain atomic; optional publication includes successful groups only.
        if not status['success']:
            failure = failure_root / 'daily-update-last-failure.json'
            failure.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding='utf-8')
            bundle = failure_root / 'daily-update-diagnostics.zip'
            with zipfile.ZipFile(bundle, 'w', zipfile.ZIP_DEFLATED) as archive:
                archive.write(failure, failure.name)
                log = Path(os.environ.get('SRDM_DAILY_LOG') or failure_root / 'daily-all-reports.log')
                if log.is_file():archive.write(log, 'daily-all-reports.log')
                for folder in ('gp-emuster-debug','yuktdhara-received-debug','daily-run-logs'):
                    debug = stage / 'data' / folder
                    if debug.exists():
                        for item in sorted(debug.glob('*')):
                            if item.is_file():
                                archive.write(item, folder + '/' + item.name)
            print('Current-run diagnostics saved: ' + str(bundle), flush=True)
            if not args.publish_verified or not any(x['success'] for x in states.values()):
                raise RuntimeError('Full daily refresh incomplete. Live reports unchanged; diagnostics: ' + str(failure))
        eligible = list(dict.fromkeys(f for group, _, outputs in feeds.GROUPS if states[group]['success'] for f in outputs))
        files = [f for f in eligible + ['all-tabs-auto-status.json'] if (stage / f).exists()]
        if not args.publish:
            print('VERIFIED: publication disabled. Prepared files: ' + str(stage), flush=True)
            return 0
        run(['git', 'config', 'user.name', 'SRDM Daily Updater'], stage)
        run(['git', 'config', 'user.email', 'srdm-updater@users.noreply.github.com'], stage)
        run(['git', 'add', '--'] + files, stage)
        changed = subprocess.run(['git','diff','--cached','--quiet'], cwd=stage).returncode
        if changed == 1:
            run(['git','commit','-m','Verified daily report groups ' + status['checkedAt']], stage)
            publish(stage)
        elif changed != 0:
            raise RuntimeError('Cannot check prepared report changes')
        cleanup = True
        if not status['success']:
            failed = ', '.join(name for name, state in states.items() if not state['success'])
            print('PARTIAL: validated reports published. Pending reports: ' + failed + '; previous verified data retained.', flush=True)
            return 1
        print('SUCCESS: every report validated; one complete publication.', flush=True)
        return 0
    finally:
        release_daily_lock(lock_handle)
        if stage is not None and cleanup:
            # Only this run's disposable worktree: fetchers leave debug files
            # outside the committed output list. Cleanup cannot undo a push.
            try:
                run(['git','worktree','remove','--force',str(stage)])
                stage.parent.rmdir()
            except (OSError, subprocess.CalledProcessError) as exc:
                print('WARNING: Reports published successfully; temporary cleanup incomplete: ' + str(exc), flush=True)

if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print('FAILED: ' + str(exc), file=sys.stderr)
        sys.exit(1)
