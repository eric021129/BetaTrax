from django.db import models
from django.utils import timezone


class Product(models.Model):
    product_id = models.CharField(max_length=50, primary_key=True)
    owner      = models.CharField(max_length=100, unique=True)
    developer  = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.product_id} (owner: {self.owner})"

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

    product_id   = models.CharField(max_length=50)
    version      = models.CharField(max_length=10)
    status       = models.CharField(max_length=10, choices=STATUS_CHOICES, default="NEW")
    severity     = models.CharField(max_length=10, choices=SEVERITY_CHOICES, blank=True)
    priority     = models.CharField(max_length=10, choices=PRIORITY_CHOICES, blank=True)
    title        = models.CharField(max_length=50)
    description  = models.TextField()
    steps        = models.TextField()
    tester_id    = models.CharField(max_length=100)
    tester_email = models.EmailField(blank=True)
    created_at = models.DateTimeField(blank=True, default=timezone.now)
    assigned_to  = models.CharField(max_length=100, blank=True)


    def __str__(self):
        return f"Defect {self.id} - {self.title}"