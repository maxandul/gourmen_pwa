from backend.models.participation import is_billbro_attending
from collections import defaultdict
from datetime import datetime

from markupsafe import Markup, escape
from sqlalchemy.orm import joinedload

from backend.models.participation import Participation
from backend.models.event import Event, GGL_EVENT_TYPES
from backend.models.member import Member
from backend.extensions import db

class GGLService:
    """GGL (Gourmen Guessing League) service for points calculation and ranking"""

    # Teilnahmepunkte je gewertetem Tipp, ab der genannten Saison (Entscheid 18.12.2026:
    # ab Saison 2027, zusaetzlich zu den Platzpunkten N bis 1). Der Wert x ist noch offen
    # (erst Gruppengroessen 2026 ansehen); bis dahin kein Eintrag, also 0. Beispiel: {2027: 5}.
    PARTICIPATION_POINTS_FROM_SEASON: dict[int, int] = {}

    @classmethod
    def participation_points(cls, season):
        """Teilnahmepunkte fuer eine Saison: Wert der letzten Regel mit Start <= Saison."""
        if season is None:
            return 0
        starts = [start for start in cls.PARTICIPATION_POINTS_FROM_SEASON if start <= season]
        return cls.PARTICIPATION_POINTS_FROM_SEASON[max(starts)] if starts else 0

    @classmethod
    def project_points(cls, participations, invoice, season=None):
        """Pure projection: zero difference wins, ties share the average rank.

        Punkte = Platzpunkte (N - Rang + 1) plus Teilnahmepunkte der Saison.
        """
        bonus = cls.participation_points(season)
        if type(invoice) is not int or invoice <= 0:
            raise ValueError('Gültige Restaurantrechnung für GGL erforderlich.')
        result = {p.id: dict(diff_amount_rappen=None, rank=None, points=None) for p in participations}
        ranked = []
        for part in participations:
            guess = part.guess_bill_amount_rappen
            if not is_billbro_attending(part) or guess is None:
                continue
            if type(guess) is not int or guess < 0:
                raise ValueError('Historische Schätzung ist ungültig. Zuerst klären.')
            difference = abs(guess - invoice)
            result[part.id]['diff_amount_rappen'] = difference
            ranked.append((difference, part.member_id, part.id))
        ranked.sort()
        start = 0
        while start < len(ranked):
            end = start + 1
            while end < len(ranked) and ranked[end][0] == ranked[start][0]:
                end += 1
            rank = (start + end + 1) / 2
            for _, _, part_id in ranked[start:end]:
                result[part_id].update(rank=rank, points=len(ranked) - rank + 1 + bonus)
            start = end
        return result

    @classmethod
    def calculate_event_points(cls, event_id):
        """Legacy first-invoice caller; correction applies the pure projection itself."""
        event = db.session.get(Event, event_id)
        parts = Participation.query.filter_by(event_id=event_id).all()
        projected = cls.project_points(parts, event.rechnungsbetrag_rappen, season=event.season)
        for part in parts:
            for field, value in projected[part.id].items():
                setattr(part, field, value)
        db.session.commit()
        return sorted((p for p in parts if p.rank is not None), key=lambda p: (p.rank, p.member_id))

    @staticmethod
    def scored_participations_query(season_year):
        """Gemeinsamer Wertungsbestand aller GGL-Ansichten (Entscheid 18.12.2026, A-022/A-040).

        Es zaehlen nur Monatsessen mit erfasster Restaurantrechnung und nur Tipps
        mit vergebenen Punkten. Ein zurueckgesetztes oder spaeter zu einem anderen
        Typ umgestelltes Event zaehlt nicht mehr; gespeicherte Werte bleiben, wie sie sind.
        """
        return (
            db.session.query(Participation)
            .join(Event, Participation.event_id == Event.id)
            .filter(
                Event.season == season_year,
                Event.event_typ.in_(GGL_EVENT_TYPES),
                Event.rechnungsbetrag_rappen.isnot(None),
                Participation.billbro_attending.is_(True),
                Participation.guess_bill_amount_rappen.isnot(None),
                Participation.points.isnot(None),
            )
        )

    @staticmethod
    def get_season_ranking(season_year):
        """Saison-Rangliste: Gesamtpunkte, bei Gleichstand Ø Punkte je Event (beides absteigend).

        Gleicher Rang nur bei gleichen Punkten und gleichem Schnitt (Entscheid 18.12.2026).
        Aufgefuehrt sind alle, die in der Saison Punkte erhalten haben, auch spaeter
        ausgetretene Mitglieder (F8), dazu alle aktiven Mitglieder ohne Wertung.
        """
        member_points = defaultdict(list)
        member_diffs = defaultdict(list)
        for participation in GGLService.scored_participations_query(season_year).all():
            member_points[participation.member_id].append(participation.points)
            if participation.diff_amount_rappen is not None:
                member_diffs[participation.member_id].append(participation.diff_amount_rappen)

        member_ids = set(member_points)
        member_ids.update(m.id for m in Member.query.filter_by(is_active=True).all())
        season_stats = []
        for member_id in sorted(member_ids):
            points_list = member_points.get(member_id, [])
            total_points = sum(points_list)
            participation_count = len(points_list)
            avg_points = total_points / participation_count if participation_count > 0 else 0
            diffs_list = member_diffs.get(member_id, [])
            avg_diff_rappen = sum(diffs_list) / len(diffs_list) if diffs_list else 0

            season_stats.append({
                'member_id': member_id,
                'total_points': total_points,
                'participation_count': participation_count,
                'avg_points': avg_points,
                'avg_diff_rappen': avg_diff_rappen,
                'events_ranked': participation_count,
            })

        season_stats.sort(key=lambda x: (x['total_points'], x['avg_points']), reverse=True)

        # Tie-aware Ranking: gleiche (Punkte, ØPkt) => gleicher Rang
        prev_key = None
        current_rank = 1
        for i, stats in enumerate(season_stats):
            key = (stats['total_points'], stats['avg_points'])
            if prev_key is not None and key != prev_key:
                current_rank = i + 1
            stats['rank'] = current_rank
            prev_key = key

        return season_stats

    @staticmethod
    def get_member_rank(member_id, season_year, ranking=None):
        """Rang aus der Saisontabelle (A-032): Dashboard und Performance zeigen denselben Wert."""
        ranking = GGLService.get_season_ranking(season_year) if ranking is None else ranking
        return next((row['rank'] for row in ranking if row['member_id'] == member_id), None)

    @staticmethod
    def count_season_ggl_events(season_year, *, occurred_before=None):
        """Monatsessen der Saison (veroeffentlicht), optional nur bereits stattgefundene."""
        query = Event.query.filter(
            Event.season == season_year,
            Event.published == True,  # noqa: E712
            Event.event_typ.in_(GGL_EVENT_TYPES),
        )
        if occurred_before is not None:
            query = query.filter(Event.datum < occurred_before)
        return query.count()

    @staticmethod
    def _ggl_season_table_sort_key(row: dict) -> tuple:
        """Sortierschlüssel wie in get_season_ranking: Gesamtpunkte, dann ØPkt (absteigend)."""
        return (row['total_points'], row['avg_points'])

    @staticmethod
    def _ggl_leading_tie_group(ranking: list) -> list:
        """Alle Tabellenzeilen mit gleichem Schlüssel wie Platz 1 (echte Punktgleichheit inkl. Tie-Break)."""
        if not ranking:
            return []
        top_key = GGLService._ggl_season_table_sort_key(ranking[0])
        return [r for r in ranking if GGLService._ggl_season_table_sort_key(r) == top_key]

    @staticmethod
    def _ggl_next_rank_block_from_index(ranking: list, start: int) -> list:
        """Ab Index start: zusammenhängender Block gleicher (Punkte, ØPkt)."""
        if start >= len(ranking):
            return []
        nk = GGLService._ggl_season_table_sort_key(ranking[start])
        block = []
        for i in range(start, len(ranking)):
            if GGLService._ggl_season_table_sort_key(ranking[i]) == nk:
                block.append(ranking[i])
            else:
                break
        return block
    
    @staticmethod
    def get_member_season_stats(member_id, season_year):
        """Saisonwerte eines Mitglieds aus dem gemeinsamen Wertungsbestand."""
        participations = (
            GGLService.scored_participations_query(season_year)
            .filter(Participation.member_id == member_id)
            .all()
        )
        total_points = sum(p.points for p in participations)
        participation_count = len(participations)
        with_diff = [p.diff_amount_rappen for p in participations if p.diff_amount_rappen is not None]
        return {
            'member_id': member_id,
            'season': season_year,
            'total_points': total_points,
            'participation_count': participation_count,
            'avg_points': total_points / participation_count if participation_count else 0,
            'avg_diff_rappen': sum(with_diff) / len(with_diff) if with_diff else 0,
            'events_ranked': participation_count,
            'total_events_in_season': GGLService.count_season_ggl_events(season_year),
        }

    @staticmethod
    def get_current_season():
        """Get current season year"""
        return datetime.utcnow().year
    
    @staticmethod
    def get_available_seasons():
        """Get list of available seasons"""
        seasons = db.session.query(Event.season).distinct().order_by(Event.season.desc()).all()
        return [season[0] for season in seasons]
    
    @staticmethod
    def get_season_progression_data(season_year):
        """Verlauf je Monatsessen (Rennen) aus dem gemeinsamen Wertungsbestand.

        ``ranks`` enthaelt den gespeicherten Event-Rang (bei Gleichstand gemittelt)
        oder None, wenn das Mitglied an diesem Event nicht gewertet wurde.
        """
        empty = {'events': [], 'members': [], 'progression_data': {}}
        scored = (
            GGLService.scored_participations_query(season_year)
            .options(joinedload(Participation.event))
            .all()
        )
        if not scored:
            return empty

        events_with_points = sorted({p.event for p in scored}, key=lambda e: (e.datum, e.id))
        by_event = defaultdict(dict)
        for participation in scored:
            by_event[participation.event_id][participation.member_id] = participation

        member_ids = {p.member_id for p in scored}
        members = Member.query.filter(Member.id.in_(member_ids)).order_by(Member.id).all()
        progression_data = {
            member.id: {
                'member': {'id': member.id, 'label': member.display_spirit_rufname},
                'cumulative_points': [],
                'cumulative_signed_diff_rappen': [],
                'cumulative_abs_diff_rappen': [],
                'ranks': [],
            }
            for member in members
        }

        for event in events_with_points:
            event_rows = by_event[event.id]
            for member_id, series in progression_data.items():
                total = series['cumulative_points'][-1] if series['cumulative_points'] else 0
                signed = series['cumulative_signed_diff_rappen'][-1] if series['cumulative_signed_diff_rappen'] else 0
                absolute = series['cumulative_abs_diff_rappen'][-1] if series['cumulative_abs_diff_rappen'] else 0
                participation = event_rows.get(member_id)
                if participation is None:
                    series['ranks'].append(None)
                else:
                    event_signed = participation.guess_bill_amount_rappen - event.rechnungsbetrag_rappen
                    total += participation.points
                    signed += event_signed
                    absolute += abs(event_signed)
                    series['ranks'].append(participation.rank)
                series['cumulative_points'].append(total)
                series['cumulative_signed_diff_rappen'].append(signed)
                series['cumulative_abs_diff_rappen'].append(absolute)

        return {
            'events': events_with_points,
            'members': [{'id': m.id, 'label': m.display_spirit_rufname} for m in members],
            'progression_data': progression_data,
        }

    @staticmethod
    def _format_signed_chf_rappen(rappen: int) -> str:
        """Format signed Rappen as CHF with sign (e.g. +12.50 CHF / −3.40 CHF)."""
        if rappen is None:
            return ''
        sign = '−' if rappen < 0 else '+'
        body = f'{abs(rappen) / 100:.2f}'
        return f'{sign}{body} CHF'

    @staticmethod
    def _insight_val(val) -> Markup:
        """Hervorhebung für Kennzahlen im Insight-Panel (CSS: .metrics-insight-panel__value)."""
        return Markup(
            '<span class="metrics-insight-panel__value">'
            f'{escape(str(val))}'
            '</span>'
        )

    @staticmethod
    def _insight_abstand_line(prefix: str, name_phrase: str, n: int) -> Markup:
        """prefix: „Zum nächsten Rang“ oder „Zur Spitze“; name_phrase ohne HTML."""
        v = GGLService._insight_val
        if n == 1:
            return (
                Markup(prefix)
                + Markup(' (')
                + escape(name_phrase)
                + Markup(') fehlt dir ')
                + v(1)
                + Markup(' Punkt.')
            )
        return (
            Markup(prefix)
            + Markup(' (')
            + escape(name_phrase)
            + Markup(') fehlen dir ')
            + v(n)
            + Markup(' Punkte.')
        )

    @staticmethod
    def _insight_section(title: str, items: list[Markup]) -> Markup:
        """Überschrift + Fliesstext-Zeilen für das Performance-Insight-Panel."""
        if not items:
            return Markup('')
        out = (
            Markup('<section class="metrics-insight-panel__section">')
            + Markup('<h3 class="metrics-insight-panel__heading">')
            + escape(title)
            + Markup('</h3>')
        )
        for it in items:
            out += (
                Markup('<p class="metrics-insight-panel__item">')
                + it
                + Markup('</p>')
            )
        out += Markup('</section>')
        return out

    @staticmethod
    def _names_phrase(labels: list[str]) -> str:
        if not labels:
            return ''
        if len(labels) == 1:
            return labels[0]
        return ', '.join(labels[:-1]) + ' und ' + labels[-1]

    @staticmethod
    def _season_abs_diff_rows(season_year: int) -> list[Participation]:
        """Alle gewerteten Saison-Tipps (gemeinsamer Wertungsbestand)."""
        return (
            GGLService.scored_participations_query(season_year)
            .options(joinedload(Participation.event))
            .all()
        )

    @staticmethod
    def _abs_diff_rappen(p: Participation) -> int | None:
        ev = p.event
        if ev is None or ev.rechnungsbetrag_rappen is None:
            return None
        if p.guess_bill_amount_rappen is None:
            return None
        return abs(p.guess_bill_amount_rappen - ev.rechnungsbetrag_rappen)

    @staticmethod
    def get_member_performance_view_context(member_id: int, season_year: int) -> dict:
        """
        Kontext für die persönliche Performance-Ansicht (Rang, Abstände, Schätzungen).
        Nutzt dieselbe Sortierung wie get_season_ranking / Tab Tabelle: Punkte ↓, bei Gleichstand ØPkt ↓.
        """
        ranking = GGLService.get_season_ranking(season_year)
        leading = GGLService._ggl_leading_tie_group(ranking)
        leading_ids = {r['member_id'] for r in leading}

        member_stats = GGLService.get_member_season_stats(member_id, season_year)

        participations = (
            GGLService.scored_participations_query(season_year)
            .options(joinedload(Participation.event))
            .filter(Participation.member_id == member_id)
            .all()
        )

        if member_stats is None:
            user_points = 0
            user_idx = None
        else:
            user_points = member_stats['total_points'] or 0
            user_idx = next(
                (i for i, row in enumerate(ranking) if row['member_id'] == member_id),
                None,
            )

        max_points = ranking[0]['total_points'] if ranking else None
        in_leader_group = (
            member_stats is not None
            and (user_points or 0) > 0
            and member_id in leading_ids
        )

        member_ids = {row['member_id'] for row in ranking}
        members_by_id = {}
        if member_ids:
            for m in Member.query.filter(Member.id.in_(member_ids)).all():
                members_by_id[m.id] = m

        def _label(mid: int) -> str:
            m = members_by_id.get(mid)
            return m.display_spirit_rufname if m else '—'

        def _spitze_peer_labels() -> list[str]:
            return [_label(r['member_id']) for r in leading]

        ctx = {
            'has_participation': bool(member_stats and member_stats['participation_count']),
            'user_points': user_points,
            'rank': ranking[user_idx]['rank'] if user_idx is not None else None,
            'rank_total': len(ranking),
            'show_gap_above': False,
            'gap_above_points': None,
            'above_label': None,
            'show_equal_above': False,
            'equal_above_label': None,
            'show_gap_leader': False,
            'gap_leader_points': None,
            'leader_peer_labels': [],
            'show_lead_next_tier': False,
            'lead_next_tier_points': None,
            'next_tier_peer_labels': [],
            'best_signed_rappen': None,
            'worst_signed_rappen': None,
            'avg_signed_rappen': None,
            'best_diff_display': None,
            'worst_diff_display': None,
            'insight_paragraphs': [],
        }

        if not ranking:
            pass
        elif in_leader_group:
            k = len(leading)
            if k < len(ranking):
                nblock = GGLService._ggl_next_rank_block_from_index(ranking, k)
                if nblock:
                    gap_pts = leading[0]['total_points'] - nblock[0]['total_points']
                    if gap_pts > 0:
                        ctx['show_lead_next_tier'] = True
                        ctx['lead_next_tier_points'] = gap_pts
                        ctx['next_tier_peer_labels'] = [
                            _label(r['member_id']) for r in nblock
                        ]
        elif user_idx is not None and user_idx > 0:
            above_row = ranking[user_idx - 1]
            gap_a = above_row['total_points'] - user_points
            if gap_a > 0:
                ctx['show_gap_above'] = True
                ctx['gap_above_points'] = gap_a
                ctx['above_label'] = _label(above_row['member_id'])
            elif gap_a == 0:
                ctx['show_equal_above'] = True
                ctx['equal_above_label'] = _label(above_row['member_id'])
            # Zur Spitze nur, wenn die naechste Gruppe nicht schon die Spitze ist (Gleichstand).
            if max_points is not None and user_points < max_points and above_row['member_id'] not in leading_ids:
                ctx['show_gap_leader'] = True
                ctx['gap_leader_points'] = max_points - user_points
                ctx['leader_peer_labels'] = _spitze_peer_labels()
        else:
            if user_idx is None and max_points is not None and ranking:
                ctx['show_gap_leader'] = True
                ctx['gap_leader_points'] = max_points - user_points
                ctx['leader_peer_labels'] = _spitze_peer_labels()

        signed_pairs = []
        for p in participations:
            ev = p.event
            if ev is None or ev.rechnungsbetrag_rappen is None:
                continue
            s = p.guess_bill_amount_rappen - ev.rechnungsbetrag_rappen
            signed_pairs.append(s)

        if signed_pairs:
            by_abs = [(abs(s), s) for s in signed_pairs]
            _, best_s = min(by_abs, key=lambda x: x[0])
            _, worst_s = max(by_abs, key=lambda x: x[0])
            ctx['best_signed_rappen'] = best_s
            ctx['worst_signed_rappen'] = worst_s
            avg_sr = sum(signed_pairs) / len(signed_pairs)
            ctx['avg_signed_rappen'] = avg_sr
            ctx['best_diff_display'] = GGLService._format_signed_chf_rappen(best_s)
            ctx['worst_diff_display'] = GGLService._format_signed_chf_rappen(worst_s)

        ctx['insight_paragraphs'] = GGLService._build_performance_insight_paragraphs(
            ctx=ctx,
            member_stats=member_stats,
            participations=participations,
            season_year=season_year,
        )

        return ctx

    @staticmethod
    def _build_performance_insight_paragraphs(
        *,
        ctx: dict,
        member_stats,
        participations: list,
        season_year: int,
    ) -> list[Markup]:
        paragraphs: list[Markup] = []
        if member_stats is None:
            return paragraphs

        v = GGLService._insight_val

        # — Abstände —
        bits: list[Markup] = []
        if ctx.get('show_equal_above') and ctx.get('equal_above_label'):
            bits.append(
                Markup('Du bist gleichauf mit ')
                + v(ctx['equal_above_label'])
                + Markup('.')
            )
        if ctx.get('show_gap_above') and ctx.get('above_label') and ctx.get('gap_above_points'):
            bits.append(
                GGLService._insight_abstand_line(
                    'Zum nächsten Rang',
                    ctx['above_label'],
                    ctx['gap_above_points'],
                )
            )
        if ctx.get('show_gap_leader') and ctx.get('leader_peer_labels'):
            bits.append(
                GGLService._insight_abstand_line(
                    'Zur Spitze',
                    GGLService._names_phrase(ctx['leader_peer_labels']),
                    ctx['gap_leader_points'],
                )
            )
        if ctx.get('show_lead_next_tier') and ctx.get('next_tier_peer_labels'):
            bits.append(
                GGLService._insight_abstand_line(
                    'Zum nächsten Rang',
                    GGLService._names_phrase(ctx['next_tier_peer_labels']),
                    ctx['lead_next_tier_points'],
                )
            )
        if bits:
            paragraphs.append(
                GGLService._insight_section('Abstände', bits)
            )

        # — Schätz-Differenzen (beste / schlechteste Schätzung) —
        signed_pairs: list[int] = []
        for p in participations:
            ev = p.event
            if ev is None or ev.rechnungsbetrag_rappen is None:
                continue
            signed_pairs.append(p.guess_bill_amount_rappen - ev.rechnungsbetrag_rappen)

        if signed_pairs:
            by_abs = [(abs(s), s) for s in signed_pairs]
            _, best_s = min(by_abs, key=lambda x: x[0])
            _, worst_s = max(by_abs, key=lambda x: x[0])

            best_disp = GGLService._format_signed_chf_rappen(best_s)
            worst_disp = GGLService._format_signed_chf_rappen(worst_s)

            best_abs_r = abs(best_s)
            worst_abs_r = abs(worst_s)

            season_rows = GGLService._season_abs_diff_rows(season_year)
            all_abs_r = []
            for p in season_rows:
                ad = GGLService._abs_diff_rappen(p)
                if ad is not None:
                    all_abs_r.append(ad)
            all_abs_r.sort()

            def _rank_small(val: int) -> int:
                return 1 + sum(1 for x in all_abs_r if x < val)

            def _rank_large(val: int) -> int:
                return 1 + sum(1 for x in all_abs_r if x > val)

            n_all = len(all_abs_r)
            rb = _rank_small(best_abs_r) if n_all else None
            rw = _rank_large(worst_abs_r) if n_all else None

            if rb is not None and rb <= 3:
                if rb == 1:
                    best_tail = 'Damit hast du bisher die beste Schätzung — Nice!'
                elif rb == 2:
                    best_tail = 'Damit hast du bisher die zweitbeste Schätzung — Nice!'
                else:
                    best_tail = 'Damit hast du bisher die drittbeste Schätzung — Nice!'
            elif rb is not None and n_all:
                best_tail = f'Rang {rb} von {n_all}.'
            else:
                best_tail = ''

            if rw is not None and rw <= 3:
                if rw == 1:
                    worst_tail = 'Das ist bisher die schlechteste Schätzung — Buuh!'
                elif rw == 2:
                    worst_tail = 'Das ist bisher die zweitschlechteste Schätzung — Buuh!'
                else:
                    worst_tail = 'Das ist bisher die drittschlechteste Schätzung — Buuh!'
            elif rw is not None and n_all:
                worst_tail = (
                    f'Rang {rw} von {n_all} vom schlechtesten her '
                    f'(alle Schätzungen der Saison).'
                )
            else:
                worst_tail = ''

            guess_items: list[Markup] = [
                Markup('Deine beste Schätzung: ')
                + v(best_disp)
                + (Markup('. ') + escape(best_tail) if best_tail else Markup('.')),
                Markup('Deine schlechteste Schätzung: ')
                + v(worst_disp)
                + (Markup('. ') + escape(worst_tail) if worst_tail else Markup('.')),
            ]

            paragraphs.append(
                GGLService._insight_section('Schätz-Differenzen', guess_items)
            )

        # — Abschnitt Teilnahme —
        guessed_event_ids = {p.event_id for p in participations}
        now = datetime.utcnow()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        member_id = member_stats.get('member_id') if isinstance(member_stats, dict) else None
        # Nur bereits stattgefundene Events (wie in der laufenden Saison erwartet), nicht alle erfassten Termine.
        pub_events = (
            Event.query.filter(
                Event.season == season_year,
                Event.published == True,  # noqa: E712
                Event.event_typ.in_(GGL_EVENT_TYPES),
                Event.datum < now,
            )
            .order_by(Event.datum)
            .all()
        )
        occurred_ids = {e.id for e in pub_events}
        y_possible = len(pub_events)
        x_guess = len(guessed_event_ids & occurred_ids)

        # "Aufholjagd"-Events: angesetzte (publizierte) Events von heute bis Saisonende,
        # exklusive bereits explizit abgemeldeter Teilnahmen (teilnahme=False).
        upcoming_events = (
            Event.query.filter(
                Event.season == season_year,
                Event.published == True,  # noqa: E712
                Event.event_typ.in_(GGL_EVENT_TYPES),
                Event.datum >= today_start,
            )
            .order_by(Event.datum)
            .all()
        )
        remaining = 0
        if upcoming_events and member_id is not None:
            upcoming_ids = [e.id for e in upcoming_events]
            parts = Participation.query.filter(
                Participation.member_id == member_id,
                Participation.event_id.in_(upcoming_ids),
            ).all()
            parts_by_event_id = {p.event_id: p for p in parts}
            remaining = sum(
                1
                for e in upcoming_events
                if not (
                    parts_by_event_id.get(e.id) is not None
                    and parts_by_event_id[e.id].teilnahme is False
                )
            )

        if y_possible > 0:
            teil_items: list[Markup] = [
                Markup('Du hast an ')
                + v(x_guess)
                + Markup(' von ')
                + v(y_possible)
                + Markup(' Events dieser Saison mitgeschätzt.')
            ]
            if remaining == 1:
                teil_items.append(
                    Markup('Dir bleibt noch ')
                    + v(1)
                    + Markup(' Event für deine Aufholjagd.')
                )
            else:
                teil_items.append(
                    Markup('Dir bleiben noch ')
                    + v(remaining)
                    + Markup(' Events für deine Aufholjagd.')
                )
            paragraphs.append(
                GGLService._insight_section('Teilnahme an Events', teil_items)
            )

        return paragraphs
