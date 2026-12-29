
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

from .models import AdmissionNumber, UserRegistration


# --------------------------------------------------
# USER REGISTRATION
# --------------------------------------------------

@require_http_methods(["GET", "POST"])
def user_register(request):

    if request.method == "POST":

        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip().lower()
        admission_number = request.POST.get('admission_number', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        dob = request.POST.get('dob', '')
        gender = request.POST.get('gender', '')

        # 1. Check empty fields
        if not all([
            username, email, admission_number,
            password, confirm_password, dob, gender
        ]):
            messages.error(request, "All fields are required.")
            return redirect('user_register')

        # 2. Validate password
        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return redirect('user_register')

        # 3. Validate email format
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Enter a valid email address.")
            return redirect('user_register')

        # 4. Validate date of birth
        date_of_birth = parse_date(dob)

        if date_of_birth is None:
            messages.error(request, "Enter a valid date of birth.")
            return redirect('user_register')

        # 5. Validate gender
        if gender not in ['Male', 'Female', 'Other']:
            messages.error(request, "Select a valid gender.")
            return redirect('user_register')

        # 6. Check username
        if UserRegistration.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return redirect('user_register')

        # 7. Check email
        if UserRegistration.objects.filter(email=email).exists():
            messages.error(request, "Email is already registered.")
            return redirect('user_register')

        try:

            with transaction.atomic():

                # 8. Validate admission number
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

                # 9. Check whether admission number is already registered
                if admission.is_registered:
                    messages.error(
                        request,
                        "This admission number is already registered."
                    )
                    return redirect('user_register')

                # 10. Create pending user account
                user = UserRegistration.objects.create(
                    username=username,
                    email=email,
                    admission_number=admission,
                    password=make_password(password),
                    dob=date_of_birth,
                    gender=gender,
                    is_email_verified=False
                )

                # 11. Generate verification token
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

                # 12. Send verification email
                try:
                    send_mail(
                        subject='Verify Your Lost and Found Account',

                        message=f"""
Hello {username},

Thank you for registering with the Lost and Found Management System.

Please click the link below to verify your email address and activate your account:

{verification_url}

This verification link is valid for 24 hours.

If you did not initiate this registration, please ignore this email.
""",

                        from_email=settings.DEFAULT_FROM_EMAIL,

                        recipient_list=[email],

                        fail_silently=False
                    )

                except Exception:
                    # Remove pending account if email cannot be sent
                    user.delete()

                    messages.error(
                        request,
                        "We couldn't send a verification email to the given mail ID. Please check the email address and try again."
                    )

                    return redirect('user_register')

            messages.success(
                request,
                "A verification link has been sent to your email. Please verify your email to complete registration."
            )

            return redirect('user_login')

        except IntegrityError:

            messages.error(
                request,
                "Registration failed. Username, email or admission number may already be used."
            )

            return redirect('user_register')

    return render(request, 'user_register.html')


# --------------------------------------------------
# EMAIL VERIFICATION
# --------------------------------------------------

@require_http_methods(["GET"])
def verify_email(request, uidb64, token):

    try:

        # Decode user ID
        uid = force_str(urlsafe_base64_decode(uidb64))

        # Validate token and expiry (24 hours)
        data = signing.loads(
            token,
            salt='email-verification',
            max_age=86400
        )

        # Fetch user
        user = UserRegistration.objects.get(
            id=uid,
            email=data['email']
        )

        if user.is_email_verified:

            messages.info(
                request,
                "Your email address has already been verified. Please login."
            )

            return redirect('user_login')

        # Verify admission number and activate account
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
            "Email verified successfully! Your registration is complete. Please login."
        )

        return redirect('user_login')

    except signing.SignatureExpired:

        messages.error(
            request,
            "Your verification link has expired. Please register again or request a new verification link."
        )

    except (signing.BadSignature, ValueError, TypeError):

        messages.error(
            request,
            "Invalid verification link."
        )

    except (UserRegistration.DoesNotExist, AdmissionNumber.DoesNotExist):

        messages.error(
            request,
            "User account or admission number not found."
        )

    return redirect('user_login')



# --------------------------------------------------
# USER LOGIN
# --------------------------------------------------
def user_login(request):

    if request.method == 'POST':

        emailValue = request.POST.get('email', '').strip().lower()
        passwordValue = request.POST.get('password', '')

        user = UserRegistration.objects.filter(
            email__iexact=emailValue
        ).first()

        if user is None:
            messages.error(request, "Invalid email address.")

        elif not check_password(passwordValue, user.password):
            messages.error(request, "Invalid password.")

        elif not user.is_email_verified:
            messages.warning(
                request,
                "Please verify your email address before logging in."
            )

        else:
            request.session['user_id'] = user.id
            request.session['username'] = user.username
            request.session['email'] = user.email

            messages.success(request, "Login successful!")

            return redirect('item_dashboard')

    return render(request, 'user_login.html')


# --------------------------------------------------
# USER DASHBOARD
# --------------------------------------------------

def dashboard(request):

    user_id = request.session.get('user_id')

    if not user_id:
        messages.error(request, "Please login to continue.")
        return redirect('user_login')

    try:

        user = UserRegistration.objects.get(
            id=user_id,
            is_email_verified=True
        )

    except UserRegistration.DoesNotExist:

        request.session.flush()

        return redirect('user_login')

    return render(
        request,
        'dashboard.html',
        {'user': user}
    )


# --------------------------------------------------
# USER LOGOUT
# --------------------------------------------------

def user_logout(request):

    request.session.flush()

    messages.success(
        request,
        "You have been logged out successfully."
    )

    return redirect('user_login')


def home(request):
    return render(request, 'home.html')
