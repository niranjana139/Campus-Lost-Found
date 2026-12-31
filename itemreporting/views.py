
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils.dateparse import parse_date
from django.db.models import Q
from django.db import IntegrityError, transaction
from django.core.files.images import get_image_dimensions
from django.core.exceptions import ValidationError

from itemreporting.models import ItemReport

from userregistration.models import (
    UserRegistration,
    StaffRegistration
)

from matching.models import ItemClaim


# --------------------------------------------------
# GET LOGGED-IN USER
# --------------------------------------------------

def get_logged_in_user(request):
    """
    Retrieve the logged-in student or staff member.
    """

    account_type = request.session.get('account_type')

    if account_type == 'student':

        user_id = request.session.get('user_id')

        if not user_id:
            return None, None

        user = UserRegistration.objects.filter(
            id=user_id,
            is_email_verified=True
        ).first()

        return user, 'student'

    elif account_type == 'staff':

        staff_user_id = request.session.get('staff_user_id')

        if not staff_user_id:
            return None, None

        user = StaffRegistration.objects.filter(
            id=staff_user_id,
            is_email_verified=True
        ).first()

        return user, 'staff'

    return None, None


# --------------------------------------------------
# GET REPORTER FILTER
# --------------------------------------------------

def get_reporter_filter(user, account_type):

    if account_type == 'student':
        return {'reporter': user}

    return {'staff_reporter': user}


# --------------------------------------------------
# ITEM DASHBOARD - REPORT LOST / FOUND ITEMS
# --------------------------------------------------

def item_dashboard(request):

    user, account_type = get_logged_in_user(request)

    if user is None:

        request.session.flush()

        messages.error(request, "Please login first.")

        return redirect('user_login')

    reporter_filter = get_reporter_filter(user, account_type)

    if request.method == 'POST':

        item_report = request.POST.get(
            'item_report', ''
        ).strip().lower()

        item_type = request.POST.get(
            'item_type', ''
        ).strip()

        item_name = request.POST.get(
            'item_name', ''
        ).strip()

        description = request.POST.get(
            'description', ''
        ).strip()

        unique_recognition = request.POST.get(
            'unique_recognition', ''
        ).strip()

        date_value = request.POST.get(
            'date_reported', ''
        ).strip()

        location = request.POST.get(
            'location', ''
        ).strip()

        # GET UPLOADED IMAGE
        photo = request.FILES.get('item_image')

        # REQUIRED FIELD VALIDATION
        if not all([
            item_report,
            item_type,
            item_name,
            description,
            date_value,
            location
        ]):

            messages.error(
                request,
                "Please fill in all required fields."
            )

            return redirect('item_dashboard')

        # REPORT TYPE VALIDATION
        if item_report not in ['lost', 'found']:

            messages.error(
                request,
                "Invalid report type."
            )

            return redirect('item_dashboard')

        # CATEGORY VALIDATION
        valid_categories = [
            choice[0]
            for choice in ItemReport.ITEM_CATEGORIES
        ]

        if item_type not in valid_categories:

            messages.error(
                request,
                "Please select a valid item category."
            )

            return redirect('item_dashboard')

        # DATE VALIDATION
        date_reported = parse_date(date_value)

        if date_reported is None:

            messages.error(
                request,
                "Please enter a valid reporting date."
            )

            return redirect('item_dashboard')

        # FOUND ITEM MUST HAVE AN IMAGE
        if item_report == 'found' and not photo:

            messages.error(
                request,
                "Please upload an image when reporting a Found item."
            )

            return redirect('item_dashboard')

        # IMAGE VALIDATION
        if photo:

            try:

                # Check whether the uploaded file is a valid image
                dimensions = get_image_dimensions(photo)

                if not dimensions:

                    messages.error(
                        request,
                        "Please upload a valid image file."
                    )

                    return redirect('item_dashboard')

                # Optional maximum upload size: 5 MB
                if photo.size > 5 * 1024 * 1024:

                    messages.error(
                        request,
                        "Image size must not exceed 5 MB."
                    )

                    return redirect('item_dashboard')

                # Reset file pointer before saving
                photo.seek(0)

            except (ValidationError, OSError, ValueError):

                messages.error(
                    request,
                    "The uploaded image is invalid or corrupted."
                )

                return redirect('item_dashboard')

        # PREVENT SAME REPORTER FROM REPORTING
        # THE SAME ITEM AS BOTH LOST AND FOUND

        opposite_report = (
            'found' if item_report == 'lost' else 'lost'
        )

        duplicate = ItemReport.objects.filter(
            **reporter_filter,
            item_name__iexact=item_name,
            item_type__iexact=item_type,
            item_report=opposite_report,
            unique_recognition__iexact=unique_recognition
        ).exists()

        if duplicate:

            messages.error(
                request,
                "You cannot report the same item as both Lost and Found."
            )

            return redirect('item_dashboard')

        # PREPARE REPORT DATA
        report_data = {
            'item_name': item_name,
            'description': description,
            'unique_recognition': unique_recognition,
            'location': location,
            'date_reported': date_reported,
            'item_type': item_type,
            'item_report': item_report,
            'resolution_status': 'active'
        }

        # ASSIGN REPORTER
        if account_type == 'student':

            report_data['reporter'] = user

        else:

            report_data['staff_reporter'] = user

        # SAVE REPORT AND IMAGE USING DJANGO IMAGEFIELD STORAGE
        new_report = ItemReport(**report_data)

        if photo:

            new_report.photo.save(
                photo.name,
                photo,
                save=False
            )

        new_report.save()

        messages.success(
            request,
            "Your item report and image have been submitted successfully!"
        )

        return redirect('item_dashboard')

    # DASHBOARD COUNTS
    lost_count = ItemReport.objects.filter(
        **reporter_filter,
        item_report__iexact='lost'
    ).count()

    found_count = ItemReport.objects.filter(
        **reporter_filter,
        item_report__iexact='found'
    ).count()

    context = {
        'student': user,
        'user': user,
        'account_type': account_type,
        'lost_count': lost_count,
        'found_count': found_count,
    }

    return render(
        request,
        'item_dashboard.html',
        context
    )


