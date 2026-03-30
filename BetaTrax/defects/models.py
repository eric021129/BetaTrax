from django.db import models

class Product(models.Model):
    product_id = models.CharField(max_length=50, unique=True)
    owner      = models.CharField(max_length=100)
    developer  = models.CharField(max_length=100, blank=True)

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


    product_id   = models.CharField(max_length=50, default='')
    version      = models.CharField(max_length=10)
    status       = models.CharField(max_length=10, choices=STATUS_CHOICES, default="NEW")
    severity     = models.CharField(max_length=10, choices=SEVERITY_CHOICES, blank=True)
    priority     = models.CharField(max_length=10, choices=PRIORITY_CHOICES, blank=True)
    title        = models.CharField(max_length=50)
    description  = models.TextField()
    steps        = models.TextField()
    tester_id    = models.CharField(max_length=100, blank=True)
    tester_email = models.EmailField(blank=True)
    assigned_to  = models.CharField(max_length=100, blank=True)
    created_at   = models.DateTimeField(auto_now_add=True)