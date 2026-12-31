from django.contrib import admin, messages
from django.db import transaction
from django.shortcuts import redirect
from django.urls import path, reverse
from django.utils import timezone

from .models import PasswordResetRequest
from .models import (
    AdmissionNumber,
    UserRegistration,
    StaffID,
    StaffRegistration,
    PasswordResetRequest
)


# --------------------------------------------------
# ADMISSION NUMBER ADMIN
# --------------------------------------------------

@admin.register(AdmissionNumber)
class AdmissionNumberAdmin(admin.ModelAdmin):

    list_display = (
        'admission_number',
        'is_registered',
        'student_name',
        'created_at'
    )

    search_fields = ('admission_number',)

    list_filter = ('is_registered',)

    readonly_fields = ('created_at',)

    ordering = ('admission_number',)

    def student_name(self, obj):
        if obj.is_registered:
            student = UserRegistration.objects.filter(
                admission_number=obj
            ).first()

            if student:
                return student.username

        return 'Not Registered'

    student_name.short_description = 'Registered Student'


# --------------------------------------------------
# STUDENT REGISTRATION ADMIN
# --------------------------------------------------

@admin.register(UserRegistration)
class UserRegistrationAdmin(admin.ModelAdmin):

    list_display = (
        'username',
        'email',
        'admission_number',
        'gender',
        'is_email_verified',
        'registered_on'
    )

    search_fields = (
        'username',
        'email',
        'admission_number__admission_number'
    )

    list_filter = (
        'gender',
        'is_email_verified'
    )

    readonly_fields = (
        'password',
        'registered_on'
    )

    ordering = ('-registered_on',)


# --------------------------------------------------
# STAFF ID ADMIN
# --------------------------------------------------

@admin.register(StaffID)
class StaffIDAdmin(admin.ModelAdmin):

    list_display = (
        'staff_id',
        'is_registered',
        'created_at'
    )

    search_fields = ('staff_id',)

    list_filter = ('is_registered',)

    readonly_fields = ('created_at',)

    ordering = ('staff_id',)


# --------------------------------------------------
# STAFF REGISTRATION ADMIN
# --------------------------------------------------

@admin.register(StaffRegistration)
class StaffRegistrationAdmin(admin.ModelAdmin):

    list_display = (
        'username',
        'email',
        'staff_id',
        'department',
        'designation',
        'is_email_verified',
        'approval_status',
        'is_email_verified',
        'registered_on'
    )

    search_fields = (
        'username',
        'email',
        'staff_id__staff_id',
        'department'
    )

    list_filter = (
        'department',
        'gender',
        'is_email_verified',
        'approval_status'
    )

    readonly_fields = (
        'password',
        'staff_id',
        'is_email_verified',
        'registered_on'
    )

    ordering = ('-registered_on',)

    def save_model(self, request, obj, form, change):

        super().save_model(request, obj, form, change)

        if (
            obj.approval_status == 'Approved'
            and obj.is_email_verified
            and not obj.is_email_verified
        ):

            try:
                send_mail(
                    subject='Campus Lost and Found - Staff Account Approved',
                    message=f"""
Hello {obj.username},

Your staff registration has been approved.

You can now log in to the Campus Lost and Found application.

Regards,
Campus Lost and Found Administration
""",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[obj.email],
                    fail_silently=False
                )

                obj.is_email_verified = True
                obj.save(update_fields=['is_email_verified'])

                self.message_user(
                    request,
                    'Approval email sent successfully.',
                    messages.SUCCESS
                )

            except Exception as e:
                self.message_user(
                    request,
                    f'Approval email sending failed: {e}',
                    messages.ERROR
                )




