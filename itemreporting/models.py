
from django.db import models


class ItemReport(models.Model):

    ITEM_CATEGORIES = [
        ('Electronics', 'Electronics'),
        ('Stationary', 'Stationary'),
        ('Others', 'Others'),
    ]

    REPORT_ITEM_STATUS = [
        ('lost', 'Lost'),
        ('found', 'Found'),
    ]

    RESOLUTION_STATUS_CHOICES = [
        ('active', 'Active'),
        ('resolved', 'Resolved'),
    ]

    item_id = models.AutoField(primary_key=True)

    item_name = models.CharField(max_length=100)

    description = models.TextField(default='')

    unique_recognition = models.TextField(default='')

    location = models.CharField(max_length=100)

    date_reported = models.DateField()

    item_type = models.CharField(
        max_length=20,
        choices=ITEM_CATEGORIES,
        default='Others'
    )

    item_report = models.CharField(
        max_length=20,
        choices=REPORT_ITEM_STATUS,
        default='lost'
    )

    # Image is optional for lost items and mandatory for found items
    photo = models.ImageField(
        upload_to='item_photos/',
        null=True,
        blank=True
    )

    # Student reporter
    reporter = models.ForeignKey(
        'userregistration.UserRegistration',
        on_delete=models.CASCADE,
        related_name='item_reports',
        null=True,
        blank=True
    )

    # Staff reporter
    staff_reporter = models.ForeignKey(
        'userregistration.StaffRegistration',
        on_delete=models.CASCADE,
        related_name='staff_item_reports',
        null=True,
        blank=True
    )

    resolution_status = models.CharField(
        max_length=20,
        choices=RESOLUTION_STATUS_CHOICES,
        default='active'
    )

    def __str__(self):
        return f"{self.item_name} - {self.item_report}"
