from django.db import models
from django.conf import settings

# --------------------------------------------------
# ADMIN-MANAGED ADMISSION NUMBERS
# --------------------------------------------------

class AdmissionNumber(models.Model):

    admission_number = models.CharField(
        max_length=30,
        unique=True
    )

    is_registered = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.admission_number

    class Meta:
        ordering = ['admission_number']
        verbose_name = "Admission Number"
        verbose_name_plural = "Admission Numbers"


# --------------------------------------------------
# USER REGISTRATION
# --------------------------------------------------

class UserRegistration(models.Model):
    
    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]

    username = models.CharField(
        max_length=100,
        unique=True
    )

    email = models.EmailField(
        unique=True
    )

    admission_number = models.OneToOneField(
        AdmissionNumber,
        on_delete=models.PROTECT,
        related_name='student'
    )

    password = models.CharField(
        max_length=128
    )
    dob = models.DateField()

    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES
    )

    registered_on = models.DateTimeField(
        auto_now_add=True
    )

    student_name=models.CharField(max_length=10,default='')
 
    is_email_verified = models.BooleanField(default=False)
    
    def __str__(self):
        return self.username

    class Meta:
        ordering = ['-registered_on']
        verbose_name = "Registered User"
        verbose_name_plural = "Registered Users"

# ==================================================
# STAFF ID
# ==================================================

class StaffID(models.Model):

    staff_id = models.CharField(
        max_length=30,
        unique=True
    )

    is_registered = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.staff_id

    class Meta:
        ordering = ['staff_id']


# ==================================================
# STAFF REGISTRATION
# ==================================================

class StaffRegistration(models.Model):

    APPROVAL_STATUS = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]

    username = models.CharField(
        max_length=100,
        unique=True
    )

    email = models.EmailField(unique=True)

    staff_id = models.OneToOneField(
        StaffID,
        on_delete=models.PROTECT,
        related_name='staff'
    )

    password = models.CharField(max_length=128)

    department = models.CharField(max_length=100)

    designation = models.CharField(max_length=100)

    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES
    )

    is_email_verified = models.BooleanField(default=False)

    approval_status = models.CharField(
        max_length=10,
        choices=APPROVAL_STATUS,
        default='Pending'
    )

    registered_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username

    class Meta:
        ordering = ['-registered_on']



class PasswordResetRequest(models.Model):

    ACCOUNT_TYPES = [
        ('student', 'Student'),
        ('staff', 'Staff'),
    ]

    REQUEST_STATUS = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    account_type = models.CharField(
        max_length=10,
        choices=ACCOUNT_TYPES
    )

    # Link to the existing student account
    student = models.ForeignKey(
        'userregistration.UserRegistration',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='password_reset_requests'
    )

    # Link to the existing staff account
    staff = models.ForeignKey(
        'userregistration.StaffRegistration',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='password_reset_requests'
    )

    # Account details submitted with the request
    email = models.EmailField()

    institution_id = models.CharField(
        max_length=30
    )

    reason = models.TextField()

    # Store only the hashed requested password
    requested_password_hash = models.CharField(
        max_length=128,blank=True,default=''
    )

    status = models.CharField(
        max_length=10,
        choices=REQUEST_STATUS,
        default='Pending'
    )

    # Administrator who reviewed the request
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )
    identity_verified = models.BooleanField(default=False)

    verification_notes = models.TextField(
    blank=True,
    default=''
    )
    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ['-created_at']

        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        account_type='student',
                        student__isnull=False,
                        staff__isnull=True
                    )
                    |
                    models.Q(
                        account_type='staff',
                        staff__isnull=False,
                        student__isnull=True
                    )
                ),
                name='valid_password_reset_account'
            )
        ]

    def __str__(self):
        return f"{self.email} - {self.status}"

