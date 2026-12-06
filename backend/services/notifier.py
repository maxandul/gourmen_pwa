from datetime import datetime
from flask import current_app
from backend.extensions import db
from backend.models.event import Event
from backend.models.member import Member
from backend.models.push_subscription import PushSubscription
from backend.services.push_notifications import PushNotificationService as Push


class NotifierService:
    """Compatibility entry points using the shared active Web-Push lifecycle."""

    @staticmethod
    def send_push_notification(user_id, title, message, data=None, notification_type='general'):
        result = NotifierService.send_push_notification_result(user_id, title, message, data, notification_type)
        return result.get('sent_count', 0) > 0

    @staticmethod
    def send_push_notification_result(user_id, title, message, data=None, notification_type='general'):
        try:
            member = db.session.get(Member, user_id)
            members = [member] if member and member.is_active else []
            details = dict(data or {})
            if details.get('event_id'):
                event = db.session.get(Event, details['event_id'])
                members = [m for m in members if event and event.is_visible_to(m)]
            payload = {'title': title, 'body': message, 'type': notification_type,
                       'timestamp': datetime.utcnow().isoformat(), **details, 'data': details}
            return Push._send_member_reminders(members, payload, 'members_count')
        except Exception:
            current_app.logger.warning('Legacy notification could not be processed')
            return {'success': False, 'status': 'failed', 'message': 'Benachrichtigung konnte nicht verarbeitet werden.',
                    'sent_count': 0, 'failed_count': 0, 'total_subscriptions': 0, 'sent_members_count': 0}

    @staticmethod
    def send_billbro_start(event_id, user_ids):
        return NotifierService.send_billbro_start_result(event_id, user_ids).get('sent_count', 0) > 0

    @staticmethod
    def send_billbro_reminder(event_id, user_ids):
        return NotifierService.send_billbro_reminder_result(event_id, user_ids).get('sent_count', 0) > 0

    @staticmethod
    def send_billbro_start_result(event_id, user_ids):
        return NotifierService._billbro_result(event_id, user_ids, reminder=False)

    @staticmethod
    def send_billbro_reminder_result(event_id, user_ids):
        return NotifierService._billbro_result(event_id, user_ids, reminder=True)

    @staticmethod
    def _billbro_result(event_id, user_ids, reminder):
        from backend.services.billbro_state import BillBroStateService
        event = db.session.get(Event, event_id)
        if (not event or not event.supports_ggl or event.billbro_closed
                or BillBroStateService.requires_correction(event)):
            result = Push._skipped_reminder('no_open_guess_round')
            result.update(message='Keine offene Schätzrunde für diese Benachrichtigung.',
                          members_count=0, sent_members_count=0)
            return result
        requested = set(user_ids)
        actual = {p.member_id for p in event.participations
                  if p.member_id in requested and p.billbro_attending
                  and (not reminder or p.guess_bill_amount_rappen is None)}
        members = event.eligible_members_query().filter(Member.id.in_(actual)).order_by(Member.id).all()
        kind = 'billbro_reminder' if reminder else 'billbro_start'
        title = 'Schätzung ausstehend' if reminder else 'BillBro: Jetzt schätzen!'
        message = f'🧾 Schätzung für {event.restaurant or event.event_typ.value} eingeben.'
        adapter = current_app.url_map.bind('localhost', script_name=current_app.config.get('APPLICATION_ROOT', '/'))
        details = {'type': kind, 'event_id': event.id, 'event_name': event.restaurant or event.event_typ.value,
                   'event_date': event.display_date,
                   'url': adapter.build('events.detail', {'event_id': event.id, 'tab': 'billbro'})}
        payload = {'title': title, 'body': message, 'type': kind, **details,
                   'data': details, 'tag': f'{kind}-{event.id}'}
        return Push._send_member_reminders(members, payload, 'members_count')

    @staticmethod
    def send_event_reminder(event_id, user_ids):
        from backend.services.event_rsvp import EventRsvpService
        event = db.session.get(Event, event_id)
        if not event:
            return False
        pending = [m for m in EventRsvpService.snapshot(event)['pending'] if m.id in set(user_ids)]
        payload = {'title': 'RSVP-Erinnerung', 'body': 'Bitte zu- oder absagen.',
                   'data': {'event_id': event_id, 'type': 'event_reminder'}}
        return Push._send_member_reminders(pending, payload, 'members_count')['sent_count'] > 0

    @staticmethod
    def subscribe_user_to_push(user_id, subscription_data):
        """Keep legacy clients on the same per-endpoint registration contract."""
        return Push.subscribe_member_to_push(user_id, subscription_data)

    @staticmethod
    def unsubscribe_user_from_push(user_id):
        """Unsubscribe user from push notifications"""
        try:
            deleted_count = PushSubscription.query.filter_by(member_id=user_id).delete()
            db.session.commit()
            
            current_app.logger.info(f"User {user_id} unsubscribed from push notifications ({deleted_count} subscriptions removed)")
            return True
            
        except Exception as e:
            current_app.logger.error(f"Error unsubscribing user {user_id} from push notifications: {e}")
            db.session.rollback()
            return False
    
    @staticmethod
    def _send_to_subscription(subscription, payload):
        """Compatibility boolean using the same cleanup and timeout as current senders."""
        if not subscription.is_active or not subscription.member or not subscription.member.is_active:
            return False
        try:
            result = Push._send_with_cleanup(subscription, payload)
            return bool(isinstance(result, dict) and result.get('success'))
        except Exception:
            current_app.logger.warning('Legacy subscription transport failed')
            return False

    @staticmethod
    def _send_fallback_notification(user_id, title, message, data=None):
        """No delivery channel exists here; logging cannot confirm a notification."""
        current_app.logger.info('No fallback notification transport configured')
        return False
