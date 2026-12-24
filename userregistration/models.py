from django.db import models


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