"""Watch a run live on your own computer.

    py web/serve.py first          # then run Mortimer in a second terminal:
    py engine/mole.py --brain ollama --run first --ticks 48

Serves the repo folder at http://localhost:8000 and opens the viewer on runs/<name>/.
The page re-reads ledger.jsonl every 3 seconds, so each new tick shows up as it happens.
Stop with Ctrl+C.
"""
import functools
import http.server
import os
import sys
import webbrowser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
run = sys.argv[1] if len(sys.argv) > 1 else "demo"
port = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
url = f"http://localhost:{port}/web/?run={run}&poll=3"

handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
    print(f"Mortimer viewer: {url}  (Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
