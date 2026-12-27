import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == '/slow':
            time.sleep(2)
            return
        self.send_response(int(self.path[1:]))
        self.end_headers()
        self.wfile.write(b'<pre>^__^</pre>')


class Health(unittest.TestCase):
    def run_script(self, name, expected, *args):
        result = subprocess.run([sys.executable, str(ROOT / 'scripts' / (name + '_health.py')), *args],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def server(self, context=None):
        srv = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.addCleanup(srv.server_close)
        if context:
            srv.socket = context.wrap_socket(srv.socket, server_side=True)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        return ('https' if context else 'http') + '://127.0.0.1:' + str(srv.server_port)

    def test_http(self):
        url = self.server()
        self.assertIn('Passed 2/2', self.run_script('app', 0, url+'/200', '--contains', '^__^', '--count', '2', '--interval', '0'))
        for code in ('301', '404', '503'):
            self.assertIn('DOWN HTTP '+code, self.run_script('app', 1, url+'/'+code))
        self.run_script('app', 1, url+'/200', '--contains', 'absent')

    def test_timeout(self):
        self.assertIn('DOWN', self.run_script('app', 1, self.server()+'/slow', '--timeout', '1'))

    def test_tls(self):
        with tempfile.TemporaryDirectory() as d:
            key, crt = d+'/key', d+'/crt'
            subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
                            '-subj','/CN=localhost','-addext','subjectAltName=IP:127.0.0.1',
                            '-keyout',key,'-out',crt], check=True, stderr=subprocess.PIPE)
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(crt, key)
            url = self.server(ctx)+'/200'
            self.assertIn('UP HTTP 200', self.run_script('app', 0, url, '--ca', crt))
            self.assertIn('DOWN', self.run_script('app', 1, url))

    def test_system_alert(self):
        self.assertIn('ALERT', self.run_script('system', 1, '--processes', '0'))

    def test_invalid_inputs(self):
        self.run_script('system', 2, '--cpu', '101')
        self.run_script('app', 2, 'invalid')


if __name__ == '__main__':
    unittest.main()
