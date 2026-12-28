"""Date-filtered aggregates; conversion counts are explicitly entered by staff."""
from datetime import date, timedelta
from .domain import now, is_active


def date_range(args):
    today = now().date()
    preset = args.get('period', '30')
    if preset == 'today':
        start = end = today
    elif preset == 'yesterday':
        start = end = today - timedelta(days=1)
    elif preset == 'month':
        start, end = today.replace(day=1), today
    elif preset == 'custom':
        start = date.fromisoformat(args.get('start', ''))
        end = date.fromisoformat(args.get('end', ''))
    else:
        start, end = today - timedelta(days=6 if preset == '7' else 29), today
    if end < start or (end - start).days > 730:
        raise ValueError('Tarih aralığı en fazla 731 gün olabilir ve başlangıç bitişten sonra olamaz.')
    return start, end


def report(connection, args, ad_id=None):
    start, end = date_range(args)
    conditions, values = ['1=1'], []
    for field in ('campaign_id', 'category', 'location'):
        if args.get(field):
            conditions.append('a.' + field + '=?')
            values.append(args[field])
    if ad_id is not None:
        conditions.append('a.id=?')
        values.append(ad_id)
    where = ' AND '.join(conditions)
    ads = [dict(row) for row in connection.execute(f'''SELECT a.*,c.name campaign_name FROM ads a
        LEFT JOIN campaigns c ON c.id=a.campaign_id WHERE {where} ORDER BY a.code''', values)]
    hours = list(connection.execute(f'''SELECT o.ad_id,o.hour,o.count FROM openings o JOIN ads a ON a.id=o.ad_id
        WHERE {where} AND o.hour>=? AND o.hour<? ORDER BY o.hour''',
        values + [start.isoformat(), (end + timedelta(days=1)).isoformat()]))
    conversions = {r['ad_id']: dict(r) for r in connection.execute(f'''SELECT x.ad_id,
        SUM(messages) messages,SUM(calls) calls,SUM(meetings) meetings,SUM(registrations) registrations
        FROM conversions x JOIN ads a ON a.id=x.ad_id WHERE {where} AND day BETWEEN ? AND ? GROUP BY x.ad_id''',
        values + [start.isoformat(), end.isoformat()])}
    days = {(start + timedelta(days=i)).isoformat(): 0 for i in range((end - start).days + 1)}
    hourly, weekdays, counts = [0] * 24, [0] * 7, {}
    for row in hours:
        day = row['hour'][:10]
        days[day] += row['count']
        hourly[int(row['hour'][11:])] += row['count']
        weekdays[date.fromisoformat(day).weekday()] += row['count']
        counts[row['ad_id']] = counts.get(row['ad_id'], 0) + row['count']
    grouped = {'locations': {}, 'campaigns': {}}
    for ad in ads:
        ad['openings'] = counts.get(ad['id'], 0)
        ad.update(conversions.get(ad['id'], dict(messages=0, calls=0, meetings=0, registrations=0)))
        ad['message_rate'] = ad['messages'] / ad['openings'] * 100 if ad['openings'] else None
        ad['registration_rate'] = ad['registrations'] / ad['openings'] * 100 if ad['openings'] else None
        ad['acquisition_cost'] = ad['cost_cents'] / 100 / ad['registrations'] if ad['registrations'] else None
        ad['currently_active'] = is_active(ad)
        for key, name in (('locations', ad['location'] or 'Konum girilmedi'), ('campaigns', ad['campaign_name'] or 'Kampanyasız')):
            grouped[key][name] = grouped[key].get(name, 0) + ad['openings']
    total = sum(counts.values())
    cost = sum(ad['cost_cents'] for ad in ads) / 100
    today = now().date()
    # Summary rolling figures use the same ad filters, independent of selected chart interval.
    rolling = {}
    for key, first, last in [('all', '0001-01-01', '9999-12-31'), ('today', today.isoformat(), (today+timedelta(days=1)).isoformat()),
                             ('seven', (today-timedelta(days=6)).isoformat(), (today+timedelta(days=1)).isoformat()),
                             ('thirty', (today-timedelta(days=29)).isoformat(), (today+timedelta(days=1)).isoformat())]:
        rolling[key] = connection.execute(f'''SELECT COALESCE(SUM(o.count),0) FROM openings o JOIN ads a ON a.id=o.ad_id
            WHERE {where} AND o.hour>=? AND o.hour<?''', values+[first,last]).fetchone()[0]
    ranking = sorted(ads, key=lambda x: (-x['openings'], x['code']))
    return dict(start=start.isoformat(), end=end.isoformat(), ads=ads, total=total, cost=cost,
                per_opening=cost/total if total else None, rolling=rolling,
                active=sum(bool(a['currently_active']) for a in ads),
                best=ranking[0] if ranking and ranking[0]['openings'] else None,
                charts=[('Günlük etkileşim', list(days.items())),
                        ('Saatlik yoğunluk', [(f'{h:02}:00', n) for h,n in enumerate(hourly)]),
                        ('Haftanın günleri', list(zip(['Pzt','Sal','Çar','Per','Cum','Cmt','Paz'],weekdays))),
                        ('Reklam performansı', [(a['code'],a['openings']) for a in ranking]),
                        ('En başarılı billboardlar', [(a['code'],a['openings']) for a in ranking if a['category']=='Billboard'][:11]),
                        ('Konum bazlı performans', sorted(grouped['locations'].items(),key=lambda x:-x[1])),
                        ('Kampanya bazlı performans', sorted(grouped['campaigns'].items(),key=lambda x:-x[1]))])
