from flask_wtf import FlaskForm
from wtforms import IntegerField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, NumberRange, Optional

class EventRatingForm(FlaskForm):
    """Form for rating an event"""
    
    food_rating = IntegerField('Essen', validators=[
        DataRequired(message='Bitte bewerte das Essen'),
        NumberRange(min=1, max=5, message='Bewertung muss zwischen 1 und 5 liegen')
    ])
    
    # UX-2 F7: optional, leer = «Keine Angabe»
    drinks_rating = IntegerField('Getränke', validators=[
        Optional(),
        NumberRange(min=1, max=5, message='Bewertung muss zwischen 1 und 5 liegen')
    ])
    
    service_rating = IntegerField('Service', validators=[
        Optional(),
        NumberRange(min=1, max=5, message='Bewertung muss zwischen 1 und 5 liegen')
    ])
    
    highlights = TextAreaField('Highlights (optional)', validators=[
        Optional()
    ])
    
    submit = SubmitField('Bewertung speichern')
