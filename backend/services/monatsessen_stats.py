"""Aggregierte Statistiken für vergangene Monatsessen (Events-Index Tab Statistiken)."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from statistics import mean
from typing import Any

from sqlalchemy import and_, func, or_

from backend.models.event import Event, EventType, EventAudience
from backend.extensions import db
from backend.models.member import Member
from backend.models.participation import Participation, Esstyp
from backend.models.rating import EventRating

_SHORT_MONTHS_DE = (
    'Jan', 'Feb', 'Mrz', 'Apr', 'Mai', 'Jun',
    'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez',
)


def _member_eligible_for_event(member: Member, event: Event) -> bool:
    if not member.is_active or not event.is_visible_to(member):
        return False
    if member.beitritt and event.datum.date() < member.beitritt:
        return False
    return True


def _event_restaurant_label(event: Event) -> str:
    return (event.restaurant or event.place_name or '').strip() or '—'


def _homepage_for_restaurant_label(past_ms: list[Event], label: str) -> str | None:
    """Neuestes Event mit gleichem Restaurant-Label: Website bevorzugt `place_website`, sonst `website`."""
    matching = [e for e in past_ms if _event_restaurant_label(e) == label]
    matching.sort(key=lambda e: e.datum, reverse=True)
    for e in matching:
        u = (e.place_website or e.website or '').strip()
        if u:
            return u
    return None


def _meta_for_restaurant_label(past_ms: list[Event], label: str) -> tuple[str | None, str | None]:
    """Nimmt das neueste Event je Restaurant-Label und liefert Küche + Adresse für Suche/Anzeige."""
    matching = [e for e in past_ms if _event_restaurant_label(e) == label]
    matching.sort(key=lambda e: e.datum, reverse=True)
    if not matching:
        return None, None
    ev = matching[0]
    cuisine = (ev.kueche or '').strip() or None
    address = (ev.place_address or '').strip() or None
    return cuisine, address


def _latest_event_for_restaurant_label(past_ms: list[Event], label: str) -> Event | None:
    matching = [e for e in past_ms if _event_restaurant_label(e) == label]
    if not matching:
        return None
    return max(matching, key=lambda e: e.datum)


def _landing_hitlist_sort_key(row: dict[str, Any]) -> tuple:
    """Mit Bewertung zuerst (nach Ø absteigend), sonst nach letztem Besuch."""
    avg = row.get('overall_avg')
    latest: datetime = row['_latest_datum']
    name = row.get('restaurant') or ''
    ts = latest.timestamp()
    if avg is not None:
        return (0, -float(avg), -ts, name)
    return (1, -ts, name)


def get_landing_extras(now: datetime) -> dict[str, Any]:
    """Letztes besuchtes Restaurant (Monatsessen) und Datum des nächsten Monatsessens für die Landingpage."""
    last_ev = (
        Event.query.filter(
            Event.published.is_(True),
            Event.audience == EventAudience.ALL,
            Event.event_typ == EventType.MONATSESSEN,
            Event.datum < now,
            or_(
                and_(Event.restaurant.isnot(None), Event.restaurant != ''),
                and_(Event.place_name.isnot(None), Event.place_name != ''),
            ),
        )
        .order_by(Event.datum.desc())
        .first()
    )
    last_restaurant = _event_restaurant_label(last_ev) if last_ev else None

    next_ms = (
        Event.query.filter(
            Event.published.is_(True),
            Event.audience == EventAudience.ALL,
            Event.event_typ == EventType.MONATSESSEN,
            Event.datum >= now,
        )
        .order_by(Event.datum.asc())
        .first()
    )
    next_essen_date = None
    next_essen_restaurant = None
    if next_ms:
        month_idx = max(1, min(12, next_ms.datum.month)) - 1
        month_short = _SHORT_MONTHS_DE[month_idx]
        next_essen_date = f"{next_ms.datum.day:02d}. {month_short} {next_ms.datum.year % 100:02d}"
        next_essen_restaurant = (next_ms.restaurant or next_ms.place_name or '').strip() or 'TBD'

    return {
        'last_restaurant': last_restaurant,
        'next_essen_date': next_essen_date,
        'next_essen_restaurant': next_essen_restaurant,
    }


_HITLIST_SORT_KEYS = frozenset({'rating', 'recent', 'name'})


def get_landing_restaurant_table(
    now: datetime,
    page: int = 1,
    per_page: int = 10,
    query: str | None = None,
    sort: str | None = None,
) -> tuple[list[dict[str, Any]], int, int, int, int]:
    """
    Öffentliche Landing-Hitlist: alle Monatsessen-Restaurants bis einschliesslich heute,
    ausser Events mit deaktivierten Bewertungen (allow_ratings=False).

    Rückgabe: (page_rows, filtered_total, total_pages, page, baseline_total)
    baseline_total = Anzahl Einträge vor Textsuche (für Hero „Restaurant-Count“).

    ``sort``: ``rating`` (Standard, Ø absteigend), ``recent`` (zuletzt besucht zuerst), ``name`` (A-Z).
    """
    today = now.date()
    past_ms: list[Event] = (
        Event.query.filter(
            Event.published.is_(True),
            Event.audience == EventAudience.ALL,
            Event.event_typ == EventType.MONATSESSEN,
            Event.allow_ratings.is_(True),
            func.date(Event.datum) <= today,
            or_(
                and_(Event.restaurant.isnot(None), Event.restaurant != ''),
                and_(Event.place_name.isnot(None), Event.place_name != ''),
            ),
        )
        .order_by(Event.datum.asc())
        .all()
    )
    if not past_ms:
        return [], 0, 1, 1, 0

    event_ids = [e.id for e in past_ms]
    ratings_rows: list[EventRating] = EventRating.query.filter(
        EventRating.event_id.in_(event_ids)
    ).all()
    event_to_restaurant_label: dict[int, str] = {
        ev.id: _event_restaurant_label(ev) for ev in past_ms
    }
    restaurant_rating_vals: dict[str, list[float]] = defaultdict(list)
    for row in ratings_rows:
        eid = row.event_id
        label = event_to_restaurant_label.get(eid, '—')
        restaurant_rating_vals[label].append(float(row.average_rating))

    labels = sorted({_event_restaurant_label(e) for e in past_ms})

    rows_full: list[dict[str, Any]] = []
    for label in labels:
        latest_ev = _latest_event_for_restaurant_label(past_ms, label)
        if not latest_ev:
            continue
        ovs = restaurant_rating_vals.get(label, [])
        overall_avg = round(mean(ovs), 1) if ovs else None
        cuisine, address = _meta_for_restaurant_label(past_ms, label)
        ort = (latest_ev.place_locality or '').strip() or None
        rows_full.append(
            {
                'restaurant': label,
                'ort': ort,
                'overall_avg': overall_avg,
                'homepage': _homepage_for_restaurant_label(past_ms, label),
                'kueche': cuisine,
                'adresse': address,
                'besucht_am': latest_ev.display_date,
                '_latest_datum': latest_ev.datum,
            }
        )

    baseline_total = len(rows_full)

    sort_key = (sort or 'rating').strip().lower()
    if sort_key not in _HITLIST_SORT_KEYS:
        sort_key = 'rating'

    qn = (query or "").strip().lower()
    if qn:

        def _row_matches(row: dict[str, Any]) -> bool:
            hay = (
                f"{row.get('restaurant') or ''} "
                f"{row.get('ort') or ''} "
                f"{row.get('kueche') or ''} "
                f"{row.get('adresse') or ''} "
                f"{row.get('besucht_am') or ''}"
            ).lower()
            return qn in hay

        rows_full = [r for r in rows_full if _row_matches(r)]

    if sort_key == 'recent':
        rows_full.sort(
            key=lambda r: (
                -float(r['_latest_datum'].timestamp()),
                (r.get('restaurant') or '').lower(),
            )
        )
    elif sort_key == 'name':
        rows_full.sort(key=lambda r: (r.get('restaurant') or '').lower())
    else:
        rows_full.sort(key=_landing_hitlist_sort_key)

    for r in rows_full:
        r.pop('_latest_datum', None)

    total = len(rows_full)
    total_pages = max(1, (total + per_page - 1) // per_page) if total > 0 else 1
    page = max(1, min(page, total_pages))
    start = (page - 1) * per_page
    page_rows = rows_full[start : start + per_page]
    return page_rows, total, total_pages, page, baseline_total


def _organizer_spirit_rufname(member: Member | None) -> str:
    if member is None:
        return '—'
    return member.display_spirit_rufname


def get_monatsessen_statistics(
    *,
    now: datetime,
    season_year: int | None,
    organizer_id: int | None,
    current_member_id: int,
) -> dict[str, Any] | None:
    """
    Liefert Kontext für Tab Statistiken (nur Monatsessen, Filter Jahr/Organisator).
    Rückgabe None, wenn keine vergangenen Monatsessen im Filter.
    """
    # Nur wirklich vergangene Events berücksichtigen:
    # Alles ab heutigem Kalendertag (inkl. heute) gilt als kommend und bleibt draußen.
    today_start = datetime.combine(now.date(), datetime.min.time())

    q = (
        Event.query.filter(
            Event.published.is_(True),
            Event.event_typ == EventType.MONATSESSEN,
            Event.datum < today_start,
        )
        .order_by(Event.datum.asc())
    )
    if season_year is not None:
        q = q.filter(Event.season == season_year)
    if organizer_id is not None:
        q = q.filter(Event.organisator_id == organizer_id)

    viewer = db.session.get(Member, current_member_id)
    if viewer is None or not viewer.is_active:
        return None
    past_ms: list[Event] = Event.apply_audience_filter(q, viewer).all()
    if not past_ms:
        return None

    event_ids = [e.id for e in past_ms]
    parts: list[Participation] = (
        Participation.query.filter(Participation.event_id.in_(event_ids)).all()
    )
    part_map: dict[tuple[int, int], Participation] = {
        (p.event_id, p.member_id): p for p in parts
    }
    parts_by_event: dict[int, list[Participation]] = defaultdict(list)
    for p in parts:
        parts_by_event[p.event_id].append(p)

    ratings_rows: list[EventRating] = EventRating.query.filter(
        EventRating.event_id.in_(event_ids)
    ).all()
    event_to_restaurant_label: dict[int, str] = {
        ev.id: _event_restaurant_label(ev) for ev in past_ms
    }
    ratings_by_event: dict[int, list[float]] = defaultdict(list)
    restaurant_rating_vals: dict[str, dict[str, list[float]]] = defaultdict(
        lambda: {'food': [], 'drinks': [], 'service': [], 'overall': []}
    )
    # F8 (UX-2): Events mit «Bewertungen aus» zaehlen in keiner Bewertungsauswertung
    rating_event_ids = {ev.id for ev in past_ms if ev.allow_ratings}
    for row in ratings_rows:
        eid = row.event_id
        if eid not in rating_event_ids:
            continue
        ratings_by_event[eid].append(float(row.average_rating))
        label = event_to_restaurant_label.get(eid, '—')
        b = restaurant_rating_vals[label]
        b['food'].append(float(row.food_rating))
        # UX-2 F7: «Keine Angabe» zaehlt nicht
        if row.drinks_rating is not None:
            b['drinks'].append(float(row.drinks_rating))
        if row.service_rating is not None:
            b['service'].append(float(row.service_rating))
        b['overall'].append(float(row.average_rating))

    active_members: list[Member] = Member.query.filter_by(is_active=True).all()
    member_by_id = {m.id: m for m in active_members}

    # Ø Teilnahmequote je Monatsessen (Mittel der Event-Quoten)
    event_participation_rates: list[float] = []
    for ev in past_ms:
        eligible = [m for m in active_members if _member_eligible_for_event(m, ev)]
        if not eligible:
            continue
        confirmed = 0
        for m in eligible:
            p = part_map.get((ev.id, m.id))
            if p and p.billbro_attending:
                confirmed += 1
        event_participation_rates.append(100.0 * confirmed / len(eligible))
    avg_ms_participation_pct = (
        mean(event_participation_rates) if event_participation_rates else 0.0
    )

    # Monatsessen mit BillBro-Daten (z. B. Rechnung, Schätzung, berechneter Anteil)
    count_billbro_monatsessen = 0
    for ev in past_ms:
        event_parts = parts_by_event.get(ev.id, [])
        has_billbro_data = (
            ev.rechnungsbetrag_rappen is not None
            or any(
                (p.guess_bill_amount_rappen is not None)
                or (p.calculated_share_rappen is not None)
                for p in event_parts
            )
        )
        if has_billbro_data:
            count_billbro_monatsessen += 1

    # Ø Kosten pro Person (alle erfassten Anteile, teilnahme=True)
    share_rappen_values = [
        p.calculated_share_rappen
        for p in parts
        if p.billbro_attending and p.calculated_share_rappen is not None
    ]
    avg_share_chf = (
        mean(share_rappen_values) / 100.0 if share_rappen_values else None
    )

    # Ø Trinkgeld %
    tip_pcts: list[float] = []
    for ev in past_ms:
        if (
            ev.rechnungsbetrag_rappen
            and ev.rechnungsbetrag_rappen > 0
            and ev.trinkgeld_rappen is not None
        ):
            tip_pcts.append(100.0 * ev.trinkgeld_rappen / ev.rechnungsbetrag_rappen)
    avg_tip_pct = mean(tip_pcts) if tip_pcts else None

    current_member = member_by_id.get(current_member_id)
    eligible_for_user = (
        [e for e in past_ms if current_member and _member_eligible_for_event(current_member, e)]
        if current_member
        else []
    )
    user_confirmed = 0
    for e in eligible_for_user:
        p = part_map.get((e.id, current_member_id))
        if p and p.billbro_attending:
            user_confirmed += 1
    user_participation_pct = (
        100.0 * user_confirmed / len(eligible_for_user) if eligible_for_user else 0.0
    )

    esstyp_counts = {Esstyp.ALLIN: 0, Esstyp.NORMAL: 0, Esstyp.SPARSAM: 0}
    user_share_rappen: list[int] = []
    for e in past_ms:
        p = part_map.get((e.id, current_member_id))
        if not p or not p.billbro_attending:
            continue
        if p.esstyp is not None and p.esstyp in esstyp_counts:
            esstyp_counts[p.esstyp] += 1
        if p.calculated_share_rappen is not None:
            user_share_rappen.append(p.calculated_share_rappen)
    user_avg_pay_chf = (
        mean(user_share_rappen) / 100.0 if user_share_rappen else None
    )

    kuechen = Counter()
    for ev in past_ms:
        k = (ev.kueche or '').strip()
        if k:
            kuechen[k] += 1
    top_kueche = kuechen.most_common(1)[0][0] if kuechen else None

    # Rekorde: Ø-Anteil pro Event
    def _event_avg_share_rappen(ev: Event) -> float | None:
        vals = [
            p.calculated_share_rappen
            for p in part_map.values()
            if p.event_id == ev.id
            and p.billbro_attending
            and p.calculated_share_rappen is not None
        ]
        if not vals:
            return None
        return float(mean(vals))

    event_avgs: list[tuple[Event, float]] = []
    for ev in past_ms:
        a = _event_avg_share_rappen(ev)
        if a is not None:
            event_avgs.append((ev, a))

    expensive = min(event_avgs, key=lambda t: -t[1]) if event_avgs else None
    cheapest = min(event_avgs, key=lambda t: t[1]) if event_avgs else None

    max_tip_event: Event | None = None
    max_tip_rappen = 0
    for ev in past_ms:
        if ev.trinkgeld_rappen is None:
            continue
        if ev.trinkgeld_rappen > max_tip_rappen:
            max_tip_rappen = ev.trinkgeld_rappen
            max_tip_event = ev
    if max_tip_rappen <= 0:
        max_tip_event = None

    event_overall_avgs: list[tuple[Event, float]] = []
    for ev in past_ms:
        xs = ratings_by_event.get(ev.id)
        if not xs:
            continue
        event_overall_avgs.append((ev, float(mean(xs))))

    record_best_rated: dict[str, Any] | None = None
    record_worst_rated: dict[str, Any] | None = None
    if len(event_overall_avgs) >= 2:
        best_ev, best_avg = max(event_overall_avgs, key=lambda t: t[1])
        worst_ev, worst_avg = min(event_overall_avgs, key=lambda t: t[1])
        record_best_rated = {
            'restaurant': _event_restaurant_label(best_ev),
            'overall_avg': round(best_avg, 1),
        }
        record_worst_rated = {
            'restaurant': _event_restaurant_label(worst_ev),
            'overall_avg': round(worst_avg, 1),
        }

    # Charts: Teilnahmequote je Member
    member_chart: list[dict[str, Any]] = []
    for m in active_members:
        el = [e for e in past_ms if _member_eligible_for_event(m, e)]
        if not el:
            continue
        att = sum(
            1
            for e in el
            if (part_map.get((e.id, m.id)) and part_map[(e.id, m.id)].billbro_attending)
        )
        pct = 100.0 * att / len(el)
        member_chart.append(
            {
                'id': m.id,
                'label': m.display_name_with_spirit,
                'rate': round(pct, 1),
            }
        )
    member_chart.sort(key=lambda x: x['rate'], reverse=True)

    # Ø Kosten je Organisator (Mittel der Event-Durchschnittsanteile)
    org_avgs: dict[int, list[float]] = defaultdict(list)
    for ev, avg_r in event_avgs:
        org_avgs[ev.organisator_id].append(avg_r / 100.0)
    organizer_chart: list[dict[str, Any]] = []
    for oid, chfs in org_avgs.items():
        om = member_by_id.get(oid)
        organizer_chart.append(
            {
                'id': oid,
                'label': om.display_name_with_spirit if om else f'#{oid}',
                'avg_chf': round(mean(chfs), 2),
            }
        )
    organizer_chart.sort(key=lambda x: x['avg_chf'], reverse=True)

    # Verlauf: Ø Anteil pro Monatsessen mit BillBro-Daten + Gesamtdurchschnitt als Referenzlinie
    share_trend_labels: list[str] = []
    share_trend_values: list[float] = []
    share_trend_restaurants: list[str] = []
    overall_avg_share_chf = round(mean([avg_r / 100.0 for _, avg_r in event_avgs]), 2) if event_avgs else None
    for ev, avg_r in sorted(event_avgs, key=lambda t: t[0].datum):
        date_label = ev.datum.strftime('%d.%m.%y')
        restaurant_label = (ev.restaurant or ev.place_name or '').strip() or 'Monatsessen'
        share_trend_labels.append(date_label)
        share_trend_values.append(round(avg_r / 100.0, 2))
        share_trend_restaurants.append(restaurant_label)

    # Restaurant-Tabelle (alle mit mind. einer Bewertung; Sortierung/Top 10 im Client)
    restaurant_ratings_rows: list[dict[str, Any]] = []
    for label, b in restaurant_rating_vals.items():
        if not b['overall']:
            continue
        restaurant_ratings_rows.append(
            {
                'restaurant': label,
                'overall_avg': round(mean(b['overall']), 2),
                'food_avg': round(mean(b['food']), 2),
                'drinks_avg': round(mean(b['drinks']), 2) if b['drinks'] else None,
                'service_avg': round(mean(b['service']), 2) if b['service'] else None,
                'count': len(b['overall']),
            }
        )
    restaurant_ratings_rows.sort(key=lambda x: (-x['overall_avg'], x['restaurant']))

    # Ø Gesamtbewertung je Organisator (Mittel der Event-Durchschnitte, nur Events mit Ratings)
    org_event_overall: dict[int, list[float]] = defaultdict(list)
    for ev in past_ms:
        xs = ratings_by_event.get(ev.id)
        if not xs:
            continue
        org_event_overall[ev.organisator_id].append(float(mean(xs)))
    organizer_rating_chart: list[dict[str, Any]] = []
    for oid, ev_avgs in org_event_overall.items():
        om = member_by_id.get(oid)
        organizer_rating_chart.append(
            {
                'label': om.display_name_with_spirit if om else f'#{oid}',
                'avg': round(mean(ev_avgs), 2),
            }
        )
    organizer_rating_chart.sort(key=lambda x: -x['avg'])

    # Küchen: alle Küchen als absolute Häufigkeit (keine Top-N-Kürzung)
    kitchen_labels: list[str] = []
    kitchen_values: list[int] = []
    if kuechen:
        for name, cnt in kuechen.most_common():
            kitchen_labels.append(name)
            kitchen_values.append(cnt)

    charts_payload = {
        'memberParticipation': {
            'labels': [x['label'] for x in member_chart],
            'values': [x['rate'] for x in member_chart],
        },
        'organizerCost': {
            'labels': [x['label'] for x in organizer_chart],
            'values': [x['avg_chf'] for x in organizer_chart],
        },
        'organizerRatings': {
            'labels': [x['label'] for x in organizer_rating_chart],
            'values': [x['avg'] for x in organizer_rating_chart],
        },
        'avgShareTrend': {
            'labels': share_trend_labels,
            'values': share_trend_values,
            'restaurants': share_trend_restaurants,
            'overallAvg': overall_avg_share_chf,
        },
        'restaurantRatings': restaurant_ratings_rows,
        'kitchens': {'labels': kitchen_labels, 'values': kitchen_values},
    }

    return {
        'count_past_monatsessen': len(past_ms),
        'count_billbro_monatsessen': count_billbro_monatsessen,
        'avg_ms_participation_pct': int(round(avg_ms_participation_pct)),
        'avg_share_chf': int(round(avg_share_chf)) if avg_share_chf is not None else None,
        'avg_tip_pct': round(avg_tip_pct, 1) if avg_tip_pct is not None else None,
        'user_confirmed': user_confirmed,
        'user_eligible_count': len(eligible_for_user),
        'user_participation_pct': int(round(user_participation_pct)),
        'user_esstyp_allin': esstyp_counts[Esstyp.ALLIN],
        'user_esstyp_normal': esstyp_counts[Esstyp.NORMAL],
        'user_esstyp_sparsam': esstyp_counts[Esstyp.SPARSAM],
        'user_avg_pay_chf': int(round(user_avg_pay_chf)) if user_avg_pay_chf is not None else None,
        'top_kueche': top_kueche,
        'record_expensive': (
            {
                'avg_chf': round(expensive[1] / 100.0, 2),
                'restaurant': _event_restaurant_label(expensive[0]),
                'organizer': _organizer_spirit_rufname(
                    member_by_id.get(expensive[0].organisator_id)
                ),
            }
            if expensive
            else None
        ),
        'record_cheapest': (
            {
                'avg_chf': round(cheapest[1] / 100.0, 2),
                'restaurant': _event_restaurant_label(cheapest[0]),
                'organizer': _organizer_spirit_rufname(
                    member_by_id.get(cheapest[0].organisator_id)
                ),
            }
            if cheapest
            else None
        ),
        'record_max_tip': (
            {
                'chf': round(max_tip_rappen / 100.0, 2),
                'restaurant': _event_restaurant_label(max_tip_event),
                'overall_avg': (
                    round(mean(ratings_by_event[max_tip_event.id]), 1)
                    if ratings_by_event.get(max_tip_event.id)
                    else None
                ),
            }
            if max_tip_event
            else None
        ),
        'record_best_rated': record_best_rated,
        'record_worst_rated': record_worst_rated,
        'charts_json': charts_payload,
        # Rohlisten fuer die HTML-Balken (UX-2, Musterseite Abschnitt 11)
        'member_rates': member_chart,
        'organizer_costs': organizer_chart,
        'organizer_ratings': organizer_rating_chart,
        'restaurant_ratings': restaurant_ratings_rows,
        'kitchen_counts': [
            {'label': name, 'count': cnt} for name, cnt in zip(kitchen_labels, kitchen_values)
        ],
        'user_participation_rank': next(
            (
                1 + sum(1 for x in member_chart if x['rate'] > row['rate'])
                for row in member_chart
                if row['id'] == current_member_id
            ),
            None,
        ),
        'member_rates_count': len(member_chart),
    }
