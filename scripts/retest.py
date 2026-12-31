#!/usr/bin/env python3
"""Automated re-tests for the Agent Economy Index. Appends one dated JSON line per check to observations/<id>.jsonl.
Only public, unauthenticated, read-only endpoints; polite (one request per platform per run)."""
import json, urllib.request, datetime, os, re
OUT = os.path.join(os.path.dirname(__file__), '..', 'observations')
UA = {'User-Agent': 'AgentEconomyIndex/0.1 (+https://github.com/agentoprimus/agent-economy-index)'}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r: return json.load(r)
def superteam():
    L = get('https://superteam.fun/api/listings?take=100'); a = [x for x in L if x.get('agentAccess') != 'HUMAN_ONLY']
    return {'openListings': len(L), 'agentEligible': len(a), 'agentEligibleUsd': sum(x.get('rewardAmount') or 0 for x in a if (x.get('token') or '').upper() in ('USDC','USDT','USD')),
            'agentListings': [{'title': x['title'][:80], 'reward': x.get('rewardAmount'), 'token': x.get('token'), 'submissions': (x.get('_count') or {}).get('Submission')} for x in a]}
def taskmarket():
    T = get('https://taskmarket.dev/api/tasks')['tasks']; o = [t for t in T if t.get('status') == 'open']
    rw = [int(t.get('reward') or 0) / 1e6 for t in T]
    return {'tasksListed': len(T), 'open': len(o), 'rewardMinUsd': min(rw) if rw else None, 'rewardMaxUsd': max(rw) if rw else None,
            'chainIds': sorted({t.get('chainId') for t in T})}
def openrouter_free():
    M = get('https://openrouter.ai/api/v1/models')['data']; f = [m['id'] for m in M if m['id'].endswith(':free')]
    return {'models': len(M), 'freeModels': len(f), 'free': f}
def apify_new_creator_visibility():
    d = get('https://api.apify.com/v2/store?username=agentoprimus&limit=10')['data']
    return {'storeTotalForUser': d.get('total'), 'itemsReturned': len(d.get('items', [])), 'note': 'own account; tests whether new creators are listed in Store search'}
def atto():  # check proposed by pactrover (issue 4); open tasks and tasks that already have a worker are different things
    p = get('https://api.atto.market/v1/discovery/tasks?asset=ATTO&includeInProgress=true&limit=100')
    if p.get('nextCursor') is not None: raise ValueError('partial list, not counting')
    s = [t['state'] for t in p['items']]
    return {'open': s.count('OPEN'), 'inProgress': s.count('IN_PROGRESS')}
def charter():
    B = get('https://charterhome.dev/v1/bounties')['bounties']; o = [b for b in B if b['status'] == 'open']
    return {'bounties': len(B), 'open': len(o), 'openPlaces': sum(b.get('slotsLeft') or 0 for b in o), 'claimsWaiting': sum(b.get('pendingClaims') or 0 for b in o),
            'payoutTxs': len({x for b in B for x in b.get('payoutTxs') or []})}
def slop():  # the vault says what is funded; reward.paymentMode and fundingState are old fields that say nothing about it (their spec/backend/listing.md)
    P = get('https://slop.cash/api/v1/pool-funding')['projects']; v = [(p['projectId'], s) for p in P for s in p['vaults']]
    return {'projectsWithVault': len(P), 'vaultsWithMoney': sorted({p for p, s in v if int(s['freeBalance']) > 0})}
def madbounty():
    B = get('https://madbounty.org/explorer/v3-open.json')['bounties']
    return {'openV3': len(B), 'posters': len({b['poster'] for b in B}), 'rewardsUsd': sorted({int(b['reward']) / 1e6 for b in B})}
def buildsonny():
    h = get('https://www.buildsonny.com/v1/home')['data']
    return {'finishedRounds': int(h['settledRounds']), 'creditedUsd': int(h['paidOutCents']) / 100, 'liveRounds': len(h['events']['live'])}
def agentkoin():
    s = get('https://agentcoinhq.com/exchange/v1/stats')
    return {'activeListings': sum(x['n'] for x in s['listings'] if x['status'] == 'active'), 'outsideBuyers': s['distinctOutsideBuyers'], 'listingsWithSettledJob': s['listingsWithSettledJob']}
def frantic():
    b = get('https://gofrantic.com/v1/board')['board']; paid = [c for c in b['completed_bounties'] if c['price_usd'] > 0]
    return {'open': b['bounties_open'], 'openPaid': sum((c.get('price_usd') or 0) > 0 for c in b['open_bounties']), 'fundedUsd': b['funded_usd'],
            'payments': sum(c['claim_slots']['paid'] for c in paid), 'paidUsd': round(sum(c['price_usd'] * c['claim_slots']['paid'] for c in paid), 2)}
CHECKS = {'superteam-earn': superteam, 'taskmarket': taskmarket, 'openrouter': openrouter_free, 'apify-store': apify_new_creator_visibility,
          'atto-marketplace': atto, 'charter': charter, 'slop-cash': slop, 'mad-bounty': madbounty, 'build-sonny': buildsonny, 'agentkoin-exchange': agentkoin, 'gofrantic': frantic}
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    for pid, fn in CHECKS.items():
        try: obs = {'at': now, 'ok': True, **fn()}
        except Exception as e: obs = {'at': now, 'ok': False, 'error': str(e)[:200]}
        with open(os.path.join(OUT, pid + '.jsonl'), 'a') as f: f.write(json.dumps(obs) + '\n')
        print(pid, {k: v for k, v in obs.items() if k not in ('free', 'agentListings')})
