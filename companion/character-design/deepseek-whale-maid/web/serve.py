"""Serve only the model, bundled viewport and its static dependencies on loopback."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit
import argparse

root = Path(__file__).resolve().parent
site = root / 'site'
reference = root.parent / 'v10'
routes = {
    '/': site / 'viewer.html', '/interactive': site / 'viewer.html',
    '/libs/ammo.wasm.js': root.parents[2] / 'frontend/public/libs/ammo.wasm.js',
    '/libs/ammo.wasm.wasm': root.parents[2] / 'frontend/public/libs/ammo.wasm.wasm',
    '/package.zip': root / '深蓝鲸女仆-PMX.zip',
    '/reference/front.jpg': reference / '上衣设定正面.jpg',
    '/reference/side.jpg': reference / '上衣设定侧面.jpg',
    '/assets/motions/idle-breathing.xkmotion': root.parents[2] / 'assets/motions/idle-breathing.xkmotion',
}

class Preview(SimpleHTTPRequestHandler):
    def translate_path(self, url):
        path = unquote(urlsplit(url).path)
        if path in routes:
            return str(routes[path])
        for prefix, directory in [('/assets/', site / 'assets'), ('/model/', root / 'model')]:
            if path.startswith(prefix):
                target = (directory / path[len(prefix):]).resolve()
                if target.is_relative_to(directory) and target.is_file():
                    return str(target)
        return str(site / '.missing')

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8775)
    server = ThreadingHTTPServer(('127.0.0.1', parser.parse_args().port), Preview)
    server.serve_forever()
