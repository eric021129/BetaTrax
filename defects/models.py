from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Product(models.Model):
    product_id = models.CharField(max_length=50, primary_key=True)
    name       = models.CharField(max_length=100, blank=True)
    version    = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"{self.product_id}"

class Tester(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.name} (Tester)"

class Developer(models.Model):
    user         = models.OneToOneField(User, on_delete=models.CASCADE)
    developer_id = models.CharField(max_length=100, primary_key=True)
    name         = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.name} (ID: {self.developer_id})"

class ProductOwner(models.Model):
    user     = models.OneToOneField(User, on_delete=models.CASCADE)
    owner_id = models.CharField(max_length=100, primary_key=True)
    name     = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.name} (ID: {self.owner_id})"

class ProductOwnerAndProduct(models.Model):
    product_owner = models.ForeignKey(ProductOwner, on_delete=models.CASCADE)
    product       = models.ForeignKey(Product, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.product_owner.name} - {self.product.product_id}"

class DeveloperAndProduct(models.Model):
    developer = models.ForeignKey(Developer, on_delete=models.CASCADE)
    product   = models.ForeignKey(Product, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.developer.name} - {self.product.product_id}"

class DuplicateDefect(models.Model):
    original_defect_id  = models.IntegerField()
    duplicate_defect_id = models.IntegerField()

    def __str__(self):
        return f"Defect {self.duplicate_defect_id} is a duplicate of Defect {self.original_defect_id}"

class RejectedDefect(models.Model):
    defect_id = models.IntegerField()
    reason    = models.TextField()

    def __str__(self):
        return f"Defect {self.defect_id} was rejected: {self.reason}"

class Defect(models.Model):
    STATUS_CHOICES = [
        ("NEW", "NEW"),
        ("DUPLICATE", "DUPLICATE"),
        ("OPEN", "OPEN"),
        ("ASSIGNED", "ASSIGNED"),
        ("FIXED", "FIXED"),
        ("RESOLVED", "RESOLVED"),
        ("REJECTED", "REJECTED"),
        ("CANNOT REPRODUCE", "CANNOT REPRODUCE"),
        ("REOPEN", "REOPEN"),
    ]

    SEVERITY_CHOICES = [
        ("LOW", "LOW"),
        ("MINOR", "MINOR"),
        ("MAJOR", "MAJOR"),
        ("CRIT", "CRIT"),
    ]

    PRIORITY_CHOICES = [
        ("LOW", "LOW"),
        ("MEDIUM", "MEDIUM"),
        ("HIGH", "HIGH"),
        ("CRIT", "CRIT"),
    ]

    product_id   = models.CharField(max_length=50)
    version      = models.CharField(max_length=10)
    status       = models.CharField(max_length=20, choices=STATUS_CHOICES, default="NEW")
    severity     = models.CharField(max_length=10, choices=SEVERITY_CHOICES, blank=True)
    priority     = models.CharField(max_length=10, choices=PRIORITY_CHOICES, blank=True)
    title        = models.CharField(max_length=50)
    description  = models.TextField()
    steps        = models.TextField()
    tester_email = models.EmailField(blank=True)
    created_at   = models.DateTimeField(blank=True, default=timezone.now)
    assigned_to  = models.CharField(max_length=100, blank=True)
    fixed_by     = models.ForeignKey(
        'Developer', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='current_fixes',
    )

    def __str__(self):
        return f"Defect {self.id} - {self.title}"

class DefectFixEvent(models.Model):
    defect    = models.ForeignKey(Defect, on_delete=models.CASCADE, related_name='fix_events')
    developer = models.ForeignKey('Developer', on_delete=models.CASCADE, related_name='fix_events')
    timestamp = models.DateTimeField(auto_now_add=True)

class DefectReopenEvent(models.Model):
    defect    = models.ForeignKey(Defect, on_delete=models.CASCADE, related_name='reopen_events')
    developer = models.ForeignKey('Developer', on_delete=models.CASCADE, related_name='reopen_events')
    timestamp = models.DateTimeField(auto_now_add=True)

class Comment(models.Model):
    defect     = models.ForeignKey(Defect, on_delete=models.CASCADE, related_name='comments')
    author_id  = models.CharField(max_length=100)
    text       = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Comment by {self.author_id} on Defect {self.defect_id}"
