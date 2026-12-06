"""
Push Notifications API Routes
Handles Push Subscription Management und VAPID Keys
"""

from flask import url_for, Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from backend.extensions import csrf
from backend.services.push_notifications import PushNotificationService
from backend.services.vapid_service import VAPIDService
from backend.models.push_subscription import PushSubscription
import logging

logger = logging.getLogger(__name__)

bp = Blueprint('push_notifications', __name__)


def _is_authorized_cron_request():
    expected_auth = current_app.config.get('CRON_AUTH_TOKEN')
    if not expected_auth:
        if current_app.debug or current_app.config.get('ENV') == 'development':
            logger.warning("CRON_AUTH_TOKEN not set; allowing legacy cron request in development mode")
            return True
        logger.error("CRON_AUTH_TOKEN missing in non-development environment")
        return False

    header_token = request.headers.get('X-Cron-Auth')
    bearer_token = request.headers.get('Authorization', '').removeprefix('Bearer ').strip()
    query_token = request.args.get('token')
    return expected_auth in {header_token, bearer_token, query_token}

@bp.route('/api/vapid-public-key', methods=['GET'])
def get_vapid_public_key():
    """Holt den öffentlichen VAPID-Key für Push-Subscriptions"""
    try:
        public_key = VAPIDService.get_vapid_public_key()
        return jsonify({
            'public_key': public_key
        })
    except Exception as e:
        logger.error(f"Error getting VAPID public key: {e}")
        return jsonify({'error': 'Öffentlicher VAPID-Schlüssel nicht verfügbar'}), 500

@bp.route('/api/push/subscribe', methods=['POST'])
@login_required
def subscribe_to_push():
    """Registriert den aktuellen Benutzer für Push-Benachrichtigungen"""
    try:
        data = request.get_json()
        
        if not data or 'subscription' not in data:
            return jsonify({'error': 'Subscription-Daten fehlen'}), 400
        
        subscription_data = data['subscription']
        user_agent = request.headers.get('User-Agent')
        
        # Validiere Subscription-Daten
        required_keys = ['endpoint', 'keys']
        if not all(key in subscription_data for key in required_keys):
            return jsonify({'error': 'Ungültige Subscription-Daten'}), 400
        
        required_key_keys = ['p256dh', 'auth']
        if not all(key in subscription_data['keys'] for key in required_key_keys):
            return jsonify({'error': 'Ungültige Subscription-Keys'}), 400
        
        # Registriere Subscription
        success = PushNotificationService.subscribe_member_to_push(
            current_user.id,
            subscription_data,
            user_agent
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Push-Benachrichtigungen sind aktiviert.'
            })
        else:
            return jsonify({'error': 'Registrierung der Push-Subscription fehlgeschlagen'}), 500
            
    except Exception as e:
        logger.error(f"Error subscribing to push notifications: {e}")
        return jsonify({'error': str(e)}), 500

@bp.route('/api/push/unsubscribe', methods=['POST'])
@login_required
def unsubscribe_from_push():
    """Entfernt Push-Subscription des aktuellen Benutzers"""
    try:
        data = request.get_json()
        endpoint = data.get('endpoint') if data else None
        
        success = PushNotificationService.unsubscribe_member_from_push(
            current_user.id,
            endpoint
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Push-Benachrichtigungen abgemeldet.'
            })
        else:
            return jsonify({'error': 'Keine passende Subscription gefunden'}), 404
            
    except Exception as e:
        logger.error(f"Error unsubscribing from push notifications: {e}")
        return jsonify({'error': str(e)}), 500

@bp.route('/api/push/subscription-status', methods=['GET'])
@login_required
def get_subscription_status():
    """Holt den Push-Subscription Status des aktuellen Benutzers"""
    try:
        subscriptions = PushSubscription.query.filter_by(
            member_id=current_user.id,
            is_active=True
        ).all()
        logger.info(f"Found {len(subscriptions)} active subscriptions for member {current_user.id}")
        
        return jsonify({
            'subscribed': len(subscriptions) > 0,
            'subscription_count': len(subscriptions),
            'subscriptions': [
                {
                    'id': sub.id,
                    'endpoint': sub.endpoint[:50] + '...' if len(sub.endpoint) > 50 else sub.endpoint,
                    'created_at': sub.created_at.isoformat(),
                    'last_used_at': sub.last_used_at.isoformat() if sub.last_used_at else None
                }
                for sub in subscriptions
            ]
        })
        
    except Exception as e:
        logger.error(f"Error getting subscription status: {e}")
        return jsonify({'error': str(e)}), 500

@bp.route('/api/push/test', methods=['POST'])
@login_required
def test_push_notification():
    """Sendet eine Test-Push-Benachrichtigung an den aktuellen Benutzer"""
    try:
        # Hole aktive Subscriptions des Benutzers
        subscriptions = PushSubscription.query.filter_by(
            member_id=current_user.id,
            is_active=True
        ).all()
        
        if not subscriptions:
            return jsonify({'error': 'Keine aktive Subscription gefunden'}), 400
        
        # Test-Payload
        payload = {
            'title': 'Gourmen Test-Benachrichtigung',
            'body': f'Hallo {current_user.display_name}! Dies ist eine Test-Push-Benachrichtigung.',
            'icon': '/static/img/pwa/icon-192.png',
            'badge': '/static/img/pwa/badge-96.png',  # Monochromes Icon für Android Statusleiste
            'tag': 'gourmen-test',
            'data': {
                'url': url_for('member.technical'),
                'type': 'test_notification'
            }
        }
        
        sent_count = 0
        deactivated = 0
        for subscription in subscriptions:
            logger.info(f"Sending push to endpoint: {subscription.endpoint[:60]}...")
            result = PushNotificationService.send_push_notification(subscription.subscription_data, payload, return_error_details=True)
            if (isinstance(result, dict) and result.get('success')) or result is True:
                subscription.mark_used()
                sent_count += 1
            else:
                logger.warning(f"Push send failed for endpoint {subscription.endpoint[:50]}... result={result}")
                # Deaktiviere offensichtlich ungültige Subscriptions (404/410 Gone)
                try:
                    status = result.get('status') if isinstance(result, dict) else None
                    if status in (404, 410):
                        subscription.is_active = False
                        deactivated += 1
                except Exception:
                    pass
        from backend.extensions import db
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Test-Benachrichtigung an {sent_count} von {len(subscriptions)} Geräten gesendet',
            'sent_count': sent_count,
            'total_subscriptions': len(subscriptions),
            'deactivated': deactivated
        })
        
    except Exception as e:
        logger.error(f"Error sending test push notification: {e}")
        return jsonify({'error': str(e)}), 500

@bp.route('/api/push/cron/3-week-reminders', methods=['POST'])
@csrf.exempt
def trigger_3_week_reminders():
    """
    Cron-Job Endpoint für 3-Wochen-Erinnerungen
    Sollte mit einem API-Key gesichert werden
    """
    try:
        if not _is_authorized_cron_request():
            logger.warning(f"Unauthorized legacy cron request from {request.remote_addr}")
            return jsonify({'error': 'Unauthorized'}), 401
        
        result = PushNotificationService.check_and_send_3_week_reminders()
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify(result), 500
            
    except Exception as e:
        logger.error(f"Error triggering 3-week reminders: {e}")
        return jsonify({'error': str(e)}), 500
