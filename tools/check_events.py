#!/usr/bin/env python3
"""Safety check for events.json. Prints OK, or every problem and exits 1.

Run from the repo root before committing: python3 tools/check_events.py
"""
import json, re, subprocess, sys
from datetime import datetime

DAYS = {'2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31', '2027-01-01', '2027-01-02'}
NEED = {'id', 't', 'd', 's', 'e', 'p', 'm', 'c', 'k', 'u'}
KNOWN = NEED | {'n', 'lab', 'i', 'll'}
TAGS = set('hlfstng')
BANNED = re.compile(r'\b(hvz|nerf|zombies?|humans vs)\b', re.I)
TIME = re.compile(r'^([01]\d|2[0-3]):[0-5]\d$')
bad = []


def say(where, what):
    bad.append(f'{where}: {what}')


try:
    data = json.load(open('events.json', encoding='utf-8'))
except Exception as err:
    print('events.json is not valid JSON:', err)
    sys.exit(1)

events = data.get('events')
if not isinstance(events, list) or not events:
    print('events must be a non-empty list')
    sys.exit(1)
try:
    if datetime.fromisoformat(data['checked']).tzinfo is None:
        say('checked', 'needs a UTC offset, like 2026-12-29T11:41:00-05:00')
except Exception:
    say('checked', 'needs an ISO date and time')

seen = set()
for ev in events:
    if not isinstance(ev, dict):
        say('events', 'every entry must be an object')
        continue
    at = str(ev.get('id', '(no id)'))
    for key in sorted(NEED - ev.keys()):
        say(at, f'missing {key}')
    for key in sorted(ev.keys() - KNOWN):
        say(at, f'unknown field {key}')
    if NEED - ev.keys():
        continue
    if not re.fullmatch(r'e[a-z0-9]{1,23}', at):
        say(at, 'id must be e plus lowercase letters and digits')
    if at in seen:
        say(at, 'id is used twice')
    seen.add(at)
    for key in ('t', 'p', 'c', 'k', 'u', 'n', 'lab'):
        if key in ev and not isinstance(ev[key], str):
            say(at, f'{key} must be text')
            break
    else:
        if not (3 <= len(ev['t']) <= 70):
            say(at, 'title should be 3 to 70 characters')
        if not (3 <= len(ev['p']) <= 60):
            say(at, 'place should be 3 to 60 characters')
        if len(ev['c']) > 60 or len(ev.get('n', '')) > 140:
            say(at, 'cost or note is too long')
        if set(ev['k']) - TAGS:
            say(at, 'k may only use ' + ''.join(sorted(TAGS)))
        if not re.match(r'^https://[^\s"<>]+$', ev['u']):
            say(at, 'u must be an https link')
        text = ' '.join(ev.get(k, '') for k in ('t', 'p', 'c', 'n', 'lab'))
        if BANNED.search(text):
            say(at, 'uses a word that does not belong on this page')
        if re.search(r'[<>]', text):
            say(at, 'contains < or >')
    days = ev['d']
    if not isinstance(days, list) or not days or set(days) - DAYS or len(set(days)) != len(days):
        say(at, 'd must list days from Dec 28 to Jan 2')
    if not (TIME.match(str(ev['s'])) and TIME.match(str(ev['e'])) and ev['s'] < ev['e']):
        say(at, 'start and end must be HH:MM, start first')
    if type(ev['m']) is not int or not 1 <= ev['m'] <= 150:
        say(at, 'm must be whole minutes from Ann Arbor, 1 to 150')
    if 'll' in ev:
        ll = ev['ll']
        ok = isinstance(ll, list) and len(ll) == 2 and all(type(v) in (int, float) for v in ll)
        if not ok or not (41.6 <= ll[0] <= 43.7 and -84.9 <= ll[1] <= -82.3):
            say(at, 'll must be [latitude, longitude] in southeast Michigan')

try:
    old = json.loads(subprocess.run(['git', 'show', 'HEAD:events.json'], capture_output=True, text=True, check=True).stdout)
    for gone in sorted({e['id'] for e in old['events']} - seen):
        say(gone, 'was removed or renamed. Votes hang on it, so put it back')
except Exception as err:
    say('git', f'could not compare with the last published version ({err})')

if bad:
    print('\n'.join(bad))
    print(f'{len(bad)} problem(s). Do not push.')
    sys.exit(1)
print('OK', len(events), 'events')
