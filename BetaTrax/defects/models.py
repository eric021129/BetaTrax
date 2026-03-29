from django.db import models

# Create your models here.
class Defect(models.Model):
    STATUS_CHOICES = [
        ("NEW", "New"),
        ("OPEN", "Open"),
        ("ASSIGNED", "Assigned"),
        ("FIXED", "Fixed"),
        ("RESOLVED", "Resolved"),
    ]
    
    SEVERITY_CHOICES = [
        ("LOW", "Low"),
        ("MINOR", "Minor"),
        ("MAJOR", "Major"),
        ("CRIT", "Critical"),
    ]
    
    PRIORITY_CHOICES = [
        ("LOW", "Low"),
        ("MEDIUM", "Medium"),
        ("HIGH", "High"),
        ("CRIT", "Critical"),
    ]


    version      = models.CharField(max_length=10)
    status       = models.CharField(max_length=10, choices=STATUS_CHOICES, default="NEW")
    severity     = models.CharField(max_length=10, choices=SEVERITY_CHOICES, blank=True)
    priority     = models.CharField(max_length=10, choices=PRIORITY_CHOICES, blank=True)
    title        = models.CharField(max_length=50)
    description  = models.TextField()
    steps        = models.TextField()
    tester_email = models.EmailField()
    assigned_to  = models.CharField(max_length=100, blank=True)