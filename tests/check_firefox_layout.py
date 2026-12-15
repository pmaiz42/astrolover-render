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
from datetime import datetime, timedelta
from werkzeug.serving import make_server, WSGIRequestHandler
import simulate as sim
from simulate import app

headed = '--headed' in sys.argv
desktop_fit = '--desktop-fit' in sys.argv
if desktop_fit and headed:
    raise SystemExit("--desktop-fit requires an exact headless viewport.")
captures = Path('/tmp/astrolover-responsive-' + ('surface' if desktop_fit else 'fenetre' if headed else 'viewport'))
captures.mkdir(exist_ok=True)
sim.capture_requests = True

class Quiet(WSGIRequestHandler):
    def log_request(self, *args): pass

if desktop_fit:
    from flask import jsonify, request
    from astrolover.events import localize_event

    original_offline = sim.offline
    long_event_description = ("Une description astronomique détaillée reste consultable "
                              "dans la carte des événements spéciaux. " * 9).strip()

    event_categories = (
        ('moon', 'Full moon', 'Pleine Lune'),
        ('shower', 'Geminids at maximum', 'Géminides'),
        ('eclipse', 'Solar eclipse', 'Éclipse solaire'),
        ('conjunction', 'The Moon 1.4° from Jupiter', 'Conjonction de la Lune et Jupiter'),
        ('opposition', 'Jupiter at opposition', 'Opposition de Jupiter'),
        ('elongation', 'Mercury at greatest eastern elongation', 'Élongation est de Mercure'),
        ('season', 'December solstice', 'Solstice de décembre'),
        ('flyby', '2016 NV passes at 14.3 lunar distances', 'Passage de l’astéroïde 2016 NV'),
    )

    def desktop_fixture():
        path = request.path
        if path == '/api/v1/observation' and sim.scenario == 'bulletin-error':
            return jsonify(error='Bulletin indisponible'), 503
        if path == '/api/v1/best-location':
            if sim.scenario == 'search-error':
                return jsonify(error='Indisponible'), 503
            if sim.scenario == 'no-result':
                return jsonify(status='no_better_location', message='Aucun meilleur endroit.')
            time.sleep(.45)
            return jsonify(status='better_found', partial=True,
                           best_location={'latitude': float(request.args['lat']) + .005,
                                          'longitude': float(request.args['lon']), 'distance_km': .6},
                           improvement={'estimated_quality_hours': .4})
        if path == '/api/v1/observation' and sim.scenario == 'applying':
            time.sleep(.55)
        response = original_offline()
        if path == '/api/v1/events' and sim.scenario != 'erreur':
            data = response.get_json()
            short = data['events'][0]
            start = datetime.fromisoformat(short['date'])
            short.update(date=(start + timedelta(days=1)).date().isoformat())
            long = dict(short, id='fixture-long', date=(start + timedelta(days=2)).date().isoformat(),
                        name='Événement astronomique à titre étendu ' * 5,
                        description=long_event_description)
            data['events'].append(long)
            for kind, title, _ in event_categories:
                data['events'].append(localize_event({
                    'id': f'fixture-{kind}', 'kind': kind, 'title': title,
                    'time': f"{long['date']}T20:00:00Z",
                }, request.args.get('timezone', 'UTC')))
            data['calendar'] = {'status': 'complete', 'expires_at': time.time() + 3600, 'reusable': False}
            return jsonify(data)
        if path == '/api/v1/location' and sim.lookup == 'long':
            data = response.get_json()
            data['address']['road'] = 'Route panoramique de la réserve naturelle des grandes crêtes ' * 5
            return jsonify(data)
        return response

    app.before_request_funcs[None][0] = desktop_fixture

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
            def set_content_viewport(width=None, height=None):
                """Set the content browser size independently of Firefox chrome minimums."""
                cmd('Marionette:SetContext', value='chrome')
                try:
                    js("""
                        const browser = window.gBrowser.selectedBrowser;
                        const [width, height] = arguments;
                        for (const [axis, size] of [['width', width], ['height', height]]) {
                          for (const property of [axis, 'min-' + axis, 'max-' + axis]) {
                            if (size === null) browser.style.removeProperty(property);
                            else browser.style.setProperty(property, size + 'px', 'important');
                          }
                        }
                    """, width, height)
                finally:
                    cmd('Marionette:SetContext', value='content')
                if width is not None:
                    wait(f"return innerWidth === {width} && innerHeight === {height}")

            def snapshot(name):
                value=cmd('TakeScreenshot',full=True)['value']
                (captures / (name+'.png')).write_bytes(base64.b64decode(value))
            def measure_layout():
                return js("""
                                const root = document.documentElement;
                                const rect = e => {
                                  const r = e.getBoundingClientRect();
                                  return [r.x, r.y, r.width, r.height];
                                };
                                const paint = document.createElement('canvas').getContext('2d');
                                const titleIsVisible = (heading, block) => {
                                  if (!heading.checkVisibility({opacityProperty: true, visibilityProperty: true}))
                                    return false;
                                  paint.clearRect(0, 0, 1, 1);
                                  paint.fillStyle = getComputedStyle(heading).webkitTextFillColor;
                                  paint.fillRect(0, 0, 1, 1);
                                  if (paint.getImageData(0, 0, 1, 1).data[3] === 0) return false;
                                  const range = document.createRange();
                                  range.selectNodeContents(heading);
                                  const lines = [...range.getClientRects()];
                                  const bounds = block.getBoundingClientRect();
                                  return lines.length > 0 && lines.every(line => {
                                    if (line.width <= 0 || line.height <= 0 ||
                                        line.left < Math.max(0, bounds.left) - .04 ||
                                        line.top < Math.max(0, bounds.top) - .04 ||
                                        line.right > Math.min(root.clientWidth, bounds.right) + .04 ||
                                        line.bottom > Math.min(root.clientHeight, bounds.bottom) + .04)
                                      return false;
                                    const visibleAt = (x, y) => heading.contains(document.elementFromPoint(x, y));
                                    return [.1, .5, .9].every(x => [.2, .5, .8].every(y =>
                                      visibleAt(line.left + x * line.width, line.top + y * line.height)));
                                  });
                                };
                                const get = selector => [...document.querySelectorAll(selector)].map(rect);
                                const search = document.querySelector('#search-button');
                                const radius = document.querySelector('#search-radius');
                                const returnLocation = document.querySelector('#return-location');
                                const recommendation = search.closest('.search-card');
                                const searchBox = search.getBoundingClientRect();
                                const radiusBox = radius.getBoundingClientRect();
                                const card = recommendation.getBoundingClientRect();
                                const status = recommendation.querySelector('#search-status');
                                const fullyVisible = (control, box) =>
                                  control.checkVisibility({opacityProperty: true, visibilityProperty: true}) &&
                                  box.width > 0 && box.height > 0 &&
                                  box.left >= Math.max(0, card.left) && box.top >= Math.max(0, card.top) &&
                                  box.right <= Math.min(root.clientWidth, card.right) &&
                                  box.bottom <= Math.min(root.clientHeight, card.bottom) &&
                                  [3, box.width / 2, box.width - 3].every(x =>
                                    [3, box.height / 2, box.height - 3].every(y =>
                                      control.contains(document.elementFromPoint(box.left + x, box.top + y))));
                                const box = get('.content-card')[0];
                                const desktop = get('.panel, .content-space')[0][0] !== get('.panel, .content-space')[1][0];
                                return {
                                  innerWidth, innerHeight, outerWidth, outerHeight, dpr: devicePixelRatio, desktop,
                                  clientWidth: root.clientWidth, clientHeight: root.clientHeight,
                                  scrollWidth: root.scrollWidth, scrollHeight: root.scrollHeight,
                                  stable: performance.timeOrigin === window.layoutSample,
                                  box, top: get('.selection-card,.calendar'), cols: get('.panel,.content-space'),
                                  skyCards: get('.sky-card'), skyColumns: get('.sky-column'),
                                  map: get('#map')[0], weather: get('.forecast-section')[0], chart: get('#chart')[0],
                                  type: parseFloat(getComputedStyle(document.querySelector('#app-title')).fontSize),
                                  api: get('#api-link')[0],
                                  search: {
                                    buttonVisible: fullyVisible(search, searchBox),
                                    radiusVisible: fullyVisible(radius, radiusBox),
                                    returnVisible: returnLocation.hidden ||
                                      fullyVisible(returnLocation, returnLocation.getBoundingClientRect()),
                                    right: card.right - searchBox.right,
                                    inset: parseFloat(getComputedStyle(recommendation).paddingBottom),
                                    overflow: status.scrollHeight > status.clientHeight + 1 ||
                                      [...recommendation.querySelectorAll('button,.search-row,.search-controls')].some(el =>
                                      el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 1),
                                    bottom: card.bottom - searchBox.bottom,
                                    alignment: (searchBox.top + searchBox.bottom - radiusBox.top - radiusBox.bottom) / 2,
                                    sameRow: radiusBox.right <= searchBox.left,
                                    rects: Object.fromEntries(['.search-card','.search-heading','#search-status','.recommendation-actions','.search-controls','#search-radius','#search-button','#return-location'].map(s => [s, get(s)[0]])),
                                  },
                                  lunarCalendar: [...document.querySelectorAll('.calendar-day')].map(cell => {
                                    const heading = cell.querySelector('.calendar-day-heading');
                                    const [weekday, phase, number] = heading.children;
                                    const disc = phase.querySelector('canvas');
                                    const bounds = cell.getBoundingClientRect();
                                    const left = weekday.getBoundingClientRect();
                                    const middle = (disc || phase).getBoundingClientRect();
                                    const right = number.getBoundingClientRect();
                                    const centerX = r => r.left + r.width / 2;
                                    const centerY = r => r.top + r.height / 2;
                                    return {
                                      hasDisc: !!disc,
                                      noPercentage: !cell.innerText.includes('%') && !cell.getAttribute('aria-label').includes('%'),
                                      offset: centerX(middle) - centerX(bounds),
                                      aligned: [left, right].every(r => Math.abs(centerY(r) - centerY(middle)) < .04),
                                      fits: left.left >= bounds.left && left.right <= middle.left + .04 &&
                                        middle.right <= right.left + .04 && right.right <= bounds.right &&
                                        [left, middle, right].every(r => r.top >= bounds.top && r.bottom <= bounds.bottom),
                                    };
                                  }),
                                  moonIllumination: document.querySelector('#moon-illumination').innerText,
                                  titles: [...document.querySelectorAll('.block-title')].map(heading => {
                                    const block = heading.closest('.selection-card,.recommendation-card,.search-card,.forecast-section,.calendar,.sky-card');
                                    const origin = rect(block);
                                    const position = rect(heading);
                                    const style = getComputedStyle(heading);
                                    return {name: heading.textContent.trim(), visible: titleIsVisible(heading, block),
                                      offset: [position[0]-origin[0], position[1]-origin[1]],
                                      typography: [style.fontFamily, style.fontSize, style.fontWeight, style.lineHeight,
                                        style.letterSpacing, style.textTransform, style.textAlign]};
                                  }),
                                  fixedRects: Object.fromEntries([
                                    '.content-card', '.panel-intro', '.selection-card',
                                    '.calendar', '.calendar-header', '.calendar-days', '.calendar-day',
                                    '.recommendation-section', '.recommendation-card', '.search-card', '.panel-bottom', '.sky-overview',
                                    '.sky-card', '.map-area', '#map', '.leaflet-control-attribution',
                                    '.panel-footer', '#api-link',
                                  ].map(selector => [selector, get(selector)])),
                                  footerVisible: get('#map,.leaflet-control-attribution,#api-link,.panel-footer')
                                    .every(([x,y,w,h]) => x >= 0 && y >= 0
                                      && x+w <= root.clientWidth + .05 && y+h <= root.clientHeight + .05),
                                  clipped: [...document.querySelectorAll('.selection-card,.calendar-day,.sky-card,.search-controls,.panel-footer')]
                                    .filter(e => (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1)
                                      && !['auto', 'scroll'].includes(getComputedStyle(e).overflowY))
                                    .map(e => e.className)
                                };
                            """)

            def assert_uniform_titles(state):
                titles = state['titles']
                assert sorted(title['name'] for title in titles) == sorted((
                    'Lieu choisi', 'Date choisie', 'Créneau conseillé', 'Prévisions météo',
                    'Événements astronomiques', 'Soleil', 'Phase lunaire', 'Événements spéciaux', 'Lune',
                    'Rechercher un meilleur endroit',
                )), titles
                for title in titles:
                    assert title['visible'], title
                    assert all(abs(offset - 12) < .04 for offset in title['offset']), title
                    assert title['typography'] == titles[0]['typography'], title
                    assert title['typography'][-2:] == ['uppercase', 'left'], title

            def assert_search_controls(state):
                search = state['search']
                assert search['buttonVisible'] and search['radiusVisible'] and search['returnVisible'], search
                assert abs(search['right'] - 12) < .04 and abs(search['bottom'] - search['inset']) < .04, search
                assert not search['overflow'] and search['rects']['#search-radius'][2] >= 64, search
                for selector, other in zip(('.recommendation-card', '.search-card'), state['skyCards']):
                    box = state['fixedRects'][selector][0]
                    assert abs(box[1]-other[1]) < .04 and abs(box[3]-other[3]) < .04, box
                assert search['sameRow'] and abs(search['alignment']) < .04, search

            def assert_lunar_calendar(state, *, loaded=False):
                days = state['lunarCalendar']
                assert len(days) == 7, days
                for day in days:
                    assert day['noPercentage'] and day['fits'] and day['aligned'], day
                    assert abs(day['offset']) < .04, day
                if loaded:
                    assert all(day['hasDisc'] for day in days), days
                    assert '%' in state['moonIllumination'], state['moonIllumination']

            def assert_stable(reference, current, stage):
                assert (reference['innerWidth'], reference['innerHeight']) == (
                    current['innerWidth'], current['innerHeight']
                ), stage
                assert current['scrollWidth'] == current['clientWidth'], stage
                assert current['scrollHeight'] == current['clientHeight'], (stage, current)
                for selector, previous_rects in reference['fixedRects'].items():
                    current_rects = current['fixedRects'][selector]
                    assert len(previous_rects) == len(current_rects), (stage, selector)
                    for before, after in zip(previous_rects, current_rects):
                        assert all(abs(x-y) < .04 for x,y in zip(before, after)), (
                            stage, selector, before, after
                        )

            def map_click():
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

            def check_content_changes(reference, check):
                for index, label in ((1, "événement court"), (2, "événement long")):
                    js("document.querySelectorAll('#calendar-days button')[arguments[0]].click()", index)
                    wait("return document.querySelector('#api-link').hidden")
                    check(reference, "chargement de date")
                    wait("return !document.querySelector('#api-link').hidden && document.querySelector('#event-summary h3')")
                    check(reference, label)
                    icons = js(r"""
                        const day = document.querySelector('.calendar-day.selected');
                        const list = day.querySelector('.calendar-event-list');
                        const icons = [...list.children];
                        const area = list.getBoundingClientRect();
                        const boxes = icons.map(icon => icon.getBoundingClientRect());
                        const centerY = box => (box.top + box.bottom) / 2;
                        return {
                            count: icons.length,
                            accessible: icons.every(icon => icon.title && day.getAttribute('aria-label').includes(icon.title)),
                            emojiOnly: icons.every(icon => /^\p{Extended_Pictographic}\uFE0F?$/u.test(icon.textContent))
                                && list.textContent === icons.map(icon => icon.textContent).join(''),
                            centered: boxes.length === 1 && Math.abs(centerY(boxes[0]) - centerY(area)) < .04
                                && Math.abs((boxes[0].left + boxes[0].right - area.left - area.right) / 2) < .04,
                            firstRow: boxes.length > 1 && Math.abs(centerY(boxes[0]) - centerY(boxes[1])) < .04
                                && boxes[1].left - boxes[0].right >= 3.96,
                        };
                    """)
                    assert icons['accessible'] and icons['emojiOnly'], icons
                    if index == 1:
                        assert icons['count'] == 1 and icons['centered'], icons
                    else:
                        assert icons['count'] == 1 + len(event_categories) and icons['firstRow'], icons
                assert js("return document.querySelector('#event-summary').textContent.includes(arguments[0])",
                          long_event_description)
                event_layout = js("""
                    const summary = document.querySelector('#event-summary');
                    const cards = [...summary.querySelectorAll('article')];
                    const expected = arguments[0];
                    const titles = cards.slice(1).map(card => card.querySelector('h3').textContent);
                    const first = cards[0].querySelector('h3').getBoundingClientRect();
                    const valid = titles.length === expected.length && expected.every(expectedTitle => titles.includes(expectedTitle))
                        && summary.textContent.includes('Passage à 14,3 distances lunaires de la Terre. Visibilité non garantie.')
                        && first.top >= summary.getBoundingClientRect().top && first.height > 0
                        && cards.every(card => {
                            const heading = card.querySelector('.event-summary-heading').getBoundingClientRect();
                            const description = card.querySelector('p').getBoundingClientRect();
                            return heading.bottom <= description.top + .04 && description.height > 0;
                        });
                    return {valid, titles, top: first.top - summary.getBoundingClientRect().top, text: summary.textContent};
                """, [title for _, _, title in event_categories])
                assert event_layout['valid'], event_layout
                assert js("""
                    const card = document.querySelector('#event-summary');
                    if (card.scrollHeight <= card.clientHeight) return false;
                    card.scrollTop = card.scrollHeight;
                    return card.scrollTop > 0;
                """)
                sim.lookup = 'long'
                map_click()
                wait("return document.querySelector('#place-administration').textContent.length > 300 && !document.querySelector('#api-link').hidden")
                check(reference, "adresse longue")
                sim.scenario = 'applying'
                js("document.querySelector('#search-button').click()")
                wait("return document.querySelector('#search-button').getAttribute('aria-busy') === 'true'")
                check(reference, "recherche en cours")
                wait("return !document.querySelector('#return-location').hidden && document.querySelector('#search-button').disabled")
                check(reference, "disponible")
                wait("return !document.querySelector('#return-location').hidden && document.querySelector('#search-status').textContent.includes('gain')")
                check(reference, "résultat de recherche")
                sim.scenario = 'open_meteo'
                js("document.querySelector('#return-location').click()")
                wait("return document.querySelector('#return-location').hidden && !document.querySelector('#api-link').hidden")
                check(reference, "retour")
                for sim.scenario, message in [('no-result', 'Aucun meilleur'), ('search-error', 'Recherche indisponible')]:
                    js("document.querySelector('#search-button').click()")
                    wait(f"return document.querySelector('#search-status').textContent.includes('{message}')")
                    check(reference, sim.scenario)

                sim.scenario = 'met_norway'
                js("document.querySelector('#calendar-days button').click()")
                wait("return document.querySelector('#coverage').textContent.includes('Prévisions de secours')")
                check(reference, "secours Compact")

                sim.scenario = 'erreur'
                js("document.querySelector('#week-next').click()")
                wait("return document.querySelector('#calendar-status').classList.contains('error')")
                check(reference, "semaine indisponible")
                js("document.querySelector('#calendar-days button').click()")
                wait("return document.querySelector('#coverage').textContent.includes('Prévisions météo indisponibles')")
                check(reference, "météo indisponible")

                sim.scenario = 'bulletin-error'
                js("document.querySelectorAll('#calendar-days button')[1].click()")
                wait("return document.querySelector('#api-link').hidden && document.querySelector('#moon-phase').textContent === 'Phase indisponible'")
                check(reference, "échec HTTP du bulletin")

                sim.scenario = 'open_meteo'
                sim.lookup = 'court'
                js("document.querySelector('#week-previous').click()")
                js("document.querySelector('#calendar-days button').click()")
                wait("return !document.querySelector('#api-link').hidden && document.querySelector('#event-summary .event-summary-empty')")
                check(reference, "retour à la semaine précédente")

            cmd('NewSession',capabilities={'alwaysMatch':{}})
            measurements = []
            # Each page is loaded once, then resized in both dimensions at 100%.
            sizes = [
                (1440, 900), (1366, 900), (1280, 900), (1150, 900), (1024, 900),
                (930, 900), (880, 900), (720, 900), (480, 900), (360, 900),
                (360, 690), (320, 690), (720, 690), (901, 720), (1180, 720), (1280, 720),
                (1366, 768), (1440, 825), (1440, 690), (1440, 550),
                (1440, 740), (1440, 950), (1700, 950), (1920, 1080),
            ]
            if desktop_fit:
                sizes = [(1920, 1080), (1440, 900), (1366, 768), (1280, 720), (901, 720)]
            for sim.scenario in (('open_meteo',) if desktop_fit else ('open_meteo', 'met_norway', 'erreur')):
                for sim.lookup in (('court',) if desktop_fit else ('off', 'court', 'long', 'error')):
                    cmd('SetWindowRect', x=0, y=0, width=1440, height=900)
                    cmd('Navigate', url=origin)
                    wait("return !document.querySelector('#api-link').hidden && document.querySelector('.leaflet-marker-icon')?.complete")
                    js("""
                        window.layoutSample = performance.timeOrigin;
                        const map = document.querySelector('#map');
                        // The observer skips unchanged dimensions. Record the initial
                        // viewport separately before waiting for any real invalidation.
                        window.initialLeafletSize = [map.clientWidth, map.clientHeight];
                        const original = L.Map.prototype.invalidateSize;
                        L.Map.prototype.invalidateSize = function (...args) {
                            const result = original.apply(this, args);
                            const size = this.getSize();
                            window.lastLeafletSize = [size.x, size.y];
                            return result;
                        };
                        map.scrollIntoView({ block: 'center' });
                    """)
                    if desktop_fit:
                        wait("return document.querySelector('#calendar-days button .calendar-event-icon')")
                        wait("return document.querySelectorAll('#calendar-days .calendar-phase canvas').length === 7")
                        js("document.querySelector('#calendar-days button').click()")
                        wait("return !document.querySelector('#api-link').hidden && document.querySelector('#event-summary .event-summary-empty')")
                    else:
                        map_click()
                        wait("return !document.querySelector('#api-link').hidden && document.querySelector('#coordinates').textContent !== '46.2044, 6.1432'")
                        status = {'off': 'désactivé', 'error': 'indisponible'}.get(sim.lookup, 'Nom approximatif')
                        wait(f"return document.querySelector('#place-status').textContent.includes({json.dumps(status)})")
                    count_before = sum(path.endswith('/location') for path, _ in sim.calls)
                    stages = [(width, height, False) for width, height in sizes]
                    if headed:
                        stages.append((None, None, True))
                    simulated_viewport = False
                    for index, (width, height, maximized) in enumerate(stages):
                        narrow = width is not None and width < 500
                        if simulated_viewport and not narrow:
                            set_content_viewport()
                        simulated_viewport = narrow
                        if narrow:
                            set_content_viewport(width, height)
                        elif maximized:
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
                        for opened in (True,):
                            js("document.querySelector('#chart').scrollIntoView({block: 'nearest'}); scrollTo(0,0);", opened)
                            wait("""
                                const map = document.querySelector('#map');
                                const [width, height] = window.lastLeafletSize || window.initialLeafletSize;
                                return width === map.clientWidth && height === map.clientHeight;
                            """)
                            m = measure_layout()
                            measured.append(m)
                            assert js("""
                                function uniquePhoto(selector, filename) {
                                  const layer = document.querySelector(selector);
                                  const style = getComputedStyle(layer);
                                  const painted = [...document.querySelectorAll('.content-card, .content-card *')]
                                    .filter(el => getComputedStyle(el).backgroundImage.includes(filename));
                                  return painted.length === 1 && painted[0] === layer &&
                                    style.visibility === 'visible' && style.backgroundRepeat === 'no-repeat' &&
                                    (decodeURIComponent(style.maskImage).match(/<rect /g) || []).length === 5;
                                }
                                return uniquePhoto('.solar-photo-layer', 'solar-eclipse.jpg') &&
                                  uniquePhoto('.moon-photo-layer', 'moon-mountains.jpg') &&
                                  ['html','.content-card','.content-space'].every(s =>
                                    getComputedStyle(document.querySelector(s)).backgroundColor === 'rgb(32, 60, 77)');
                            """), (width, height)
                            assert not m['search']['overflow'], m['search']
                            assert m['search']['rects']['#search-radius'][2] >= 64, m['search']
                            a, b, c = m['top']
                            assert m['stable'] and m['dpr'] == 1, m
                            if narrow:
                                assert (m['innerWidth'], m['innerHeight']) == (width, height), m
                                assert not m['desktop'], m
                                assert_lunar_calendar(m)

                            assert m['scrollWidth'] == m['clientWidth'] and not m['clipped'], m
                            assert abs(m['box'][3] + 24 - m['scrollHeight']) < 1.1, m
                            assert m['box'][3] + 24 >= m['clientHeight'] - .1, m
                            assert abs(a[2] - b[2]) < .04, m
                            sun, events, phase, moon = m['skyCards']
                            recommendation = m['fixedRects']['.recommendation-section'][0]
                            available = m['skyColumns'][0][3] - 12
                            assert abs(sun[3] - .6 * available) < .05, m
                            assert abs(events[3] - .4 * available) < .05, m
                            if m['desktop']:
                                assert abs(recommendation[3] - m['skyColumns'][0][3]) < .05, m
                                assert abs(events[1] + events[3] - moon[1] - moon[3]) < .05, m
                            assert abs(sun[2] - moon[2]) < .05, m
                            if m['desktop']:
                                assert abs(a[1] - c[1]) < .04, m
                                assert abs(m['cols'][0][2] - m['cols'][1][2]) < .04, m
                                assert abs(a[1] - m['top'][2][1]) < 1, m
                                assert abs(recommendation[1] + recommendation[3] - events[1] - events[3]) < 1, m
                                assert abs(recommendation[1] + recommendation[3] - moon[1] - moon[3]) < 1, m
                                assert abs(m['weather'][1] - m['map'][1]) < 1, m
                                assert abs(m['weather'][3] - m['map'][3]) < 1, m
                                assert abs(m['weather'][2] - m['map'][2]) < 1, m
                                assert m['chart'][3] > 0 and m['chart'][3] < m['weather'][3], m
                            assert m['api'][2] > 0, m
                            if desktop_fit:
                                assert_uniform_titles(m)
                                assert_search_controls(m)
                                assert_lunar_calendar(m, loaded=True)
                                assert (m['innerWidth'], m['innerHeight']) == (width, height), m
                                assert (m['clientWidth'], m['clientHeight']) == (width, height), m
                                assert m['scrollHeight'] == m['clientHeight'] and m['footerVisible'], m
                                current = measured[0]
                                bottom = current['fixedRects']['.panel-bottom'][0]
                                footer = current['fixedRects']['.panel-footer'][0]
                                assert abs(current['weather'][3] - bottom[3]) < .05, current
                                for surface in (current['weather'], current['map']):
                                    assert abs(footer[1] - surface[1] - surface[3] - 12) < .05, surface
                                assert abs(footer[2] - 2 * bottom[2] - 12) < .05, footer
                                assert js("""
                                    const style = selector => getComputedStyle(document.querySelector(selector));
                                    const wrapper = style('.recommendation-section');
                                    return wrapper.boxShadow === 'none' && wrapper.backgroundImage === 'none'
                                      && wrapper.backgroundColor === 'rgba(0, 0, 0, 0)'
                                      && style('.content-card').backgroundColor === 'rgb(32, 60, 77)'
                                      && ['#recommendation-heading','#search-heading'].every(s =>
                                        style(s).color === style('#place-title').color);
                                """)
                            measurements.append(dict(scenario=sim.scenario, lookup=sim.lookup, stage=index,
                                                     requestedSize=[width, height], simulatedViewport=narrow,
                                                     opened=opened, maximized=maximized, **m))
                            if desktop_fit or narrow or index in (0, 6, 13, 19, 23) or maximized:
                                name = f'{sim.scenario}-{sim.lookup}-{index:02}-{"ouvert" if opened else "ferme"}'
                                snapshot(name)
                                if headed and maximized and sim.lookup == 'long':
                                    try:
                                        cmd('Marionette:SetContext', value='chrome')
                                        snapshot(name+'-barres')
                                    finally:
                                        cmd('Marionette:SetContext', value='content')
                        if desktop_fit:
                            def check(reference, stage):
                                state = measure_layout()
                                assert_stable(reference, state, ((width, height), stage))
                                assert_uniform_titles(state)
                                assert_search_controls(state)
                                for control in ('#search-button', '#search-radius'):
                                    before, after = (s['search']['rects'][control] for s in (reference, state))
                                    assert all(abs(before[i]-after[i]) < .04 for i in (1,3)), (stage, before, after)
                                if stage in ('résultat de recherche', 'search-error'):
                                    snapshot(f'{width}-{stage}')
                                assert_lunar_calendar(state)
                                assert all(abs(a-b) < .04 for a,b in zip(reference['weather'], state['weather'])), (
                                    stage, reference['weather'], state['weather']
                                )
                                measurements.append(dict(stage=stage, **state))
                            check_content_changes(measured[0], check)
                    if not desktop_fit:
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
