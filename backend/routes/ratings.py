from urllib.parse import urlsplit

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session, abort
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models.event import Event
from backend.models.rating import EventRating
from backend.models.participation import Participation
from backend.forms.rating import EventRatingForm
from backend.routes.events import CLEANUP_RSVP_UNDO_SESSION_KEY
from backend.services.security import SecurityService
from backend.services.rating_prompt import can_rate_event

bp = Blueprint('ratings', __name__)


def _get_visible_event_or_404(event_id: int) -> Event:
    event = Event.query.get_or_404(event_id)
    if not event.is_visible_to(current_user):
        abort(403)
    return event


def _render_rating_error(event, form, edit=False, next_url=None):
    from backend.routes.events import _render_cleanup, _render_event_detail
    if not edit and next_url and urlsplit(next_url).path == url_for('events.cleanup'):
        page = _render_cleanup(rating_form=form, rating_event=event, rating_next=next_url)
    else:
        page = _render_event_detail(event, rating_form=form, rating_edit=edit, rating_next=next_url)
    return page, 422, {'Cache-Control': 'no-store'}


@bp.route('/event/<int:event_id>/rate', methods=['GET', 'POST'])
@login_required
def rate_event(event_id):
    """Rate an event (handled inline im Event-Tab)"""
    event = _get_visible_event_or_404(event_id)
    next_url = (SecurityService.local_return_target(request.args.get('next'))
                or SecurityService.local_return_target(request.form.get('next')))

    if not event.allow_ratings:
        flash('Bewertungen sind für dieses Event deaktiviert.', 'error')
        if next_url:
            return redirect(next_url)
        return redirect(url_for('events.detail', event_id=event_id, tab='info'))
    
    # Check if user participated in this event
    participation = Participation.query.filter_by(
        event_id=event_id, 
        member_id=current_user.id
    ).first()
    
    if not can_rate_event(event, current_user.id, participation):
        flash('Bewertungen sind nur nach dem Anlass für tatsächlich Anwesende möglich.', 'error')
        if next_url:
            return redirect(next_url)
        return redirect(url_for('events.detail', event_id=event_id, tab='ratings', _anchor='event-ratings-all'))
    
    # Check if user has already rated this event
    existing_rating = EventRating.query.filter_by(
        event_id=event_id, 
        participant_id=current_user.id
    ).first()
    
    if existing_rating:
        flash('Du hast dieses Event bereits bewertet.', 'info')
        if next_url:
            return redirect(next_url)
        return redirect(url_for('events.detail', event_id=event_id, tab='ratings', _anchor='event-ratings-all'))
    
    form = EventRatingForm()
    if form.validate_on_submit():
        rating = EventRating(
            event_id=event_id,
            participant_id=current_user.id,
            food_rating=form.food_rating.data,
            drinks_rating=form.drinks_rating.data,
            service_rating=form.service_rating.data,
            highlights=form.highlights.data
        )
        db.session.add(rating)
        db.session.commit()
        undo = session.get(CLEANUP_RSVP_UNDO_SESSION_KEY)
        if undo and undo.get('event_id') == event_id:
            session.pop(CLEANUP_RSVP_UNDO_SESSION_KEY, None)
            session.modified = True
        flash('Vielen Dank für deine Bewertung!', 'success')
        if next_url:
            return redirect(next_url)
        return redirect(url_for('events.detail', event_id=event_id, tab='ratings', _anchor='event-ratings-all'))
    
    if request.method == 'POST' and form.errors:
        return _render_rating_error(event, form, next_url=next_url)
    # GET retains the existing navigation contract.
    if next_url:
        return redirect(next_url)
    return redirect(url_for('events.detail', event_id=event_id, tab='ratings', _anchor='event-ratings-form'))

@bp.route('/event/<int:event_id>/ratings')
@login_required
def view_ratings(event_id):
    """View all ratings for an event"""
    event = _get_visible_event_or_404(event_id)

    if not event.allow_ratings:
        flash('Bewertungen sind für dieses Event deaktiviert.', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='info'))
    
    return redirect(url_for('events.detail', event_id=event_id, tab='ratings'))

@bp.route('/event/<int:event_id>/ratings/api')
@login_required
def get_ratings_api(event_id):
    """API endpoint to get ratings for an event"""
    event = _get_visible_event_or_404(event_id)

    if not event.allow_ratings:
        return jsonify({'error': 'Bewertungen deaktiviert'}), 403
    
    # Lesen folgt der Event-Sichtbarkeit, unabhaengig von Teilnahme.
    ratings = event.get_ratings()
    average_ratings = event.get_average_ratings()
    
    return jsonify({
        'ratings': [rating.to_dict() for rating in ratings],
        'average_ratings': average_ratings
    })

@bp.route('/event/<int:event_id>/rating/edit', methods=['GET', 'POST'])
@login_required
def edit_rating(event_id):
    """Edit existing rating (inline im Event-Tab)"""
    event = _get_visible_event_or_404(event_id)

    if not event.allow_ratings:
        flash('Bewertungen sind für dieses Event deaktiviert.', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='info'))
    
    participation = Participation.query.filter_by(
        event_id=event_id, member_id=current_user.id
    ).first()
    if not can_rate_event(event, current_user.id, participation):
        flash('Bewertungen sind nur nach dem Anlass für tatsächlich Anwesende möglich.', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='ratings', _anchor='event-ratings-all'))

    # Get existing rating
    rating = EventRating.query.filter_by(
        event_id=event_id, 
        participant_id=current_user.id
    ).first()
    
    if not rating:
        flash('Keine Bewertung gefunden.', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='ratings', _anchor='event-ratings-all'))
    
    form = EventRatingForm(obj=rating if request.method == 'GET' else None)
    if form.validate_on_submit():
        rating.food_rating = form.food_rating.data
        rating.drinks_rating = form.drinks_rating.data
        rating.service_rating = form.service_rating.data
        rating.highlights = form.highlights.data
        
        db.session.commit()
        
        flash('Deine Bewertung wurde aktualisiert.', 'success')
        return redirect(url_for('events.detail', event_id=event_id, tab='ratings', _anchor='event-ratings-all'))
    
    if request.method == 'POST' and form.errors:
        return _render_rating_error(event, form, edit=True)
    return redirect(url_for('events.detail', event_id=event_id, tab='ratings', edit_rating='1', _anchor='event-ratings-form'))

@bp.route('/event/<int:event_id>/rating/delete', methods=['POST'])
@login_required
def delete_rating(event_id):
    """Delete rating"""
    rating = EventRating.query.filter_by(
        event_id=event_id, 
        participant_id=current_user.id
    ).first()
    
    event = _get_visible_event_or_404(event_id)
    if not event.allow_ratings:
        flash('Bewertungen sind für dieses Event deaktiviert.', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='info'))
    
    if not rating:
        flash('Keine Bewertung gefunden.', 'error')
        return redirect(url_for('events.detail', event_id=event_id, tab='ratings', _anchor='event-ratings-all'))
    
    db.session.delete(rating)
    db.session.commit()
    
    flash('Deine Bewertung wurde gelöscht.', 'success')
    return redirect(url_for('events.detail', event_id=event_id, tab='ratings', _anchor='event-ratings-form'))
