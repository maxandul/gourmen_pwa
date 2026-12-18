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

    # Teilnahmepunkte je gewertetem Tipp, ab der genannten Saison, zusaetzlich zu den
    # Platzpunkten N bis 1 (Entscheid 18.12.2026: 3 Punkte ab Saison 2027; Grundlage
    # 2026: im Schnitt 6.8 Tippende, 4.4 Platzpunkte je Tipp). Vor 2027 gilt 0.
    PARTICIPATION_POINTS_FROM_SEASON: dict[int, int] = {2027: 3}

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

    @classmethod
    def apply_type_change(cls, event, old_type):
        """Typwechsel beim Bearbeiten (Entscheid 18.12.2026, A-040 und «2024 bleibt»).

        Vom Monatsessen weg: GGL-Ergebnisse (Abweichung, Rang, Punkte) loeschen, die
        Tipps bleiben. Zurueck zum Monatsessen mit erfasster Rechnung: Ergebnisse nach
        der Fachregel neu berechnen. Ohne Commit; der Aufrufer speichert.
        """
        was_ggl = old_type in GGL_EVENT_TYPES
        is_ggl = event.event_typ in GGL_EVENT_TYPES
        if was_ggl == is_ggl:
            return
        parts = list(event.participations or [])
        if not is_ggl:
            for part in parts:
                part.diff_amount_rappen = None
                part.rank = None
                part.points = None
            return
        if event.rechnungsbetrag_rappen:
            projected = cls.project_points(parts, event.rechnungsbetrag_rappen, season=event.season)
            for part in parts:
                for field, value in projected[part.id].items():
                    setattr(part, field, value)

    @staticmethod
    def scored_participations_query(season_year):
        """Gemeinsamer Wertungsbestand aller GGL-Ansichten (Entscheide 18.12.2026, A-022/A-040).

        Es zaehlen abgerechnete Events (Restaurantrechnung erfasst) und nur Tipps mit
        vergebenen Punkten. Kein Filter nach Typ beim Lesen: abgeschlossene Saisons
        bleiben, wie sie waren («2024 bleibt», auch der Ausflug vom 12.10.2024). Neue
        Punkte vergibt die App nur fuer Monatsessen; wird ein Event spaeter zu einem
        anderen Typ umgestellt, loescht ``apply_type_change`` seine Punkte. Ein
        zurueckgesetztes Event zaehlt nicht mehr (Punkte geloescht, A-022).
        """
        return (
            db.session.query(Participation)
            .join(Event, Participation.event_id == Event.id)
            .filter(
                Event.season == season_year,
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
    def format_points(value) -> str:
        """Punkte ohne «.0»: 57 bzw. 57.5 (halbe Punkte bei Gleichstand)."""
        value = round(float(value or 0), 1)
        return str(int(value)) if value.is_integer() else f'{value:.1f}'

    @staticmethod
    def _diff_words(signed_rappen: int) -> str:
        """Schaetzabweichung als Wort statt Vorzeichen: «4.00 CHF zu tief», «genau»."""
        if signed_rappen == 0:
            return 'genau getroffen'
        direction = 'zu hoch' if signed_rappen > 0 else 'zu tief'
        return f'{abs(signed_rappen) / 100:.2f} CHF {direction}'

    @staticmethod
    def _story_val(val) -> Markup:
        """Hervorgehobener Wert in der Geschichte aus den Zahlen (.number-story__value)."""
        return Markup('<span class="number-story__value">') + escape(str(val)) + Markup('</span>')

    @staticmethod
    def _points_phrase(n) -> Markup:
        v = GGLService._story_val
        return v(GGLService.format_points(n)) + Markup(' Punkt' if n == 1 else ' Punkte')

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
            'avg_points': member_stats['avg_points'] if member_stats else 0,
            'participation_count': member_stats['participation_count'] if member_stats else 0,
            'season_event_count': len({p.event_id for p in GGLService._season_abs_diff_rows(season_year)}),
            'story': {'you': [], 'more': [], 'season': []},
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

        ctx['story'] = GGLService._build_performance_story(
            ctx=ctx,
            member_id=member_id,
            participations=participations,
            season_year=season_year,
            ranking=ranking,
            label=_label,
        )

        return ctx

    @staticmethod
    def _build_performance_story(*, ctx: dict, member_id: int, participations: list,
                                 season_year: int, ranking: list, label) -> dict:
        """Geschichte aus den Zahlen (Konzept 2.5, Steckbrief GGL G9): zuerst du, dann die Saison.

        Je Abschnitt hoechstens drei Saetze; weitere eigene Fakten unter «Mehr Fakten».
        Fehlende Daten lassen den Satz weg.
        """
        v = GGLService._story_val
        pts = GGLService._points_phrase
        names = GGLService._names_phrase
        you: list[Markup] = []

        # — Abstand —
        if ctx.get('show_lead_next_tier') and ctx.get('next_tier_peer_labels'):
            you.append(Markup('Du führst, ') + pts(ctx['lead_next_tier_points'])
                       + Markup(' vor ') + v(names(ctx['next_tier_peer_labels'])) + Markup('.'))
        if ctx.get('show_equal_above') and ctx.get('equal_above_label'):
            you.append(Markup('Du bist gleichauf mit ') + v(ctx['equal_above_label']) + Markup('.'))
        if ctx.get('show_gap_above') and ctx.get('above_label'):
            you.append(Markup('Zum nächsten Rang fehlen dir ') + pts(ctx['gap_above_points'])
                       + Markup(' (') + escape(ctx['above_label']) + Markup(').'))
        if ctx.get('show_gap_leader') and ctx.get('leader_peer_labels'):
            you.append(Markup('Zur Spitze fehlen dir ') + pts(ctx['gap_leader_points'])
                       + Markup(' (') + escape(names(ctx['leader_peer_labels'])) + Markup(').'))

        # — Beste und schwaechste eigene Schaetzung, eingeordnet in alle Tipps der Saison —
        season_rows = GGLService._season_abs_diff_rows(season_year)
        all_abs = sorted(d for d in (GGLService._abs_diff_rappen(p) for p in season_rows) if d is not None)
        ordinals = {1: 'beste', 2: 'zweitbeste', 3: 'drittbeste'}
        worst_ordinals = {1: 'schwächste', 2: 'zweitschwächste', 3: 'drittschwächste'}
        best_s, worst_s = ctx.get('best_signed_rappen'), ctx.get('worst_signed_rappen')
        if best_s is not None:
            place = 1 + sum(1 for x in all_abs if x < abs(best_s))
            tail = Markup(', ') + escape(ordinals[place]) + Markup(' der Saison. Nice!') if place in ordinals else Markup('.')
            you.append(Markup('Deine beste Schätzung: ') + v(GGLService._diff_words(best_s)) + tail)
        if worst_s is not None and len(participations) > 1:
            place = 1 + sum(1 for x in all_abs if x > abs(worst_s))
            tail = Markup(', ') + escape(worst_ordinals[place]) + Markup(' der Saison. Buuh!') if place in worst_ordinals else Markup('.')
            you.append(Markup('Deine schwächste: ') + v(GGLService._diff_words(worst_s)) + tail)

        # — Aufholjagd: kommende Monatsessen der Saison ohne Absage —
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        upcoming = (
            Event.query.filter(
                Event.season == season_year,
                Event.published == True,  # noqa: E712
                Event.event_typ.in_(GGL_EVENT_TYPES),
                Event.datum >= today_start,
            ).all()
        )
        if upcoming:
            declined = {
                p.event_id for p in Participation.query.filter(
                    Participation.member_id == member_id,
                    Participation.event_id.in_([e.id for e in upcoming]),
                    Participation.teilnahme.is_(False),
                )
            }
            remaining = sum(1 for e in upcoming if e.id not in declined)
            if remaining:
                you.append(Markup('Dir bleibt noch ' if remaining == 1 else 'Dir bleiben noch ') + v(remaining)
                           + Markup(' Monatsessen in dieser Saison.'))

        # — Saison: Spitze, beste Schaetzung aller, meiste Punkte an einem Abend —
        season: list[Markup] = []
        scored_ranking = [r for r in ranking if r['participation_count']]
        if scored_ranking:
            leaders = GGLService._ggl_leading_tie_group(scored_ranking)
            season.append(Markup('An der Spitze: ') + v(names([label(r['member_id']) for r in leaders]))
                          + Markup(' mit ') + pts(leaders[0]['total_points']) + Markup('.'))
        with_diff = [(GGLService._abs_diff_rappen(p), p) for p in season_rows]
        with_diff = [(d, p) for d, p in with_diff if d is not None]
        if with_diff:
            d, p = min(with_diff, key=lambda item: (item[0], item[1].event.datum))
            season.append(Markup('Beste Schätzung der Saison: ') + v(label(p.member_id)) + Markup(', ')
                          + v('genau getroffen' if d == 0 else f'{d / 100:.2f} CHF daneben')
                          + Markup(' bei ') + escape(p.event.restaurant or 'einem Monatsessen') + Markup('.'))
        if season_rows:
            p = max(season_rows, key=lambda row: (row.points or 0, -row.event.datum.timestamp()))
            season.append(Markup('Meiste Punkte an einem Abend: ') + v(label(p.member_id)) + Markup(' mit ')
                          + pts(p.points) + Markup(' bei ') + escape(p.event.restaurant or 'einem Monatsessen')
                          + Markup('.'))

        return {'you': you[:3], 'more': you[3:], 'season': season[:3]}
