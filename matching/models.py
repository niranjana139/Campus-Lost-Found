
from django.db import models
from django.db.models import Q


class ItemMatch(models.Model):

    MATCH_STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
        ('Resolved', 'Resolved'),
        ('Awaiting Admin Notification', 'Awaiting Admin Notification'),
    ]

    id = models.AutoField(primary_key=True)

    # Lost item
    lost_item = models.ForeignKey(
        'itemreporting.ItemReport',
        on_delete=models.CASCADE,
        related_name='lost_matches'
    )

    # Found item
    found_item = models.ForeignKey(
        'itemreporting.ItemReport',
        on_delete=models.CASCADE,
        related_name='found_matches'
    )

    # --------------------------------------------------
    # AI MATCHING SCORES
    # --------------------------------------------------

    ai_similarity_score = models.FloatField(
        null=True,
        blank=True,
        help_text="Overall AI matching score (0-100)"
    )

    text_similarity = models.FloatField(
        null=True,
        blank=True,
        help_text="Semantic description similarity (0-100)"
    )

    item_name_similarity = models.FloatField(
        null=True,
        blank=True,
        help_text="Item name similarity (0-100)"
    )

    unique_recognition_similarity = models.FloatField(
        null=True,
        blank=True,
        help_text="Unique identification similarity (0-100)"
    )

    location_similarity = models.FloatField(
        null=True,
        blank=True,
        help_text="Location similarity (0-100)"
    )

    date_similarity = models.FloatField(
        null=True,
        blank=True,
        help_text="Date similarity (0-100)"
    )

    # Optional image comparison
    image_similarity = models.FloatField(
        null=True,
        blank=True
    )

    # AI explanation
    ai_explanation = models.TextField(
        blank=True,
        default=''
    )

    # AI model information
    ai_model = models.CharField(
        max_length=100,
        blank=True,
        default=''
    )

    ai_analyzed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    # --------------------------------------------------
    # EXISTING MATCH STATUS
    # --------------------------------------------------

    match_status = models.CharField(
        max_length=40,
        choices=MATCH_STATUS_CHOICES,
        default='Pending'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:

        ordering = ['-created_at']

        constraints = [
            models.UniqueConstraint(
                fields=['lost_item', 'found_item'],
                name='unique_lost_found_match'
            )
        ]

    def __str__(self):

        return (
            f"Match #{self.id}: "
            f"{self.lost_item.item_name} - "
            f"{self.found_item.item_name}"
        )


class ItemClaim(models.Model):

    CLAIM_STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    claim_id = models.AutoField(primary_key=True)

    # Student claimant
    student = models.ForeignKey(
        'userregistration.UserRegistration',
        on_delete=models.CASCADE,
        related_name='item_claims',
        null=True,
        blank=True
    )

    # Staff claimant
    staff = models.ForeignKey(
        'userregistration.StaffRegistration',
        on_delete=models.CASCADE,
        related_name='item_claims',
        null=True,
        blank=True
    )

    # Lost item
    lost_item = models.ForeignKey(
        'itemreporting.ItemReport',
        on_delete=models.CASCADE,
        related_name='lost_item_claims'
    )

    # Found item
    found_item = models.ForeignKey(
        'itemreporting.ItemReport',
        on_delete=models.CASCADE,
        related_name='found_item_claims'
    )

    claim_status = models.CharField(
        max_length=20,
        choices=CLAIM_STATUS_CHOICES,
        default='Pending'
    )

    claimed_at = models.DateTimeField(auto_now_add=True)

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:

        ordering = ['-claimed_at']

        constraints = [

            # Exactly one claimant: student OR staff
            models.CheckConstraint(
                condition=(
                    Q(student__isnull=False, staff__isnull=True)
                    |
                    Q(student__isnull=True, staff__isnull=False)
                ),
                name='valid_item_claimant'
            ),

            # Prevent duplicate student claims
            models.UniqueConstraint(
                fields=['student', 'lost_item', 'found_item'],
                condition=Q(student__isnull=False),
                name='unique_student_lost_found_claim'
            ),

            # Prevent duplicate staff claims
            models.UniqueConstraint(
                fields=['staff', 'lost_item', 'found_item'],
                condition=Q(staff__isnull=False),
                name='unique_staff_lost_found_claim'
            ),

            # Only one approved claim per found item
            models.UniqueConstraint(
                fields=['found_item'],
                condition=Q(claim_status='Approved'),
                name='one_approved_claim_per_found_item'
            ),
        ]

    def __str__(self):

        claimant = self.student or self.staff

        return (
            f"Claim #{self.claim_id} - "
            f"{claimant.username} - "
            f"{self.claim_status}"
        )
