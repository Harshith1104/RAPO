"""Normal NSE pointer/keyboard controls; ephemeral local debugging port.

This workstation changes no provider credentials, headers, cookies, proxy or
browser identity. JSON stdin is an internal operator transport, not page code.
"""
import base64
import json
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit
from websockets.sync.client import connect
from paper_trading.b2_browser import Browser
from .core import OUT, now, digest, save


class Workstation(Browser):
    def __enter__(self):
        with socket.socket() as candidate:
            candidate.bind(('127.0.0.1', 0))
            port = candidate.getsockname()[1]
        self.profile = tempfile.TemporaryDirectory(prefix='rama-covariance-nse-')
        download = OUT / 'official_browser_final/downloads'
        download.mkdir(exist_ok=False)
        prefs = {'browser.download.folderList': 2, 'browser.download.dir': str(download),
                 'browser.download.useDownloadDir': True,
                 'browser.helperApps.neverAsk.saveToDisk': 'text/csv,application/csv,application/octet-stream,application/gzip,application/zip'}
        (Path(self.profile.name) / 'user.js').write_text(''.join(
            'user_pref(' + json.dumps(k) + ',' + json.dumps(v) + ');\n' for k, v in prefs.items()))
        self.log = (self.out / 'firefox.log').open('x')
        self.process = subprocess.Popen(['firefox', '--headless', '--no-remote', '--profile', self.profile.name,
                                        '--remote-debugging-port', str(port), 'about:blank'], stdout=self.log, stderr=self.log)
        for _ in range(100):
            try:
                self.ws = connect(f'ws://127.0.0.1:{port}/session', proxy=None, open_timeout=1, legacy=True)
                break
            except OSError:
                time.sleep(.1)
        self.capabilities = self.cmd('session.new', {'capabilities': {}})
        self.context = self.cmd('browsingContext.create', {'type': 'tab'})['context']
        self.viewport(1440, 1800)
        return self

    def screenshot(self, name):
        data = self.cmd('browsingContext.captureScreenshot', dict(context=self.context, origin='viewport'))['data']
        (self.out / name).write_bytes(base64.b64decode(data))


def main():
    folder = OUT / 'official_browser_final'
    folder.mkdir(exist_ok=False)
    journal = []
    try:
        with Workstation(folder) as browser:
            print('READY_NORMAL_NSE_WORKSTATION', flush=True)
            for line in sys.stdin:
                record = dict(observed_at=now())
                try:
                    request = json.loads(line)
                    op = request['op']
                    record['request'] = request
                    if op == 'navigate':
                        url = request['url']
                        if urlsplit(url).scheme != 'https' or urlsplit(url).hostname not in {'www.nseindia.com', 'nsearchives.nseindia.com'}:
                            raise ValueError('OFFICIAL_ORIGIN_ONLY')
                        browser.cmd('browsingContext.navigate', dict(context=browser.context, url=url, wait='complete'))
                        result = browser.js('document.title')
                    elif op == 'click':
                        browser.click(request['expression']); result = 'NORMAL_POINTER_CLICK'
                    elif op == 'press':
                        browser.press(request['keys']); result = 'NORMAL_KEYBOARD_INPUT'
                    elif op == 'read':
                        result = browser.js(request['expression'])
                    elif op == 'snapshot':
                        name = request['name']
                        if not __import__('re').fullmatch('[a-z0-9_-]+', name):
                            raise ValueError('INVALID_SNAPSHOT_NAME')
                        value = dict(observed_at=now(), url=browser.js('location.href'), title=browser.js('document.title'),
                                     body=browser.js('document.body.innerText'),
                                     visible_controls=json.loads(browser.js("JSON.stringify([...document.querySelectorAll('input,select')].filter(e=>e.getClientRects().length).map(e=>({html:e.outerHTML,value:e.value})))")))
                        save('official_browser_final/' + name + '.json', value)
                        browser.screenshot(name + '.png'); result = dict(snapshot=name)
                    elif op == 'files':
                        result = [dict(name=p.name, size=p.stat().st_size, sha256=digest(p))
                                  for p in (folder / 'downloads').iterdir() if p.is_file() and not p.name.endswith('.part')]
                    elif op == 'finish':
                        break
                    else:
                        raise ValueError('UNKNOWN_OPERATOR_ACTION')
                    record['status'] = 'OBSERVED'
                    print(json.dumps(dict(op=op, result=result)), flush=True)
                except (ValueError, KeyError, OSError, RuntimeError, TimeoutError) as error:
                    record['status'] = type(error).__name__
                    print(json.dumps(dict(error=type(error).__name__)), flush=True)
                journal.append(record)
    finally:
        save('official_browser_final/operator_journal.json', journal)


if __name__ == '__main__':
    main()
