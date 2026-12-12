"""Exercise the offline AstroLover fixture matrix in Firefox ESR at 100% zoom."""

import base64
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from werkzeug.serving import make_server, WSGIRequestHandler
import simulate as sim
from simulate import app

headed = '--headed' in sys.argv
captures = Path('/tmp/astrolover-responsive-' + ('fenetre' if headed else 'viewport'))
captures.mkdir(exist_ok=True)
sim.capture_requests = True

class Quiet(WSGIRequestHandler):
    def log_request(self, *args): pass

server = make_server('127.0.0.1', 0, app, threaded=True, request_handler=Quiet)
threading.Thread(target=server.serve_forever, daemon=True).start()
origin = f'http://127.0.0.1:{server.server_port}'
with tempfile.TemporaryDirectory(prefix='astro-ff-') as profile:
    with socket.socket() as port_socket:
        port_socket.bind(('127.0.0.1',0))
        port=port_socket.getsockname()[1]
    prefs=dict()
    prefs.update({
        'marionette.port': port, 'network.proxy.type': 1,
        'network.proxy.http': '127.0.0.1', 'network.proxy.http_port': 1,
        'network.proxy.ssl': '127.0.0.1', 'network.proxy.ssl_port': 1,
        'network.proxy.no_proxies_on': 'localhost, 127.0.0.1',
        'network.trr.mode': 5, 'network.dns.disablePrefetch': True, 'network.prefetch-next': False,
        'network.captive-portal-service.enabled': False, 'network.connectivity-service.enabled':False,
        'layout.css.devPixelsPerPx':'1.0', 'browser.startup.page':0, 'sidebar.revamp':False,'sidebar.verticalTabs':False,'browser.toolbars.bookmarks.visibility':'never',
    })
    Path(profile,'user.js').write_text('\n'.join(f'user_pref({json.dumps(k)}, {json.dumps(v)});' for k,v in prefs.items()))
    with open(captures / 'firefox.log','w') as log:
        ff=subprocess.Popen(['firefox', *([] if headed else ['--headless']), '--no-remote','--profile',profile,'--remote-allow-system-access','--marionette','about:blank'],
                            stdout=log,stderr=log,env={**os.environ,'TZ':'Europe/Zurich','MOZ_HEADLESS_WIDTH':'2000','MOZ_HEADLESS_HEIGHT':'1200'})
        try:
            for _ in range(100):
                try:
                    client=socket.create_connection(('127.0.0.1',port),0.3)
                    break
                except OSError:
                    time.sleep(.15)
            else:
                raise RuntimeError('Marionette unavailable')
            client.settimeout(30)
            stream=client.makefile('rb')
            def receive():
                digits=b''
                while (byte:=stream.read(1)) != b':':
                    if not byte: raise EOFError()
                    digits+=byte
                return json.loads(stream.read(int(digits)))
            receive()
            command_id=0
            def cmd(name,**kwargs):
                global command_id
                command_id+=1
                body=json.dumps([0,command_id,name if ':' in name else 'WebDriver:'+name,kwargs]).encode()
                client.sendall(str(len(body)).encode()+b':'+body)
                _, number, error, result=receive()
                assert number==command_id
                if error: raise RuntimeError(error)
                return result
            def js(script,*args):
                return cmd('ExecuteScript',script=script,args=list(args),newSandbox=False)['value']
            def wait(script):
                for _ in range(50):
                    if js(script): return
                    time.sleep(.08)
                raise AssertionError((script,js('return document.body.innerText')))
            def snapshot(name):
                value=cmd('TakeScreenshot',full=True)['value']
                (captures / (name+'.png')).write_bytes(base64.b64decode(value))
            cmd('NewSession',capabilities={'alwaysMatch':{}})
            measurements = []
            # Each page is loaded once, then resized in both dimensions at 100%.
            sizes = [
                (1440, 900), (1366, 900), (1280, 900), (1150, 900), (1024, 900),
                (930, 900), (880, 900), (720, 900), (480, 900), (360, 900),
                (360, 690), (720, 690), (901, 720), (1180, 720), (1280, 720),
                (1366, 768), (1440, 825), (1440, 690), (1440, 550),
                (1440, 740), (1440, 950), (1700, 950), (1920, 1080),
            ]
            for sim.scenario in ('open_meteo', 'met_norway', 'erreur'):
                for sim.lookup in ('off', 'court', 'long', 'error'):
                    cmd('SetWindowRect', x=0, y=0, width=1440, height=900)
                    cmd('Navigate', url=origin)
                    wait("return !document.querySelector('#api-link').hidden && document.querySelector('.leaflet-marker-icon')?.complete")
                    js("""
                        window.layoutSample = performance.timeOrigin;
                        const original = L.Map.prototype.invalidateSize;
                        L.Map.prototype.invalidateSize = function (...args) {
                            const result = original.apply(this, args);
                            const size = this.getSize();
                            window.lastLeafletSize = [size.x, size.y];
                            return result;
                        };
                        document.querySelector('#map').scrollIntoView({ block: 'center' });
                    """)
                    x, y = js("""
                        const r = document.querySelector('#map').getBoundingClientRect();
                        return [Math.round(r.left + r.width * .4), Math.round(r.top + r.height * .4)];
                    """)
                    cmd('PerformActions', actions=[{
                        'type': 'pointer', 'id': 'mouse', 'parameters': {'pointerType': 'mouse'},
                        'actions': [
                            {'type': 'pointerMove', 'origin': 'viewport', 'x': x, 'y': y},
                            {'type': 'pointerDown', 'button': 0},
                            {'type': 'pointerUp', 'button': 0},
                        ],
                    }])
                    wait("return !document.querySelector('#api-link').hidden && document.querySelector('#coordinates').textContent !== '46.2044, 6.1432'")
                    status = {'off': 'désactivé', 'error': 'indisponible'}.get(sim.lookup, 'Nom approximatif')
                    wait(f"return document.querySelector('#place-status').textContent.includes({json.dumps(status)})")
                    count_before = sum(path.endswith('/location') for path, _ in sim.calls)
                    stages = [(width, height, False) for width, height in sizes]
                    if headed:
                        stages.append((None, None, True))
                    for index, (width, height, maximized) in enumerate(stages):
                        if maximized:
                            cmd('MaximizeWindow')
                        else:
                            cmd('SetWindowRect', width=width, height=height)
                            if not headed:
                                inner_width, inner_height = js('return [innerWidth, innerHeight]')
                                if (inner_width, inner_height) != (width, height):
                                    outer = cmd('GetWindowRect')
                                    cmd('SetWindowRect', width=outer['width'] + width - inner_width,
                                        height=outer['height'] + height - inner_height)
                        measured = []
                        for opened in (False, True):
                            js("document.querySelector('details').open=arguments[0]; scrollTo(0,0);", opened)
                            wait("""
                                const map = document.querySelector('#map');
                                return window.lastLeafletSize?.[0] === map.clientWidth
                                    && window.lastLeafletSize?.[1] === map.clientHeight;
                            """)
                            m = js("""
                                const root = document.documentElement;
                                const rect = e => {
                                  const r = e.getBoundingClientRect();
                                  return [r.x, r.y, r.width, r.height];
                                };
                                const get = selector => [...document.querySelectorAll(selector)].map(rect);
                                const box = get('.content-card')[0];
                                const desktop = get('.panel, .content-space')[0][0] !== get('.panel, .content-space')[1][0];
                                return {
                                  innerWidth, innerHeight, outerWidth, outerHeight, dpr: devicePixelRatio, desktop,
                                  clientWidth: root.clientWidth, clientHeight: root.clientHeight,
                                  scrollWidth: root.scrollWidth, scrollHeight: root.scrollHeight,
                                  stable: performance.timeOrigin === window.layoutSample,
                                  box, top: get('.selection-card,.calendar'), cols: get('.panel,.content-space'),
                                  small: get('.sun-times > div,.event-summary'),
                                  map: get('#map')[0], weather: get('details')[0], chart: get('#chart')[0],
                                  type: parseFloat(getComputedStyle(document.querySelector('#app-title')).fontSize),
                                  api: get('#api-link')[0],
                                  clipped: [...document.querySelectorAll('.selection-card,.calendar-day,.event-summary,.search-controls,.panel-footer')]
                                    .filter(e => e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1)
                                    .map(e => e.className)
                                };
                            """)
                            measured.append(m)
                            a, b, c = m['top']
                            assert m['stable'] and m['dpr'] == 1, m
                            assert m['scrollWidth'] == m['clientWidth'] and not m['clipped'], m
                            assert abs(m['box'][3] + 24 - m['scrollHeight']) < 1.1, m
                            assert m['box'][3] + 24 >= m['clientHeight'] - .1, m
                            assert abs(a[2] - b[2]) < .04 and abs(a[3] - b[3]) < .04, m
                            assert max(r[3] for r in m['small']) - min(r[3] for r in m['small']) < .04, m
                            if m['desktop']:
                                assert abs(a[1] - c[1]) < .04 and abs(a[3] - c[3]) < .04, m
                                assert abs(m['cols'][0][2] - m['cols'][1][2]) < .04, m
                                assert abs(m['map'][1] - m['weather'][1]) < .04, m
                            assert m['api'][2] > 0, m
                            measurements.append(dict(scenario=sim.scenario, lookup=sim.lookup, stage=index,
                                                     opened=opened, maximized=maximized, **m))
                            if index in (0, 6, 9, 12, 18, 22) or maximized:
                                name = f'{sim.scenario}-{sim.lookup}-{index:02}-{"ouvert" if opened else "ferme"}'
                                snapshot(name)
                                if headed and maximized and sim.lookup == 'long':
                                    try:
                                        cmd('Marionette:SetContext', value='chrome')
                                        snapshot(name+'-barres')
                                    finally:
                                        cmd('Marionette:SetContext', value='content')
                    assert sum(path.endswith('/location') for path, _ in sim.calls) == count_before
                    print(sim.scenario, sim.lookup, len(measurements), flush=True)
            results = {
                'firefox': subprocess.check_output(['firefox', '--version'], text=True).strip(),
                'mode': 'avec-interface' if headed else 'headless',
                'measurements': measurements,
            }
            (captures/'mesures.json').write_text(json.dumps(results, indent=2))
        finally:
            ff.terminate()
            ff.wait(timeout=15)
