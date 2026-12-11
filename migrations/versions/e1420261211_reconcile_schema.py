"""Restore application columns and enum labels on PostgreSQL."""

from alembic import op
import sqlalchemy as sa

revision = 'e1420261211'
down_revision = 'd0120261206'
branch_labels = None
depends_on = None

ENUM_ADDITIONS = {
    'funktion': ('VEREINSPRAESIDENT', 'MARKETINGCHEF', 'REISEKOMMISSAR'),
    'eventtype': ('MONATSESSEN', 'GENERALVERSAMMLUNG'),
    'auditaction': (
        'BILLBRO_ENTER_BILL', 'BILLBRO_RECORD_GUESS', 'BILLBRO_MARK_ABSENT',
        'BILLBRO_MARK_PRESENT', 'BILLBRO_SET_TOTAL', 'BILLBRO_START_SESSION',
        'BILLBRO_SEND_REMINDER', 'BILLBRO_TOGGLE_STATUS', 'PUSH_SUBSCRIBE',
        'PUSH_UNSUBSCRIBE', 'EVENT_ORGANIZER_CHANGED', 'EVENT_SEND_REMINDER',
        'EVENT_DELETE', 'CHANGE_PASSWORD', 'REQUEST_PASSWORD_RESET',
        'RESET_PASSWORD', 'REQUEST_2FA_RESET', 'RESET_2FA', 'ENABLE_2FA',
        'ADMIN_RESET_PASSWORD', 'ADMIN_RESET_2FA',
    ),
}

LEGACY_LABELS = (
    ('funktion', 'members', 'funktion', 'PRAESIDENT', 'VEREINSPRAESIDENT'),
    ('funktion', 'members', 'funktion', 'MARKETINGKOMMISSAR', 'MARKETINGCHEF'),
    ('eventtype', 'events', 'event_typ', 'ESSEN', 'MONATSESSEN'),
)


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name != 'postgresql':
        raise RuntimeError('This schema reconciliation requires PostgreSQL.')

    bind.execute(sa.text("SET LOCAL lock_timeout = '2s'"))
    inspector = sa.inspect(bind)
    enum_labels = {
        entry['name']: set(entry['labels'])
        for entry in inspector.get_enums(schema='public')
    }
    for name in ENUM_ADDITIONS:
        if name not in enum_labels:
            raise RuntimeError(f'Missing PostgreSQL enum public.{name}')

    columns = (
        ('members', 'beitritt', sa.Date, True),
        ('events', 'billbro_closed', sa.Boolean, False),
    )
    missing = []
    for table, name, column_type, nullable in columns:
        current = next(
            (item for item in inspector.get_columns(table, schema='public')
             if item['name'] == name), None,
        )
        if current is None:
            missing.append((table, name, column_type, nullable))
        elif not isinstance(current['type'], column_type) or current['nullable'] != nullable:
            raise RuntimeError(f'Unexpected type or nullability for public.{table}.{name}')

    if any(table == 'events' for table, *_ in missing):
        bind.execute(sa.text('LOCK TABLE public.events IN ACCESS EXCLUSIVE MODE'))
        if bind.execute(sa.text('SELECT EXISTS (SELECT 1 FROM public.events)')).scalar_one():
            raise RuntimeError('Cannot infer billbro_closed for existing events.')

    for enum_name, table, column, legacy, _ in LEGACY_LABELS:
        if legacy not in enum_labels[enum_name]:
            continue
        bind.execute(sa.text(f'LOCK TABLE public.{table} IN SHARE ROW EXCLUSIVE MODE'))
        in_use = bind.execute(sa.text(
            f'SELECT EXISTS (SELECT 1 FROM public.{table} WHERE {column} = :label)'
        ).bindparams(sa.bindparam('label', value=legacy, literal_execute=True, type_=sa.String()))).scalar_one()
        if in_use:
            raise RuntimeError(f'Legacy enum label {enum_name}.{legacy} is in use.')

    for table, name, column_type, nullable in missing:
        op.add_column(table, sa.Column(name, column_type(), nullable=nullable), schema='public')

    # Rename unused historical labels only if the current spelling is absent.
    # If both already exist, preserve the type and leave the unused label in place.
    for enum_name, _, _, legacy, current in LEGACY_LABELS:
        labels = enum_labels[enum_name]
        if legacy in labels and current not in labels:
            op.execute(f"ALTER TYPE public.{enum_name} RENAME VALUE '{legacy}' TO '{current}'")
            labels.remove(legacy)
            labels.add(current)

    for enum_name, additions in ENUM_ADDITIONS.items():
        for label in additions:
            if label not in enum_labels[enum_name]:
                op.execute(f"ALTER TYPE public.{enum_name} ADD VALUE IF NOT EXISTS '{label}'")


def downgrade():
    # This revision can adopt columns and labels that predate Alembic. Dropping
    # them on downgrade would also delete data it did not create.
    raise RuntimeError('Automatic downgrade would risk losing existing schema or data.')