@admin.register(PasswordResetRequest)
class PasswordResetRequestAdmin(admin.ModelAdmin):

    change_form_template = 'change_form.html'

    list_display = (
        'id',
        'account_type',
        'email',
        'institution_id',
        'status',
        'identity_verified',
        'created_at',
    )

    list_filter = (
        'account_type',
        'status',
        'identity_verified',
        'created_at',
    )

    search_fields = (
        'email',
        'institution_id',
        'student__username',
        'staff__username',
    )

    readonly_fields = (
        'account_type',
        'student',
        'staff',
        'email',
        'institution_id',
        'reason',
        'requested_password_hash',
        'status',
        'reviewed_by',
        'reviewed_at',
        'created_at',
    )

    fieldsets = (
        ('Account Details', {
            'fields': (
                'account_type',
                'student',
                'staff',
                'email',
                'institution_id',
            )
        }),

        ('Password Reset Request', {
            'fields': (
                'reason',
                'requested_password_hash',
                'created_at',
            )
        }),

        ('Identity Verification', {
            'fields': (
                'identity_verified',
                'verification_notes',
            )
        }),

        ('Administrator Review', {
            'fields': (
                'status',
                'reviewed_by',
                'reviewed_at',
            )
        }),
    )

    # ------------------------------------------------
    # QUERYSET
    # ------------------------------------------------

    def get_queryset(self, request):

        return super().get_queryset(request).select_related(
            'student',
            'staff',
            'reviewed_by',
        )

    # ------------------------------------------------
    # ADMIN PERMISSION CHECK
    # ------------------------------------------------

    def has_approval_permission(self, request):

        return (
            request.user.is_authenticated
            and request.user.is_active
            and request.user.is_superuser
        )

    # ------------------------------------------------
    # CUSTOM ADMIN URLS
    # ------------------------------------------------

    def get_urls(self):

        custom_urls = [
            path(
                '<int:request_id>/approve/',
                self.admin_site.admin_view(
                    self.approve_request
                ),
                name='password-reset-approve'
            ),

            path(
                '<int:request_id>/reject/',
                self.admin_site.admin_view(
                    self.reject_request
                ),
                name='password-reset-reject'
            ),
        ]

        return custom_urls + super().get_urls()

    # ------------------------------------------------
    # REQUEST DETAIL REDIRECT
    # ------------------------------------------------

    def get_change_url(self, request_id):

        return reverse(
            'admin:userregistration_passwordresetrequest_change',
            args=[request_id]
        )

    # ------------------------------------------------
    # APPROVE REQUEST
    # ------------------------------------------------

    def approve_request(self, request, request_id):

        if request.method != 'POST':

            messages.error(
                request,
                "Approval must be submitted through a POST request."
            )

            return redirect(self.get_change_url(request_id))

        if not self.has_approval_permission(request):

            messages.error(
                request,
                "You are not authorized to approve password reset requests."
            )

            return redirect(self.get_change_url(request_id))

        try:

            with transaction.atomic():

                reset_request = (
                    PasswordResetRequest.objects
                    .select_for_update()
                    .get(pk=request_id)
                )

                # Check request status

                if reset_request.status != 'Pending':

                    raise ValueError(
                        "This request has already been processed."
                    )

                # Check identity verification

                if not reset_request.identity_verified:

                    raise ValueError(
                        "Please verify the user's identity first."
                    )

                if not reset_request.verification_notes.strip():

                    raise ValueError(
                        "Please enter identity verification notes."
                    )

                # Check pending password hash

                if not reset_request.requested_password_hash:

                    raise ValueError(
                        "Requested password hash is missing."
                    )

                # Update student password

                if reset_request.account_type == 'student':

                    student = reset_request.student

                    if not student:

                        raise ValueError(
                            "Student account not found."
                        )

                    student.password = (
                        reset_request.requested_password_hash
                    )

                    student.save(
                        update_fields=['password']
                    )

                # Update staff password

                elif reset_request.account_type == 'staff':

                    staff = reset_request.staff

                    if not staff:

                        raise ValueError(
                            "Staff account not found."
                        )

                    staff.password = (
                        reset_request.requested_password_hash
                    )

                    staff.save(
                        update_fields=['password']
                    )

                else:

                    raise ValueError(
                        "Invalid account type."
                    )

                # Update request status

                reset_request.status = 'Approved'
                reset_request.reviewed_by = request.user
                reset_request.reviewed_at = timezone.now()

                # Clear pending password hash

                reset_request.requested_password_hash = ''

                reset_request.save(
                    update_fields=[
                        'status',
                        'reviewed_by',
                        'reviewed_at',
                        'requested_password_hash',
                    ]
                )

            messages.success(
                request,
                "Password reset request approved successfully. "
                "The new password is now active."
            )

        except PasswordResetRequest.DoesNotExist:

            messages.error(
                request,
                "Password reset request not found."
            )

        except ValueError as error:

            messages.error(
                request,
                str(error)
            )

        return redirect(self.get_change_url(request_id))

    # ------------------------------------------------
    # REJECT REQUEST
    # ------------------------------------------------

    def reject_request(self, request, request_id):

        if request.method != 'POST':

            messages.error(
                request,
                "Rejection must be submitted through a POST request."
            )

            return redirect(self.get_change_url(request_id))

        if not self.has_approval_permission(request):

            messages.error(
                request,
                "You are not authorized to reject password reset requests."
            )

            return redirect(self.get_change_url(request_id))

        try:

            with transaction.atomic():

                reset_request = (
                    PasswordResetRequest.objects
                    .select_for_update()
                    .get(pk=request_id)
                )

                if reset_request.status != 'Pending':

                    raise ValueError(
                        "This request has already been processed."
                    )

                # Update request status

                reset_request.status = 'Rejected'
                reset_request.reviewed_by = request.user
                reset_request.reviewed_at = timezone.now()

                # Discard pending password hash

                reset_request.requested_password_hash = ''

                reset_request.save(
                    update_fields=[
                        'status',
                        'reviewed_by',
                        'reviewed_at',
                        'requested_password_hash',
                    ]
                )

            messages.success(
                request,
                "Password reset request rejected successfully."
            )

        except PasswordResetRequest.DoesNotExist:

            messages.error(
                request,
                "Password reset request not found."
            )

        except ValueError as error:

            messages.error(
                request,
                str(error)
            )

        return redirect(self.get_change_url(request_id))

    # ------------------------------------------------
    # CUSTOM ADMIN FORM SUBMISSION
    # ------------------------------------------------

    def change_view(
        self,
        request,
        object_id,
        form_url='',
        extra_context=None
    ):

        extra_context = extra_context or {}

        extra_context['show_approval_actions'] = True

        return super().change_view(
            request,
            object_id,
            form_url,
            extra_context=extra_context
        )
