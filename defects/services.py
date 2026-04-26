from defects.models import DefectFixEvent, DefectReopenEvent


def classify_developer_effectiveness(developer):
    fixed_count = DefectFixEvent.objects.filter(developer=developer).count()
    if fixed_count < 20:
        return "Insufficient data"
    reopened_count = DefectReopenEvent.objects.filter(developer=developer).count()
    ratio = reopened_count / fixed_count
    if ratio < 1 / 32:
        return "Good"
    if ratio < 1 / 8:
        return "Fair"
    return "Poor"