# --------------------------------------------------
# SEARCH LOST AND FOUND ITEMS
# --------------------------------------------------

def search_items(request):

    user, account_type = get_logged_in_user(request)

    if user is None:

        request.session.flush()

        messages.error(
            request,
            "Please login first."
        )

        return redirect('user_login')

    search_name = request.GET.get(
        'search', ''
    ).strip()

    selected_report = request.GET.get(
        'item_report', ''
    ).strip().lower()

    selected_type = request.GET.get(
        'item_type', ''
    ).strip()

    if selected_report not in ['', 'lost', 'found']:

        messages.error(
            request,
            "Invalid report type selected."
        )

        selected_report = ''

    # RETRIEVE ALL ACTIVE LOST AND FOUND REPORTS
    items = ItemReport.objects.filter(
        resolution_status__iexact='active'
    )

    # SEARCH BY NAME, DESCRIPTION, RECOGNITION OR LOCATION
    if search_name:

        items = items.filter(
            Q(item_name__icontains=search_name) |
            Q(description__icontains=search_name) |
            Q(unique_recognition__icontains=search_name) |
            Q(location__icontains=search_name)
        )

    # FILTER BY REPORT TYPE
    if selected_report:

        items = items.filter(
            item_report__iexact=selected_report
        )

    # FILTER BY CATEGORY
    if selected_type:

        items = items.filter(
            item_type__iexact=selected_type
        )

    # RETRIEVE REPORTER DETAILS AND PHOTO
    items = items.select_related(
        'reporter',
        'staff_reporter'
    ).order_by('-date_reported')

    context = {
        'student': user,
        'user': user,
        'account_type': account_type,
        'items': items,
        'search_name': search_name,
        'selected_report': selected_report,
        'selected_type': selected_type,
        'result_count': items.count(),
    }

    return render(
        request,
        'search_results.html',
        context
    )


# --------------------------------------------------
# CLAIM A LOST OR FOUND ITEM
# --------------------------------------------------

