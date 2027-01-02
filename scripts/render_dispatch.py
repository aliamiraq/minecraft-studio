#!/usr/bin/env python3
"""Render queue dispatcher (runs in .github/workflows/render-dispatch.yml, serialized by a concurrency group).

Keeps the ACCOUNT-WIDE number of running + queued Blender render jobs <= CAP (8; a previous account was suspended for heavy
parallel CI). The queue is queue.txt on branch `render-queue`; one item per line:
  S  FILM N i          -> ep12.yml  mode=full, N shards, shard_range=i-i   (one render job)
  F  FILM MODE FRAMES  -> ep12.yml  frames list (comma separated), 1 shard  (one render job)
  E3 FRAMES            -> ep3.yml   mode=full camera=short samples=16, frames list, 1 shard (one render job)
Lines starting with '#' are comments; dispatched items move to the '# done' log at the end of the file (with a UTC stamp).
The file is updated through the contents API with its sha (optimistic lock), so two dispatchers never pop the same item.
Every ep12.yml run triggers this workflow when it ends; it also runs every 15 min as a safety net.
"""
import json, os, sys, time, base64, urllib.request, urllib.error

REPO = os.environ['GITHUB_REPOSITORY']
TOK = os.environ['GH_TOKEN']
CAP = int(os.environ.get('CAP', '8'))
API = 'https://api.github.com/repos/' + REPO
LIGHT = ('render-dispatch.yml', 'ep12-post.yml', 'ep2-post.yml', 'short2-post.yml', 'survivor-publish.yml')

def req(method, url, body=None):
    r = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
                               headers={'Authorization': 'Bearer ' + TOK, 'Accept': 'application/vnd.github+json'})
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            t = f.read(); return f.status, (json.loads(t) if t else None)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]

def busy():
    n = 0
    _, d = req('GET', API + '/actions/runs?per_page=60')
    for run in d['workflow_runs']:
        if run['status'] == 'completed': continue
        if any(run['path'].endswith(w) for w in LIGHT): continue
        _, j = req('GET', API + '/actions/runs/%d/jobs?per_page=100' % run['id'])
        jobs = j.get('jobs', [])
        rend = [x for x in jobs if x['name'].startswith('render')]
        live = [x for x in rend if x['status'] != 'completed']
        if live: n += len(live)
        elif not rend and not any(x['name'] == 'plan' and x['status'] == 'completed' for x in jobs):
            n += 1            # just dispatched / still planning: reserve a slot
    return n

def dispatch(item):
    p = item.split()
    if p[0] == 'S':
        wf, inputs = 'ep12.yml', dict(film=p[1], mode='full', shards=p[2], par='1', shard_range='%s-%s' % (p[3], p[3]))
    elif p[0] == 'F':
        wf, inputs = 'ep12.yml', dict(film=p[1], mode=p[2], shards='1', par='1', frames=p[3])
    elif p[0] == 'E3':
        wf, inputs = 'ep3.yml', dict(mode='full', camera='short', samples='16', shards='1', frames=p[1])
    else:
        print('bad item', item); return True
    c, r = req('POST', API + '/actions/workflows/%s/dispatches' % wf, dict(ref='main', inputs=inputs))
    print('dispatch', item[:80], '->', c, r if c != 204 else '')
    return c == 204

def main():
    for attempt in range(6):
        b = busy(); free = CAP - b
        print('busy', b, 'free', free)
        if free <= 0: return
        c, f = req('GET', API + '/contents/queue.txt?ref=render-queue')
        if c != 200: print('no queue', c, f); return
        text = base64.b64decode(f['content']).decode()
        lines = text.split('\n')
        try: k = lines.index('# done')
        except ValueError: lines.append('# done'); k = len(lines) - 1
        todo = [(i, l) for i, l in enumerate(lines[:k]) if l.strip() and not l.startswith('#')]
        if not todo: print('queue empty'); return
        take = todo[:free]
        stamp = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        idx = set(i for i, _ in take)
        new = [l for i, l in enumerate(lines[:k]) if i not in idx] + lines[k:k + 1] + [stamp + ' ' + l for _, l in take] + lines[k + 1:]
        body = dict(message='render queue: dispatch %d [skip ci]' % len(take), branch='render-queue', sha=f['sha'],
                    content=base64.b64encode('\n'.join(new).encode()).decode())
        c, r = req('PUT', API + '/contents/queue.txt', body)
        if c not in (200, 201):
            print('queue changed under us (%s), retry' % c); time.sleep(3); continue
        for _, l in take:
            dispatch(l); time.sleep(2)
        time.sleep(20)       # let the new runs show up before the next serialized dispatcher counts
        return

main()
