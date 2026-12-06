"""One task-based primary navigation model; presentation never grants permissions."""


class NavigationService:
    ITEMS = (
        dict(area='dashboard', label='Dashboard', endpoint='dashboard.index'),
        dict(area='events', label='Events', endpoint='events.index'),
        dict(area='ggl', label='GGL', endpoint='ggl.index'),
        dict(area='club', label='Verein', endpoint='member.index'),
    )
    # Explicit task exceptions take precedence over a route's owning module.
    ENDPOINTS = {
        'admin.create_event': 'events',
        'member.profile': None, 'member.security': None, 'member.technical': None,
        'member.google_email_save': None, 'member.google_email_resend': None,
        'member.google_email_verify': None, 'member.calendar_feed_enable': None,
        'member.calendar_feed_regenerate': None, 'member.calendar_feed_disable': None,
    }
    BLUEPRINTS = {
        'dashboard': 'dashboard', 'events': 'events', 'billbro': 'events', 'ratings': 'events',
        'ggl': 'ggl', 'member': 'club', 'admin': 'club', 'docs': 'club',
        'accounting': 'club', 'merch_rounds': 'club',
        'auth': None, 'public': None, 'calendar_feed': None, 'cron': None,
        'notifications': None, 'push_notifications': None,
    }

    @classmethod
    def area(cls, endpoint):
        if not endpoint:
            return None
        if endpoint in cls.ENDPOINTS:
            return cls.ENDPOINTS[endpoint]
        return cls.BLUEPRINTS.get(endpoint.partition('.')[0])

    @classmethod
    def context(cls, endpoint):
        return dict(primary_navigation=cls.ITEMS, navigation_area=cls.area(endpoint))