def claim_item(request, item_id):

    user, account_type = get_logged_in_user(request)

    if user is None:

        request.session.flush()

        messages.error(
            request,
            "Please login first."
        )

        return redirect('user_login')

    selected_item = get_object_or_404(
        ItemReport,
        item_id=item_id,
        resolution_status__iexact='active'
    )

    if selected_item.item_report.lower() == 'found':

        required_report_type = 'lost'

        page_title = 'Select Your Lost Item'

        instruction = (
            'Select the Lost item you previously reported '
            'that matches this Found item.'
        )

    elif selected_item.item_report.lower() == 'lost':

        required_report_type = 'found'

        page_title = 'Select Your Found Item'

        instruction = (
            'Select the Found item you previously reported '
            'that matches this Lost item.'
        )

    else:

        messages.error(
            request,
            "Invalid item report type."
        )

        return redirect('search_items')

    reporter_filter = get_reporter_filter(
        user,
        account_type
    )

    own_items = ItemReport.objects.filter(
        **reporter_filter,
        item_report__iexact=required_report_type,
        resolution_status__iexact='active'
    ).order_by('-date_reported')

    if not own_items.exists():

        messages.warning(
            request,
            f"You do not have any active {required_report_type.title()} "
            "reports available to select."
        )

        return redirect('search_items')

    # SUBMIT CLAIM
    if request.method == 'POST':

        selected_own_item_id = request.POST.get(
            'selected_item_id', ''
        ).strip()

        if not selected_own_item_id.isdigit():

            messages.error(
                request,
                "Please select a valid item."
            )

            return redirect(
                'claim_item',
                item_id=item_id
            )

        own_item = own_items.filter(
            item_id=int(selected_own_item_id)
        ).first()

        if not own_item:

            messages.error(
                request,
                "The selected item is invalid or does not belong to your account."
            )

            return redirect(
                'claim_item',
                item_id=item_id
            )

        # ASSIGN LOST AND FOUND REPORTS
        if selected_item.item_report.lower() == 'found':

            lost_item = own_item
            found_item = selected_item

        else:

            lost_item = selected_item
            found_item = own_item

        if lost_item.item_id == found_item.item_id:

            messages.error(
                request,
                "You cannot claim an item against itself."
            )

            return redirect(
                'claim_item',
                item_id=item_id
            )

        # CHECK ACTIVE STATUS
        if (
            lost_item.resolution_status.lower() != 'active'
            or found_item.resolution_status.lower() != 'active'
        ):

            messages.error(
                request,
                "One of the selected items is no longer active."
            )

            return redirect('search_items')

        # CHECK APPROVED CLAIM
        already_approved = ItemClaim.objects.filter(
            found_item=found_item,
            claim_status='Approved'
        ).exists()

        if already_approved:

            messages.error(
                request,
                "This Found item has already been approved for another claim."
            )

            return redirect('search_items')

        # CHECK DUPLICATE CLAIM
        duplicate_filter = {
            'lost_item': lost_item,
            'found_item': found_item,
        }

        if account_type == 'student':

            duplicate_filter['student'] = user

        else:

            duplicate_filter['staff'] = user

        if ItemClaim.objects.filter(**duplicate_filter).exists():

            messages.warning(
                request,
                "You have already submitted a claim for this Lost and Found item combination."
            )

            return redirect('search_items')

        # CREATE CLAIM
        try:

            with transaction.atomic():

                claim_data = {
                    'lost_item': lost_item,
                    'found_item': found_item,
                    'claim_status': 'Pending',
                }

                if account_type == 'student':

                    claim_data['student'] = user

                else:

                    claim_data['staff'] = user

                ItemClaim.objects.create(**claim_data)

            messages.success(
                request,
                "Your claim has been submitted successfully to the administrator."
            )

            return redirect('search_items')

        except IntegrityError:

            messages.error(
                request,
                "This claim could not be submitted because a duplicate or conflicting claim exists."
            )

            return redirect('search_items')

    context = {
        'student': user,
        'user': user,
        'account_type': account_type,
        'selected_item': selected_item,
        'own_items': own_items,
        'required_report_type': required_report_type,
        'page_title': page_title,
        'instruction': instruction,
    }

    return render(
        request,
        'claim_item.html',
        context
    )


# --------------------------------------------------
# MY REPORTS
# --------------------------------------------------

def my_reports(request):

    user, account_type = get_logged_in_user(request)

    if user is None:

        request.session.flush()

        messages.error(
            request,
            "Please login first."
        )

        return redirect('user_login')

    reporter_filter = get_reporter_filter(
        user,
        account_type
    )

    reports = ItemReport.objects.filter(
        **reporter_filter
    ).order_by('-date_reported')

    lost_count = reports.filter(
        item_report__iexact='lost'
    ).count()

    found_count = reports.filter(
        item_report__iexact='found'
    ).count()

    context = {
        'student': user,
        'user': user,
        'account_type': account_type,
        'reports': reports,
        'lost_count': lost_count,
        'found_count': found_count,
    }

    return render(
        request,
        'my_reports.html',
        context
    )


# --------------------------------------------------
# UPDATE PROFILE
# --------------------------------------------------

def update_profile(request):

    user, account_type = get_logged_in_user(request)

    if user is None:

        request.session.flush()

        messages.error(
            request,
            "Please login first."
        )

        return redirect('user_login')

    if request.method == 'POST':

        gender = request.POST.get(
            'gender', ''
        ).strip()

        if gender not in ['Male', 'Female', 'Other']:

            messages.error(
                request,
                "Please select a valid gender."
            )

        else:

            user.gender = gender

            if account_type == 'student':

                dob_value = request.POST.get(
                    'dob', ''
                ).strip()

                dob = parse_date(dob_value)

                if not dob:

                    messages.error(
                        request,
                        "Please enter a valid date of birth."
                    )

                    return redirect('update_profile')

                user.dob = dob

            else:

                department = request.POST.get(
                    'department', ''
                ).strip()

                designation = request.POST.get(
                    'designation', ''
                ).strip()

                if not department or not designation:

                    messages.error(
                        request,
                        "Department and designation are required."
                    )

                    return redirect('update_profile')

                user.department = department
                user.designation = designation

            user.save()

            messages.success(
                request,
                "Your profile has been updated successfully!"
            )

            return redirect('update_profile')

    context = {
        'student': user,
        'user': user,
        'account_type': account_type,
    }

    return render(
        request,
        'update_profile.html',
        context
    )


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

def logout(request):

    request.session.flush()

    messages.success(
        request,
        "You have been logged out successfully."
    )

    return redirect('user_login')
