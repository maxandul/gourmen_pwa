"""
Push Notification Service für Gourmen PWA
Handles echte Web Push Notifications über das Betriebssystem
"""

import json
import logging
from flask import current_app
from backend.services.rating_prompt import can_rate_event
from backend.services.event_rsvp import EventRsvpService
from backend.services.reminder_delivery import ReminderDeliveryService
from datetime import datetime, timedelta
from typing import List, Optional, Dict
from backend.extensions import db
from backend.models.event import Event
from backend.models.participation import Participation
from backend.models.member import Member
from backend.models.push_subscription import PushSubscription
from backend.services.vapid_service import VAPIDService

logger = logging.getLogger(__name__)

# Badge/Notification-Icon (Pull-Down) bleibt beim bestehenden Logo,
# für das winzige Statusleisten-Icon nutzen wir ein separates monochromes Schnauz-Icon.
BADGE_PATH = '/static/img/pwa/badge-96.png'      # Notification-Icon (z.B. Pull-Down)
PUSH_TIMEOUT_SECONDS = 10
ICON_PATH = '/static/img/pwa/mustache-96.png'    # Kleines Statusleisten-Icon (einfarbig)

try:
    from pywebpush import webpush, WebPushException
    from py_vapid import Vapid02
    WEBPUSH_AVAILABLE = True
except ImportError:
    logger.warning("pywebpush not available - install with: pip install pywebpush")
    WEBPUSH_AVAILABLE = False

