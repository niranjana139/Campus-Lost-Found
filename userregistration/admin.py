
from django.contrib import admin
from .models import AdmissionNumber, UserRegistration


# --------------------------------------------------
# ADMISSION NUMBER ADMIN
# --------------------------------------------------

@admin.register(AdmissionNumber)
class AdmissionNumberAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'admission_number',
        'is_registered',
        'created_at',
    )

    list_filter = (
        'is_registered',
    )

    search_fields = (
        'admission_number',
    )

    ordering = (
        'admission_number',
    )

    list_per_page = 25

# --------------------------------------------------
# USER REGISTRATION ADMIN
# --------------------------------------------------

@admin.register(UserRegistration)
class UserRegistrationAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'username',
        'email',
        'admission_number',
        'dob',
        'gender',
        'registered_on',
    )

    search_fields = (
        'username',
        'email',
        'admission_number__admission_number',
    )

    list_filter = (
        'gender',
        'registered_on',
    )

    def student_name(self, obj):

        if obj.is_registered:
            return obj.student.username

        return "Not Registered"

    student_name.short_description = "Student Name"

    ordering = (
        '-registered_on',
    )

    list_per_page = 25

    readonly_fields = (
        'username',
        'email',
        'admission_number',
        'password',
        'dob',
        'gender',
        'registered_on',
    )

    def has_add_permission(self, request):
        return False
