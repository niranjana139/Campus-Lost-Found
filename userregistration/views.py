from django.contrib.auth.password_validation import validate_password
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from django.db import transaction, IntegrityError
from django.views.decorators.http import require_http_methods
from django.utils.dateparse import parse_date
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.conf import settings
from django.core import signing
from django.urls import reverse
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes

from .models import (
    AdmissionNumber,
    UserRegistration,
    StaffID,
    StaffRegistration,
    PasswordResetRequest
)


# ==================================================
# STUDENT REGISTRATION
# ==================================================

@require_http_methods(["GET", "POST"])
def user_register(request):

    if request.method == "POST":

        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip().lower()
        admission_number = request.POST.get(
            'admission_number', ''
        ).strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        dob = request.POST.get('dob', '')
        gender = request.POST.get('gender', '')

        if not all([
            username, email, admission_number,
            password, confirm_password, dob, gender
        ]):
            messages.error(request, "All fields are required.")
            return redirect('user_register')

        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return redirect('user_register')

        if len(password) < 8:
            messages.error(
                request,
                "Password must contain at least 8 characters."
            )
            return redirect('user_register')

        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Enter a valid email address.")
            return redirect('user_register')

        date_of_birth = parse_date(dob)

        if date_of_birth is None:
            messages.error(request, "Enter a valid date of birth.")
            return redirect('user_register')

        if gender not in ['Male', 'Female', 'Other']:
            messages.error(request, "Select a valid gender.")
            return redirect('user_register')

        # Check username across both account types
        if (
            UserRegistration.objects.filter(
                username__iexact=username
            ).exists()
            or StaffRegistration.objects.filter(
                username__iexact=username
            ).exists()
        ):
            messages.error(request, "Username already exists.")
            return redirect('user_register')

        # Check email across both account types
        if (
            UserRegistration.objects.filter(
                email__iexact=email
            ).exists()
            or StaffRegistration.objects.filter(
                email__iexact=email
            ).exists()
        ):
            messages.error(request, "Email is already registered.")
            return redirect('user_register')

        try:

            with transaction.atomic():

                try:
                    admission = AdmissionNumber.objects.select_for_update().get(
                        admission_number=admission_number
                    )
                except AdmissionNumber.DoesNotExist:
                    messages.error(
                        request,
                        "Invalid admission number. Please enter an admin-approved admission number."
                    )
                    return redirect('user_register')

                if admission.is_registered:
                    messages.error(
                        request,
                        "This admission number is already registered."
                    )
                    return redirect('user_register')

                user = UserRegistration.objects.create(
                    username=username,
                    email=email,
                    admission_number=admission,
                    password=make_password(password),
                    dob=date_of_birth,
                    gender=gender,
                    is_email_verified=False
                )

                token = signing.dumps(
                    {
                        'user_id': user.id,
                        'email': user.email
                    },
                    salt='email-verification'
                )

                uid = urlsafe_base64_encode(force_bytes(user.id))

                verification_url = request.build_absolute_uri(
                    reverse(
                        'verify_email',
                        kwargs={
                            'uidb64': uid,
                            'token': token
                        }
                    )
                )

                try:
                    send_mail(
                        subject='Verify Your Lost and Found Account',
                        message=f"""
Hello {username},

Thank you for registering with the Campus Lost and Found System.

Please click the following link to verify your email address:

{verification_url}

This verification link is valid for 24 hours.

If you did not initiate this registration, please ignore this email.
""",
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[email],
                        fail_silently=False
                    )

                except Exception:
                    user.delete()

                    messages.error(
                        request,
                        "We couldn't send a verification email. "
                        "Please check your email address and try again."
                    )
                    return redirect('user_register')

        except IntegrityError:
            messages.error(
                request,
                "Registration failed. Username, email or admission number may already be used."
            )
            return redirect('user_register')

        messages.success(
            request,
            "A verification link has been sent to your email. "
            "Please verify your email to complete registration."
        )

        return redirect('user_login')

    return render(request, 'user_register.html')


# ==================================================
# STUDENT EMAIL VERIFICATION
# ==================================================

