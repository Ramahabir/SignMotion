"""Exercise the real device page and controller against a simulated driver.
Python 3.10+ and Playwright. Run with the path to the state test executable.
"""
import argparse
import json
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

PAGE = (Path(__file__).parents[1] / 'SignMotion_R2' / 'Ui.h').read_text(encoding='utf-8')
PAGE = PAGE.split('R"SMUI(')[1].split(')SMUI"')[0].encode('utf-8')


class Bridge:
    def __init__(self, binary, mode):
        self.process = subprocess.Popen(
            [str(binary), mode], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, encoding='ascii')
        self.last = time.monotonic()
        self.lock = threading.Lock()

    def command(self, text):
        with self.lock:
            now = time.monotonic()
            self.process.stdin.write(f'{int((now - self.last) * 1000)} {text}\n')
            self.process.stdin.flush()
            self.last = now
            response = self.process.stdout.readline()
            json.loads(response)
            return response.encode('utf-8')

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=3)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == '/':
            self.respond('text/html', PAGE)
        elif self.path == '/status':
            self.respond('application/json', self.server.bridge.command(''))
        else:
            self.send_error(404)

    def do_POST(self):
        command = self.headers.get('X-SignMotion')
        if self.path != '/command' or not command:
            self.send_error(400)
            return
        self.respond('application/json', self.server.bridge.command(command))

    def respond(self, kind, data):
        self.send_response(200)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def run(browser, args, width, empty):
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        server.bridge = Bridge(args.binary, 'empty' if empty else 'ready')
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        errors = []
        page = browser.new_page(viewport={'width': width, 'height': 900})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(8000)
        try:
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            expect(page.locator('#link')).to_have_text('Off')
            assert page.evaluate('document.body.scrollWidth <= window.innerWidth')
            if empty:
                expect(page.locator('#teach')).to_be_visible()
                if args.capture:
                    page.screenshot(path=args.capture / f'teach-{width}.png', full_page=True)
                page.click('#ch6')
                page.click('#cal')
                expect(page.locator('#pulse')).to_have_text('1500 μs')
                page.click('[data-cmd="JOG -25"]')
                expect(page.locator('#pulse')).to_have_text('1475 μs')
                page.click('#start')
                expect(page.locator('#start')).to_contain_text('1475')
                for value in (1500, 1525):
                    page.click('[data-cmd="JOG 25"]')
                    expect(page.locator('#pulse')).to_have_text(f'{value} μs')
                page.click('#end')
                expect(page.locator('#end')).to_contain_text('1525')
                page.click('#save')
                expect(page.locator('#saved')).to_have_text('1 / 8 saved')
                page.click('#test')
                expect(page.locator('#link')).to_have_text('Test')
                page.click('[data-cmd="MOVE 100"]')
                expect(page.locator('#pulse')).to_have_text('1525 μs')
                page.click('#off')
                expect(page.locator('#link')).to_have_text('Off')
                page.click('#practiceTab')
                expect(page.locator('#arm')).to_be_disabled()
            else:
                expect(page.locator('#learn')).to_be_disabled()
                page.click('#arm')
                expect(page.locator('#link')).to_have_text('Armed')
                expect(page.locator('#hard')).to_be_disabled()
                page.fill('#word', 'HELLO')
                expect(page.locator('#play')).to_be_disabled()
                page.click('#learn')
                expect(page.locator('#stage')).to_have_text('Hold')
                expect(page.locator('#ask')).to_have_text('How did A feel?')
                if args.capture:
                    page.screenshot(path=args.capture / f'learn-{width}.png', full_page=True)
                expect(page.locator('#hard')).to_be_enabled(timeout=15000)
                page.click('#hard')
                expect(page.locator('#pace')).to_have_value('2')
                expect(page.locator('#stage')).to_have_text('Hold', timeout=15000)
                page.click('#rest')
                expect(page.locator('#stage')).to_have_text('Idle', timeout=15000)
                page.click('#easy')
                expect(page.locator('#levels span').first).to_have_class('l2')
                expect(page.locator('#stage')).to_have_text('Idle', timeout=15000)
                page.fill('#word', 'WOW')
                page.click('#play')
                expect(page.locator('#steps span')).to_have_count(3)
                page.click('#off')
                expect(page.locator('#link')).to_have_text('Off')
            assert not errors, errors
            print('PASS', width, 'calibration' if empty else 'practice')
        finally:
            page.close()
            server.shutdown()
            server.bridge.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('binary', type=Path)
    parser.add_argument('--capture', type=Path)
    parser.add_argument('--browser', type=Path)
    parser.add_argument('--part', type=int, choices=(0, 1), help='run half of the cases')
    opts = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=opts.browser)
        cases = [(1366, False), (390, True), (390, False), (1366, True)]
        for width, empty in cases[opts.part::2] if opts.part is not None else cases:
            run(browser, opts, width, empty)
        browser.close()