class PushNotificationService:
    """Service für echte Push-Benachrichtigungen über das Betriebssystem"""
    
    @staticmethod
    def _send_with_cleanup(subscription, payload) -> dict:
        """
        Sendet Push, markiert Nutzung und deaktiviert abgelaufene Subscriptions (410).
        Gibt ein dict mit success/ status/ error zurück.
        """
        result = PushNotificationService.send_push_notification(
            subscription.subscription_data,
            payload,
            return_error_details=True
        )
        if isinstance(result, dict) and result.get("success"):
            subscription.mark_used()
            return result
        
        status = result.get("status") if isinstance(result, dict) else None
        if status == 410:
            try:
                subscription.is_active = False
                db.session.commit()
                logger.info(f"Deactivated expired subscription {getattr(subscription, 'endpoint', '')[:50]}...")
            except Exception as cleanup_error:
                db.session.rollback()
                logger.warning(f"Failed to deactivate expired subscription: {cleanup_error}")
        return result

    @staticmethod
    def send_test_push_to_active_subscriptions(limit: int = None) -> dict:
        """
        Sendet einen einfachen Test-Push an aktive Subscriptions.
        Wenn `limit` gesetzt ist, werden max. `limit` Geräte angeschrieben,
        sonst alle aktiven Subscriptions.
        """
        try:
            query = PushSubscription.query.filter_by(is_active=True)
            if limit:
                query = query.limit(limit)
            subscriptions = query.all()
            if not subscriptions:
                return {"success": False, "message": "Keine aktiven Push-Subscriptions gefunden"}
            
            payload = {
                "title": "Test-Reminder 🧪",
                "body": "Dies ist ein Test-Push aus dem Cron-Job (run now).",
                "icon": ICON_PATH,
                "badge": BADGE_PATH,
                "tag": "test-reminder",
                "data": {
                    "url": "/",
                    "type": "test_reminder"
                }
            }
            
            sent = 0
            deactivated = 0
            for subscription in subscriptions:
                result = PushNotificationService._send_with_cleanup(subscription, payload)

                if isinstance(result, dict) and result.get("success"):
                    sent += 1
                else:
                    status = result.get("status") if isinstance(result, dict) else None
                    if status == 410:
                        deactivated += 1
            
            return {
                "success": sent > 0,
                "sent": sent,
                "requested": len(subscriptions),
                "limit": limit,
                "deactivated": deactivated
            }
        except Exception as e:
            logger.error(f"Error sending test push: {e}")
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def send_push_notification(subscription_data: Dict, payload: Dict, return_error_details: bool = False):
        """
        Sendet eine echte Push-Benachrichtigung über das Betriebssystem
        """
        if not WEBPUSH_AVAILABLE:
            logger.error("pywebpush not available - cannot send push notifications")
            return {'success': False, 'error': 'pywebpush not available'} if return_error_details else False
        
        try:
            # VAPID-Keys holen
            vapid_private_key_pem = VAPIDService.get_vapid_private_key()
            vapid_public_key = VAPIDService.get_vapid_public_key()
            
            # Erstelle Vapid02-Objekt
            # py_vapid interpretiert Strings als Dateipfade, daher temporäre Datei
            import tempfile
            import os as os_module
            
            with tempfile.NamedTemporaryFile(mode='w', suffix='.pem', delete=False, encoding='utf-8') as tmp:
                tmp.write(vapid_private_key_pem)
                tmp_path = tmp.name
            
            try:
                vapid = Vapid02.from_file(private_key_file=tmp_path)
            finally:
                # Lösche temporäre Datei
                try:
                    os_module.unlink(tmp_path)
                except Exception:
                    pass
            
            # Push-Benachrichtigung senden
            # Extrahiere Push-Server Domain für aud (audience)
            try:
                endpoint_url = subscription_data.get('endpoint', '')
                # Für FCM (Chrome/Android)
                if 'fcm.googleapis.com' in endpoint_url or 'android.googleapis.com' in endpoint_url:
                    audience = 'https://fcm.googleapis.com'
                # Für Mozilla (Firefox)
                elif 'mozilla.com' in endpoint_url:
                    audience = 'https://updates.push.services.mozilla.com'
                # Fallback: Extrahiere aus endpoint
                else:
                    from urllib.parse import urlparse
                    parsed = urlparse(endpoint_url)
                    audience = f"{parsed.scheme}://{parsed.netloc}"
            except Exception:
                audience = 'https://fcm.googleapis.com'  # Fallback auf FCM
            
            result = webpush(
                subscription_info=subscription_data,
                timeout=PUSH_TIMEOUT_SECONDS,
                data=json.dumps(payload),
                vapid_private_key=vapid,
                vapid_claims={
                    "sub": "mailto:ulrich.andreas@hotmail.com",
                    "aud": audience
                }
            )
            
            logger.info(f"Push notification sent successfully to {subscription_data['endpoint'][:50]}...")
            return {'success': True} if return_error_details else True
            
        except WebPushException as e:
            status = None
            body = None
            try:
                status = getattr(e.response, 'status_code', None)
                body = e.response.json() if hasattr(e.response, 'json') else getattr(e.response, 'content', None)
            except Exception:
                pass
            logger.error(f"WebPush error: status={status} detail={body} exc={e}")
            return ({'success': False, 'status': status, 'error': str(e), 'detail': body}
                    if return_error_details else False)
        except Exception as e:
            logger.error(f"Unexpected error sending push notification: {e}")
            return {'success': False, 'error': str(e)} if return_error_details else False
    
    @staticmethod
    def _send_member_reminders(members, payload, count_key, *, scheduled=False):
        sent_count = 0
        total_subscriptions = 0
        sent_members_count = 0
        skipped_devices = 0
        unconfirmed_count = 0
        processing_success = True
        for member in members:
            subscriptions = PushSubscription.query.filter_by(member_id=member.id, is_active=True).all()
            member_sent = False
            for subscription in subscriptions:
                key = None
                if scheduled:
                    key = dict(event_id=payload['data']['event_id'], kind=payload['data']['type'],
                               member_id=member.id, subscription_id=subscription.id)
                    existing = ReminderDeliveryService.reserve(key)
                    if existing is not None:
                        skipped_devices += 1
                        unconfirmed_count += int(existing in ('sending', 'uncertain'))
                        continue
                    subscription = db.session.get(PushSubscription, key['subscription_id'], populate_existing=True)
                    if not subscription or not subscription.is_active or subscription.member_id != key['member_id']:
                        ReminderDeliveryService.finish(key, None)
                        skipped_devices += 1
                        continue

                total_subscriptions += 1
                try:
                    result = PushNotificationService._send_with_cleanup(subscription, payload)
                except Exception:
                    logger.warning('Reminder transport raised an exception')
                    if scheduled:
                        db.session.rollback()
                    result = {'success': False}
                if not isinstance(result, dict):
                    result = {'success': False}
                if result.get('success'):
                    sent_count += 1
                    member_sent = True
                if key is not None:
                    try:
                        outcome = ReminderDeliveryService.finish(key, result)
                    except Exception:
                        logger.error('Could not persist scheduled reminder outcome')
                        outcome = 'uncertain'
                        processing_success = False
                    unconfirmed_count += int(outcome == 'uncertain')
            sent_members_count += int(member_sent)

        failed_count = total_subscriptions - sent_count
        if total_subscriptions:
            message = (f'Versand an {sent_count} von {total_subscriptions} Geräten angenommen; '
                       f'{failed_count} fehlgeschlagen. {sent_members_count} von {len(members)} '
                       'Mitgliedern mit mindestens einem erfolgreichen Geräteversuch.')
        elif skipped_devices:
            message = f'{len(members)} berechtigte Mitglieder, kein neuer Geräteversuch.'
        else:
            message = f'{len(members)} berechtigte Mitglieder, aber keine aktiven Push-Subscriptions.'
        if unconfirmed_count:
            message += f' {unconfirmed_count} Geräte mit unbestätigtem Ausgang.'
        had_problem = failed_count or unconfirmed_count or not processing_success
        status = ('partial' if sent_count else 'failed') if had_problem else ('sent' if sent_count else 'skipped')
        skip_reason = None
        if status == 'skipped':
            skip_reason = 'already_processed' if skipped_devices else ('no_recipients' if not members else 'no_active_devices')
        return {'success': processing_success, 'status': status, 'message': message, count_key: len(members),
                'sent_count': sent_count, 'total_subscriptions': total_subscriptions,
                'failed_count': failed_count, 'sent_members_count': sent_members_count, 'skip_reason': skip_reason,
                'skipped_devices': skipped_devices, 'unconfirmed_count': unconfirmed_count}

    @staticmethod
    def _skipped_reminder(reason):
        return {'success': True, 'status': 'skipped', 'skip_reason': reason,
                'sent_count': 0, 'failed_count': 0, 'total_subscriptions': 0}

    @staticmethod
    def _reminder_batch(results, reports, message=None):
        sent = sum(report.get('sent_count', 0) for report in reports)
        attempted = sum(report.get('total_subscriptions', 0) for report in reports)
        device_failures = [report.get('failed_count', max(0, report.get('total_subscriptions', 0)
                           - report.get('sent_count', 0))) for report in reports]
        failed = sum(device_failures)
        failed_jobs = sum(report.get('success') is not True or count > 0 or report.get('unconfirmed_count', 0) > 0
                          for report, count in zip(reports, device_failures))
        status = ('partial' if sent else 'failed') if failed_jobs else ('sent' if sent else 'skipped')
        batch = {'success': failed_jobs == 0,
                 'processing_success': all(report.get('success') is True for report in reports),
                 'status': status, 'processed_events': len(results), 'results': results,
                 'sent_count': sent, 'total_subscriptions': attempted, 'failed_count': failed,
                 'failed_jobs': failed_jobs,
                 'skipped_devices': sum(report.get('skipped_devices', 0) for report in reports),
                 'unconfirmed_count': sum(report.get('unconfirmed_count', 0) for report in reports)}
        if failed_jobs:
            batch['error'] = f'{failed_jobs} Reminder-Teilaufträge mit Verarbeitungs- oder Gerätefehlern.'
            if batch['unconfirmed_count']:
                batch['error'] += f' {batch["unconfirmed_count"]} Geräte mit unbestätigtem Ausgang.'
        if message:
            batch['message'] = message
        return batch

    @staticmethod
    def send_event_reminder_to_organizer(event_id: int) -> bool:
        """Compatibility boolean; cron consumes the detailed processing result."""
        return PushNotificationService.send_event_reminder_to_organizer_result(event_id).get('sent_count', 0) > 0

    @staticmethod
    def send_event_reminder_to_organizer_result(event_id: int, *, scheduled=False) -> dict:
        """
        Sendet eine Push-Benachrichtigung an den Organisator eines Events,
        wenn das Event in 3 Wochen ansteht
        """
        try:
            event = Event.query.get(event_id)
            if not event or not event.is_upcoming:
                return PushNotificationService._skipped_reminder('event_missing_or_past')
            
            organizer = event.organisator
            if not organizer or not organizer.is_active:
                return PushNotificationService._skipped_reminder('no_active_organizer')
            
            # Prüfe ob Event in 3 Wochen (21 Tagen) ist
            time_until_event = event.datum - datetime.utcnow()
            if not (timedelta(days=20) <= time_until_event <= timedelta(days=22)):
                return PushNotificationService._skipped_reminder('outside_organizer_window')
            
            non_responded_count = len(EventRsvpService.snapshot(event)['pending'])

            # Push-Benachrichtigung Payload
            payload = {
                'title': f'{event.event_typ.value} vom {event.display_date}',
                'body': f"Dein Event findet in 3 Wochen statt. {non_responded_count} berechtigte Mitglieder haben noch nicht geantwortet.",
                'icon': ICON_PATH,
                'badge': BADGE_PATH,  # Monochromes Icon für Android
                'tag': f'event-organizer-{event_id}',
                'data': {
                    'url': f'/events/{event_id}',
                    'event_id': event_id,
                    'type': 'event_organizer_reminder'
                },
                'actions': [
                    {
                        'action': 'view_event',
                        'title': 'Event anzeigen'
                    }
                ]
            }
            
            return PushNotificationService._send_member_reminders([organizer], payload, 'organizers_count', scheduled=scheduled)

        except Exception as e:
            logger.error(f"Error sending event reminder to organizer: {e}")
            return {'success': False, 'status': 'failed', 'message': str(e)}
    
    @staticmethod
    def send_participation_reminder_to_members(event_id: int, *, scheduled=False) -> dict:
        """
        Sendet Push-Benachrichtigungen an Mitglieder die noch nicht geantwortet haben
        """
        try:
            event = Event.query.get(event_id)
            if not event or not event.is_upcoming:
                return {"success": False, "message": "Event nicht gefunden oder bereits vorbei"}
            
            non_responded_members = EventRsvpService.snapshot(event)['pending']

            # Push-Benachrichtigung Payload
            organizer = event.organisator
            if organizer and organizer.spirit_animal:
                organizer_name = f"{organizer.spirit_animal} {organizer.display_name}"
            elif organizer:
                organizer_name = organizer.display_name
            else:
                organizer_name = "Der Organisator"
            
            payload = {
                'title': f'{event.event_typ.value} {event.display_date}',
                'body': f"{organizer_name} wartet noch auf deine Zu-/Absage.",
                'icon': '/static/img/pwa/icon-192.png',
                'badge': '/static/img/pwa/badge-96.png',  # Monochromes Icon für Android
                'tag': f'event-participation-{event_id}',
                'data': {
                    'url': f'/events/{event_id}',
                    'event_id': event_id,
                    'type': 'event_participation_reminder'
                },
                'actions': [
                    {
                        'action': 'view_event',
                        'title': 'Event anzeigen'
                    }
                ]
            }
            
            return PushNotificationService._send_member_reminders(non_responded_members, payload, 'members_count', scheduled=scheduled)

        except Exception as e:
            logger.error(f"Error sending participation reminders: {e}")
            return {"success": False, "message": f"Fehler beim Senden der Erinnerungen: {e}"}
    
    @staticmethod
    def get_event_participation_stats(event_id: int) -> dict:
        """
        Gibt Statistiken über die Teilnahme an einem Event zurück
        """
        try:
            event = Event.query.get(event_id)
            if not event:
                return {"error": "Event nicht gefunden"}
            
            groups = EventRsvpService.snapshot(event)
            participated = len(groups['accepted'])
            declined = len(groups['declined'])
            no_response = len(groups['pending'])
            total_members = participated + declined + no_response

            return {
                "event_id": event_id,
                "event_name": event.restaurant or "Unbekanntes Restaurant",
                "event_date": event.display_date,
                "total_members": total_members,
                "participated": participated,
                "declined": declined,
                "no_response": no_response,
                "participation_rate": round((participated + declined) / total_members * 100, 1) if total_members > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Error getting event participation stats: {e}")
            return {"error": f"Fehler beim Abrufen der Statistiken: {e}"}
    
    @staticmethod
    def check_and_send_3_week_reminders():
        """
        Prüft alle Events und sendet 3-Wochen-Erinnerungen automatisch
        Sollte täglich als Cron-Job ausgeführt werden
        Für MONATSESSEN, GENERALVERSAMMLUNG und VORSTANDSSITZUNG (nicht AUSFLUG)
        """
        results = []
        reports = []
        try:
            from backend.models.event import RSVP_REMINDER_EVENT_TYPES
            
            # Finde Events die in 3 Wochen (21 Tagen) sind
            target_date = datetime.utcnow() + timedelta(days=21)
            start_date = target_date - timedelta(hours=12)  # 12h Toleranz
            end_date = target_date + timedelta(hours=12)
            
            # RSVP-Reminder: Monatsessen, GV, Vorstandssitzung (nicht Ausflug)
            events = Event.query.filter(
                Event.datum >= start_date,
                Event.datum <= end_date,
                Event.published == True,
                Event.event_typ.in_(RSVP_REMINDER_EVENT_TYPES)
            ).all()
            
            for event in events:
                # Sende Erinnerung an Organisator
                organizer_result = PushNotificationService.send_event_reminder_to_organizer_result(event.id, scheduled=True)
                organizer_success = organizer_result.get('sent_count', 0) > 0
                
                # Sende Erinnerungen an Mitglieder
                member_result = PushNotificationService.send_participation_reminder_to_members(event.id, scheduled=True)
                
                reports.extend([organizer_result, member_result])
                results.append({
                    'event_id': event.id,
                    'event_name': event.restaurant or 'Unbekanntes Restaurant',
                    'event_date': event.display_date,
                    'event_type': event.event_typ.value,
                    'organizer_reminder_sent': organizer_success,
                    'organizer_reminder': organizer_result,
                    'member_reminders': member_result
                })
                
                logger.info(f"Processed 3-week reminder for event {event.id} ({event.event_typ.value}): organizer={organizer_success}, members={member_result}")
            
            return PushNotificationService._reminder_batch(results, reports)

        except Exception as e:
            logger.error(f"Error in 3-week reminder check: {e}")
            batch = PushNotificationService._reminder_batch(results, [*reports, {'success': False}])
            batch['error'] = str(e)
            return batch
    
    @staticmethod
    def send_event_week_reminder_to_participants(event_id: int, *, scheduled=False) -> dict:
        """
        Sendet "Montag-vor-Event" Reminder an alle Teilnehmenden
        "Friendly reminder 🥰 Am [Wochentag] sehen wir uns hier: [Restaurant Name]"
        """
        try:
            event = Event.query.get(event_id)
            if not event or not event.is_upcoming:
                return {"success": False, "message": "Event nicht gefunden oder bereits vorbei"}
            
            participants = EventRsvpService.snapshot(event)['accepted']

            # Wochentag auf Deutsch
            weekday_names = {
                0: 'Montag',
                1: 'Dienstag',
                2: 'Mittwoch',
                3: 'Donnerstag',
                4: 'Freitag',
                5: 'Samstag',
                6: 'Sonntag'
            }
            weekday = weekday_names[event.datum.weekday()]
            
            # Restaurant-Name (mit Fallback)
            restaurant_name = (
                event.restaurant
                or event.place_name
                or (
                    event.event_typ.value
                    if hasattr(event.event_typ, "value")
                    else str(event.event_typ)
                )
            )
            
            # Push-Benachrichtigung Payload
            payload = {
                'title': f'Friendly reminder 🥰',
                'body': f'Am {weekday} sehen wir uns hier: {restaurant_name}',
                'icon': ICON_PATH,
                'badge': BADGE_PATH,
                'tag': f'event-week-reminder-{event_id}',
                'data': {
                    'url': f'/events/{event_id}',
                    'event_id': event_id,
                    'type': 'event_week_reminder'
                },
                'actions': [
                    {
                        'action': 'view_event',
                        'title': 'Event anzeigen'
                    }
                ]
            }
            
            return PushNotificationService._send_member_reminders(participants, payload, 'participants_count', scheduled=scheduled)

        except Exception as e:
            logger.error(f"Error sending event week reminder: {e}")
            return {"success": False, "message": f"Fehler beim Senden: {e}"}
    
    @staticmethod
    def check_and_send_weekly_reminders():
        """
        Prüft alle Events und sendet Montag-vor-Event-Reminder
        Sollte jeden Montag ausgeführt werden
        """
        results = []
        reports = []
        try:
            from backend.models.event import RSVP_REMINDER_EVENT_TYPES
            
            # Prüfe ob heute Montag ist
            today = datetime.utcnow()
            if today.weekday() != 0:  # 0 = Montag
                logger.info(f"Today is not Monday ({today.strftime('%A')}), skipping weekly reminders")
                return PushNotificationService._reminder_batch([], [], 'Not Monday, skipped')

            # Finde Events die diese Woche stattfinden (Montag bis Sonntag)
            # Start: Heute 00:00
            week_start = today.replace(hour=0, minute=0, second=0, microsecond=0)
            # Ende: Sonntag 23:59
            week_end = week_start + timedelta(days=6, hours=23, minutes=59, seconds=59)
            
            events = Event.query.filter(
                Event.datum >= week_start,
                Event.datum <= week_end,
                Event.published == True,
                Event.event_typ.in_(RSVP_REMINDER_EVENT_TYPES)
            ).all()
            
            logger.info(f"Found {len(events)} events this week for weekly reminders")
            
            for event in events:
                result = PushNotificationService.send_event_week_reminder_to_participants(event.id, scheduled=True)
                
                reports.append(result)
                results.append({
                    'event_id': event.id,
                    'event_name': event.restaurant or event.place_name or f"{event.event_typ.value}",
                    'event_date': event.display_date,
                    'event_type': event.event_typ.value,
                    'reminder_result': result
                })
                
                logger.info(f"Processed weekly reminder for event {event.id} ({event.event_typ.value}): {result}")
            
            return PushNotificationService._reminder_batch(results, reports)

        except Exception as e:
            logger.error(f"Error in weekly reminder check: {e}")
            batch = PushNotificationService._reminder_batch(results, [*reports, {'success': False}])
            batch['error'] = str(e)
            return batch
    
    @staticmethod
    def send_rating_reminder_to_participants(event_id: int, *, scheduled=False) -> dict:
        """
        Sendet Rating-Reminder an Teilnehmer die noch nicht bewertet haben
        "Schön, dass du gestern dabei warst 🥰 Vergiss nicht das Event zu bewerten! 🌟"
        """
        try:
            event = Event.query.get(event_id)
            if (not event or not event.published or not event.allow_ratings
                    or event.datum >= datetime.utcnow()):
                return {"success": False, "message": "Keine Bewertungs-Erinnerung für dieses Event möglich"}
            
            # Finde Teilnehmer die noch nicht bewertet haben
            from backend.models.rating import EventRating
            
            # Alle Teilnehmer
            participants = Participation.query.filter_by(
                event_id=event_id,
                billbro_attending=True
            ).all()
            
            if not participants:
                return PushNotificationService._send_member_reminders([], {}, 'participants_count')
            
            # Finde wer bereits bewertet hat
            rated_member_ids = db.session.query(EventRating.participant_id).filter_by(
                event_id=event_id
            ).all()
            rated_member_ids = [r[0] for r in rated_member_ids]
            
            # Filter: Nur Teilnehmer die NICHT bewertet haben
            non_rated_participants = [
                p for p in participants
                if p.member_id not in rated_member_ids
                and p.member and p.member.is_active
                and event.is_visible_to(p.member)
                and can_rate_event(event, p.member_id, p)
            ]
            
            if not non_rated_participants:
                return PushNotificationService._send_member_reminders([], {}, 'participants_count')

            # Build from the registered endpoint, also in cron's app-only context.
            adapter = current_app.url_map.bind(
                'localhost', script_name=current_app.config.get('APPLICATION_ROOT', '/')
            )
            rating_url = adapter.build('events.detail', {
                'event_id': event_id, 'tab': 'ratings',
            }) + '#event-ratings-form'
            
            # Push-Benachrichtigung Payload
            payload = {
                'title': 'Schön, dass du gestern dabei warst 🥰',
                'body': f'Vergiss nicht das Event zu bewerten! 🌟',
                'icon': ICON_PATH,
                'badge': BADGE_PATH,
                'tag': f'event-rating-reminder-{event_id}',
                'data': {
                    'url': rating_url,
                    'event_id': event_id,
                    'type': 'event_rating_reminder'
                },
                'actions': [
                    {
                        'action': 'view_event',
                        'title': 'Jetzt bewerten'
                    }
                ]
            }
            
            return PushNotificationService._send_member_reminders(
                [part.member for part in non_rated_participants], payload, 'participants_count', scheduled=scheduled)

        except Exception as e:
            logger.error(f"Error sending rating reminder: {e}")
            return {"success": False, "message": f"Fehler beim Senden: {e}"}
    
    @staticmethod
    def check_and_send_rating_reminders():
        """
        Prüft alle Events von gestern und sendet Rating-Reminder
        Sollte täglich ausgeführt werden
        """
        results = []
        reports = []
        try:
            from backend.models.event import EventType
            
            # Gestern (00:00 bis 23:59)
            yesterday = datetime.utcnow() - timedelta(days=1)
            day_start = yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = yesterday.replace(hour=23, minute=59, second=59, microsecond=999999)
            
            # Finde Events von gestern (nur MONATSESSEN)
            events = Event.query.filter(
                Event.datum >= day_start,
                Event.datum <= day_end,
                Event.published == True,
                Event.allow_ratings == True,
                Event.event_typ == EventType.MONATSESSEN
            ).all()
            
            logger.info(f"Found {len(events)} MONATSESSEN events from yesterday for rating reminders")
            
            for event in events:
                result = PushNotificationService.send_rating_reminder_to_participants(event.id, scheduled=True)
                
                reports.append(result)
                results.append({
                    'event_id': event.id,
                    'event_name': event.restaurant or event.place_name or f"{event.event_typ.value}",
                    'event_date': event.display_date,
                    'event_type': event.event_typ.value,
                    'reminder_result': result
                })
                
                logger.info(f"Processed rating reminder for event {event.id} ({event.event_typ.value}): {result}")
            
            return PushNotificationService._reminder_batch(results, reports)

        except Exception as e:
            logger.error(f"Error in rating reminder check: {e}")
            batch = PushNotificationService._reminder_batch(results, [*reports, {'success': False}])
            batch['error'] = str(e)
            return batch
    
    @staticmethod
    def subscribe_member_to_push(member_id: int, subscription_data: Dict, user_agent: str = None) -> bool:
        """
        Registriert ein Mitglied für Push-Benachrichtigungen
        """
        try:
            # Prüfe ob bereits eine Subscription mit diesem Endpoint existiert
            existing = PushSubscription.query.filter_by(
                endpoint=subscription_data['endpoint']
            ).first()
            
            if existing:
                # Aktualisiere bestehende Subscription
                existing.member_id = member_id
                existing.p256dh_key = subscription_data['keys']['p256dh']
                existing.auth_key = subscription_data['keys']['auth']
                existing.user_agent = user_agent
                existing.is_active = True
                existing.updated_at = datetime.utcnow()
            else:
                # Erstelle neue Subscription
                subscription = PushSubscription(
                    member_id=member_id,
                    endpoint=subscription_data['endpoint'],
                    p256dh_key=subscription_data['keys']['p256dh'],
                    auth_key=subscription_data['keys']['auth'],
                    user_agent=user_agent
                )
                db.session.add(subscription)
            
            db.session.commit()
            logger.info(f"Push subscription registered for member {member_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error registering push subscription for member {member_id}: {e}")
            db.session.rollback()
            return False
    
    @staticmethod
    def unsubscribe_member_from_push(member_id: int, endpoint: str = None) -> bool:
        """
        Entfernt Push-Subscription eines Mitglieds
        """
        try:
            if endpoint:
                # Entferne spezifische Subscription
                subscription = PushSubscription.query.filter_by(
                    member_id=member_id,
                    endpoint=endpoint
                ).first()
            else:
                # Entferne alle Subscriptions des Mitglieds
                subscription = PushSubscription.query.filter_by(member_id=member_id).first()
            
            if subscription:
                subscription.is_active = False
                db.session.commit()
                logger.info(f"Push subscription deactivated for member {member_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error unsubscribing member {member_id} from push: {e}")
            db.session.rollback()
            return False