@require_http_methods(["GET"])
def verify_email(request, uidb64, token):

    try:

        uid = force_str(urlsafe_base64_decode(uidb64))

        data = signing.loads(
            token,
            salt='email-verification',
            max_age=86400
        )

        user = UserRegistration.objects.get(
            id=uid,
            email=data['email']
        )

        if user.is_email_verified:
            messages.info(
                request,
                "Your email has already been verified. Please login."
            )
            return redirect('user_login')

        with transaction.atomic():

            admission = AdmissionNumber.objects.select_for_update().get(
                id=user.admission_number_id
            )

            if admission.is_registered:
                messages.error(
                    request,
                    "This admission number has already been registered."
                )
                return redirect('user_login')

            user.is_email_verified = True
            user.save(update_fields=['is_email_verified'])

            admission.is_registered = True
            admission.save(update_fields=['is_registered'])

        messages.success(
            request,
            "Email verified successfully! Your student registration is complete. Please login."
        )

        return redirect('user_login')

    except signing.SignatureExpired:
        messages.error(
            request,
            "Your verification link has expired. Please register again or request a new link."
        )

    except (signing.BadSignature, ValueError, TypeError, KeyError):
        messages.error(request, "Invalid verification link.")

    except (UserRegistration.DoesNotExist, AdmissionNumber.DoesNotExist):
        messages.error(request, "User account or admission number not found.")

    return redirect('user_login')


# ==================================================
# STAFF REGISTRATION
# ==================================================

