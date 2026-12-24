# Create your models here.
from django.db import models
class ItemReport(models.Model):
    ITEM_CATEGORIES = [('Electronics', 'electronics'),
    ('Stationary', 'stationary'),
    ('Others', 'others')]
    REPORT_ITEM_STATUS=[('lost','Lost'),
    ('found','Found')]
    RESOLUTION_STATUS_CHOICES = [
    ('active', 'Active'),
    ('resolved', 'Resolved'),
    ]
    item_id = models.AutoField(primary_key=True)
    item_name = models.CharField(max_length=100)
    description = models.TextField(default='')
    unique_recognition=models.TextField(default='')
    location = models.CharField(max_length=100)
    date_reported = models.DateField(auto_now_add=False)
    item_type = models.CharField(max_length=20, choices=ITEM_CATEGORIES, default='other')
    item_report=models.CharField(max_length=20, choices=REPORT_ITEM_STATUS, default='lost')
     # Image is optional for lost items and mandatory for found items
    photo = models.ImageField(
        upload_to='item_photos/',
        null=True,
        blank=True
    )
      # Connect item report to the student
    reporter = models.ForeignKey(
        'userregistration.UserRegistration',
        on_delete=models.CASCADE,
        related_name='item_reports',
        null=True,
        blank=True
    )
    resolution_status = models.CharField(
    max_length=20,
    choices=RESOLUTION_STATUS_CHOICES,
    default='active'
)
