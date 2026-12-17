"""Namensregel: Mitglieder erscheinen ueberall als Spirit Animal + Rufname (docs/DOMAIN.md)."""
import pytest

from backend.models.member import Member
from backend.services.billbro_correction import digest, state_digest


def member(**fields):
    values = dict(vorname='Max', nachname='Muster', rufname='Maxi', spirit_animal='🐺')
    values.update(fields)
    return Member(**values)


@pytest.mark.parametrize('fields,expected', [
    ({}, '🐺 Maxi'),
    ({'rufname': None}, '🐺 Max'),
    ({'rufname': '  '}, '🐺 Max'),
    ({'spirit_animal': None}, 'Maxi'),
    ({'spirit_animal': ' '}, 'Maxi'),
    ({'rufname': None, 'spirit_animal': None}, 'Max'),
    ({'rufname': None, 'vorname': '', 'spirit_animal': None}, 'Muster'),
])
def test_display_spirit_rufname(fields, expected):
    assert member(**fields).display_spirit_rufname == expected


def test_exception_names():
    m = member()
    assert m.anrede_name == 'Maxi'  # E-Mail-Anrede ohne Spirit Animal
    assert member(rufname=None).anrede_name == 'Max'
    assert m.full_name == 'Max Muster'  # Revisions-PDF und Audit-Protokoll
    assert member(nachname=None).full_name == 'Max'


def test_old_variants_are_gone():
    for name in ('display_name', 'display_name_with_spirit'):
        assert not hasattr(Member, name)


def test_state_digest_ignores_display_names_only():
    state = dict(event={'id': 1}, members=[dict(id=1, name='🐺 Maxi', active=True)],
                 eligible_members=[dict(id=1, name='🐺 Maxi')])
    renamed = dict(state, members=[dict(id=1, name='🦊 Neu', active=True)], eligible_members=[dict(id=1, name='🦊 Neu')])
    assert state_digest(state) == state_digest(renamed)
    assert digest(state) != digest(renamed)
    inactive = dict(state, members=[dict(id=1, name='🐺 Maxi', active=False)])
    assert state_digest(state) != state_digest(inactive)
    other = dict(state, eligible_members=[dict(id=2, name='🐺 Maxi')])
    assert state_digest(state) != state_digest(other)