@require_http_methods(["GET", "POST"])
def staff_register(request):

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip().lower()
        staff_id_value = request.POST.get('staff_id', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        department = request.POST.get('department', '').strip()
        designation = request.POST.get('designation', '').strip()
        gender = request.POST.get('gender', '').strip()

        # Required fields
        if not all([
            username, email, staff_id_value,
            password, confirm_password,
            department, designation, gender
        ]):
            messages.error(request, "All fields are required.")
            return redirect('staff_register')

        # Password validation
        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return redirect('staff_register')

        if len(password) < 8:
            messages.error(
                request,
                "Password must contain at least 8 characters."
            )
            return redirect('staff_register')

        # Email validation
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Enter a valid email address.")
            return redirect('staff_register')

        # Gender validation
        if gender not in ['Male', 'Female', 'Other']:
            messages.error(request, "Select a valid gender.")
            return redirect('staff_register')

        # Check username across student and staff accounts
        if (
            UserRegistration.objects.filter(
                username__iexact=username
            ).exists()
            or StaffRegistration.objects.filter(
                username__iexact=username
            ).exists()
        ):
            messages.error(request, "Username already exists.")
            return redirect('staff_register')

        # Check email across student and staff accounts
        if (
            UserRegistration.objects.filter(
                email__iexact=email
            ).exists()
            or StaffRegistration.objects.filter(
                email__iexact=email
            ).exists()
        ):
            messages.error(request, "Email is already registered.")
            return redirect('staff_register')

        try:

            with transaction.atomic():

                # Validate Staff ID entered by the administrator
                try:
                    staff_id_record = StaffID.objects.select_for_update().get(
                        staff_id__iexact=staff_id_value
                    )
                except StaffID.DoesNotExist:
                    messages.error(
                        request,
                        "Invalid Staff ID. Please enter a Staff ID provided by your college administrator."
                    )
                    return redirect('staff_register')

                # Check whether Staff ID is already used
                if staff_id_record.is_registered:
                    messages.error(
                        request,
                        "This Staff ID has already been registered."
                    )
                    return redirect('staff_register')

                # Create pending staff account
                staff = StaffRegistration.objects.create(
                    username=username,
                    email=email,
                    staff_id=staff_id_record,
                    password=make_password(password),
                    department=department,
                    designation=designation,
                    gender=gender,
                    is_email_verified=False,
                    approval_status='Pending'
                )

                # Reserve Staff ID
                staff_id_record.is_registered = True
                staff_id_record.save(update_fields=['is_registered'])

                # Generate staff email verification token
                token = signing.dumps(
                    {
                        'staff_user_id': staff.id,
                        'email': staff.email
                    },
                    salt='staff-email-verification'
                )

                uid = urlsafe_base64_encode(force_bytes(staff.id))

                verification_url = request.build_absolute_uri(
                    reverse(
                        'verify_staff_email',
                        kwargs={
                            'uidb64': uid,
                            'token': token
                        }
                    )
                )

                # Send verification email
                try:
                    send_mail(
                        subject='Verify Your Campus Lost and Found Staff Account',
                        message=f"""
Hello {username},

Thank you for registering as a staff member with the Campus Lost and Found System.

Your Staff ID: {staff_id_record.staff_id}

Your registration is currently awaiting approval from your college administrator.

Please verify your email address by clicking the link below:

{verification_url}

This verification link is valid for 24 hours.

Your account will be available for login only after:
1. Your email address has been verified.
2. Your college administrator has approved your registration.

If you did not initiate this registration, please ignore this email.
""",
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[email],
                        fail_silently=False
                    )

                except Exception:
                    # Delete staff registration and release Staff ID
                    staff.delete()

                    staff_id_record.is_registered = False
                    staff_id_record.save(update_fields=['is_registered'])

                    messages.error(
                        request,
                        "We couldn't send a verification email. "
                        "Please check your email address and try again."
                    )
                    return redirect('staff_register')

        except IntegrityError:
            messages.error(
                request,
                "Staff registration failed. The username, email or Staff ID may already be in use."
            )
            return redirect('staff_register')

        messages.success(
            request,
            "Staff registration submitted successfully. "
            "Please verify your email and wait for administrator approval."
        )

        return redirect('user_login')

    return render(request, 'staff_register.html')


# ==================================================
# STAFF EMAIL VERIFICATION
# ==================================================

@require_http_methods(["GET"])


def verify_staff_email(request, uidb64, token):

    try:

        # Decode staff ID
        staff_id = urlsafe_base64_decode(
            uidb64
        ).decode()

        # Retrieve staff account
        staff = StaffRegistration.objects.get(
            id=staff_id
        )

        # Validate verification token
        token_data = loads(
            token,
            salt='staff-email-verification',
            max_age=86400
        )

        if (
            token_data.get('staff_user_id') != staff.id
            or token_data.get('email') != staff.email
        ):

            messages.error(
                request,
                "Invalid verification link."
            )

            return redirect('user_login')

        # Verify email
        if not staff.is_email_verified:

            staff.is_email_verified = True

            staff.save(
                update_fields=['is_email_verified']
            )

        messages.success(
            request,
            "Your email has been verified successfully. You can now log in."
        )

        return redirect('user_login')

    except StaffRegistration.DoesNotExist:

        messages.error(
            request,
            "Staff account not found."
        )

    except SignatureExpired:

        messages.error(
            request,
            "Your verification link has expired. Please register again or request a new link."
        )

    except (BadSignature, ValueError, TypeError):

        messages.error(
            request,
            "Invalid verification link."
        )

    return redirect('user_login')

# ==================================================
# COMMON STUDENT AND STAFF LOGIN
# ==================================================

@require_http_methods(["GET", "POST"])


def user_login(request):

    if request.method == 'POST':

        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')

        if not email or not password:

            messages.error(
                request,
                "Please enter your email and password."
            )

            return redirect('user_login')

        # ---------------------------------------
        # STUDENT LOGIN
        # ---------------------------------------

        student = UserRegistration.objects.filter(
            email__iexact=email
        ).first()

        if student:

            if not check_password(password, student.password):

                messages.error(
                    request,
                    "Invalid email or password."
                )

                return redirect('user_login')

            if not student.is_email_verified:

                messages.error(
                    request,
                    "Please verify your email before logging in."
                )

                return redirect('user_login')

            request.session.flush()

            request.session['user_id'] = student.id
            request.session['username'] = student.username
            request.session['email'] = student.email
            request.session['account_type'] = 'student'

            messages.success(
                request,
                "Student login successful!"
            )

            return redirect('item_dashboard')

        # ---------------------------------------
        # STAFF LOGIN
        # ---------------------------------------

        staff = StaffRegistration.objects.filter(
            email__iexact=email
        ).first()

        if staff:

            if not check_password(password, staff.password):

                messages.error(
                    request,
                    "Invalid email or password."
                )

                return redirect('user_login')

            if not staff.is_email_verified:

                messages.error(
                    request,
                    "Please verify your email before logging in."
                )

                return redirect('user_login')

            request.session.flush()

            request.session['staff_user_id'] = staff.id
            request.session['username'] = staff.username
            request.session['email'] = staff.email
            request.session['account_type'] = 'staff'

            messages.success(
                request,
                "Staff login successful!"
            )

            return redirect('item_dashboard')

        # ---------------------------------------
        # ACCOUNT NOT FOUND
        # ---------------------------------------

        messages.error(
            request,
            "No account found with the provided email address."
        )

        return redirect('user_login')

    return render(request, 'user_login.html')


# ==================================================
# USER DASHBOARD
# ==================================================

def dashboard(request):

    if request.session.get('account_type') == 'staff':

        staff_id = request.session.get('staff_user_id')

        staff = StaffRegistration.objects.filter(
            id=staff_id,
            is_email_verified=True,
            approval_status='Approved'
        ).first()

        if staff is None:
            request.session.flush()
            messages.error(request, "Please login to continue.")
            return redirect('user_login')

        return render(
            request,
            'dashboard.html',
            {'user': staff, 'account_type': 'staff'}
        )

    user_id = request.session.get('user_id')

    if not user_id:
        messages.error(request, "Please login to continue.")
        return redirect('user_login')

    user = UserRegistration.objects.filter(
        id=user_id,
        is_email_verified=True
    ).first()

    if user is None:
        request.session.flush()
        messages.error(request, "Please login to continue.")
        return redirect('user_login')

    return render(
        request,
        'dashboard.html',
        {'user': user, 'account_type': 'student'}
    )


# ==================================================
# USER LOGOUT
# ==================================================

def user_logout(request):

    request.session.flush()

    messages.success(
        request,
        "You have been logged out successfully."
    )

    return redirect('user_login')


# ==================================================
# HOME
# ==================================================

def home(request):
    return render(request, 'home.html')


def password_reset_request(request):

    if request.method == 'POST':

        account_type = request.POST.get('account_type', '').strip()
        email = request.POST.get('email', '').strip()
        institution_id = request.POST.get('institution_id', '').strip()
        reason = request.POST.get('reason', '').strip()

        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        # 1. Validate mandatory fields
        if not all([
            account_type,
            email,
            institution_id,
            reason,
            new_password,
            confirm_password
        ]):
            messages.error(request, "Please fill in all the fields.")
            return redirect('password_reset_request')

        # 2. Validate account type
        if account_type not in ['student', 'staff']:
            messages.error(request, "Invalid account type.")
            return redirect('password_reset_request')

        # 3. Validate password confirmation
        if new_password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return redirect('password_reset_request')

        # 4. Validate password strength
        try:
            validate_password(new_password)
        except ValidationError as error:
            for message in error.messages:
                messages.error(request, message)

            return redirect('password_reset_request')

        student = None
        staff = None

        # 5. Identify the registered account
        if account_type == 'student':

            student = UserRegistration.objects.filter(
                email__iexact=email,
                admission_number__admission_number=institution_id,
                is_email_verified=True
            ).select_related('admission_number').first()

            if not student:
                messages.error(
                    request,
                    "The supplied student details could not be verified. "
                    "Please check your registered email and Admission Number."
                )
                return redirect('password_reset_request')

        elif account_type == 'staff':

            staff = StaffRegistration.objects.filter(
                email__iexact=email,
                staff_id__staff_id=institution_id,
                is_email_verified=True
            ).select_related('staff_id').first()

            if not staff:
                messages.error(
                    request,
                    "The supplied staff details could not be verified. "
                    "Please check your registered email and Staff ID."
                )
                return redirect('password_reset_request')

        # 6. Check for an existing pending request
        account_filter = (
            {'student': student}
            if student
            else {'staff': staff}
        )

        existing_request = PasswordResetRequest.objects.filter(
            **account_filter,
            status='Pending'
        ).first()

        if existing_request:
            messages.warning(
                request,
                "You already have a pending password-reset request. "
                "Please contact the administrator for an update."
            )
            return redirect('password_reset_request')

        # 7. Hash the requested password
        hashed_password = make_password(new_password)

        # 8. Create the password-reset request
        PasswordResetRequest.objects.create(
            account_type=account_type,
            student=student,
            staff=staff,
            email=email,
            institution_id=institution_id,
            reason=reason,
            requested_password_hash=hashed_password,
            status='Pending'
        )

        messages.success(
            request,
            "Your password-reset request has been submitted successfully. "
            "Your existing password will remain unchanged until "
            "the administrator approves your request."
        )

        return redirect('user_login')

    return render(
        request,
        'password_reset_request.html'
    )
    