"""Pure F8 aggregation: equal weight per rating, missing categories excluded."""
from statistics import mean


class RatingSummaryService:
    CATEGORIES = ('food', 'drinks', 'service')

    @classmethod
    def summarize(cls, ratings, precision=1):
        rows = list(ratings)
        result = {'count': len(rows), 'category_counts': {}}
        for category in cls.CATEGORIES:
            values = [getattr(row, category + '_rating') for row in rows
                      if getattr(row, category + '_rating') is not None]
            result[category] = round(mean(values), precision) if values else None
            result['category_counts'][category] = len(values)
        values = [row.mean_rating for row in rows if row.mean_rating is not None]
        result['overall'] = round(mean(values), precision) if values else None
        return result
