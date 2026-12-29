
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils.dateparse import parse_date

from itemreporting.models import ItemReport
from userregistration.models import UserRegistration


def get_logged_in_student(request):
    """
    Retrieve the currently logged-in and email-verified student.
    """

    user_id = request.session.get('user_id')

    if not user_id:
        return None

    student = UserRegistration.objects.filter(
        id=user_id,
        is_email_verified=True
    ).first()

    return student


# --------------------------------------------------
# ITEM DASHBOARD - REPORT LOST / FOUND ITEMS
# --------------------------------------------------

def item_dashboard(request):

    student = get_logged_in_student(request)

    if student is None:
        request.session.flush()
        messages.error(request, "Please login first.")
        return redirect('user_login')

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

        photo = request.FILES.get('item_image')

        # --------------------------------------------------
        # VALIDATE REQUIRED FIELDS
        # --------------------------------------------------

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

        # --------------------------------------------------
        # VALIDATE REPORT TYPE
        # --------------------------------------------------

        if item_report not in ['lost', 'found']:

            messages.error(
                request,
                "Invalid report type."
            )

            return redirect('item_dashboard')

        # --------------------------------------------------
        # VALIDATE DATE
        # --------------------------------------------------

        date_reported = parse_date(date_value)

        if date_reported is None:

            messages.error(
                request,
                "Please enter a valid reporting date."
            )

            return redirect('item_dashboard')

        # --------------------------------------------------
        # FOUND ITEM MUST HAVE AN IMAGE
        # --------------------------------------------------

        if item_report == 'found' and not photo:

            messages.error(
                request,
                "Please upload an image when reporting a Found item."
            )

            return redirect('item_dashboard')

        # --------------------------------------------------
        # PREVENT SAME USER REPORTING SAME ITEM AS LOST
        # AND FOUND
        # --------------------------------------------------

        opposite_report = (
            'found' if item_report == 'lost' else 'lost'
        )

        duplicate = ItemReport.objects.filter(
            reporter=student,
            item_name__iexact=item_name,
            item_type__iexact=item_type,
            item_report=opposite_report
        ).exists()

        if duplicate:

            messages.error(
                request,
                "You cannot report the same item as both Lost and Found. "
                "You have already reported this item under the opposite category."
            )

            return redirect('item_dashboard')

        # --------------------------------------------------
        # CREATE ITEM REPORT
        # --------------------------------------------------

        ItemReport.objects.create(
            reporter=student,
            item_name=item_name,
            description=description,
            unique_recognition=unique_recognition,
            location=location,
            date_reported=date_reported,
            item_type=item_type,
            item_report=item_report,
            photo=photo,
            resolution_status='active'
        )

        messages.success(
            request,
            "Your item report has been submitted successfully!"
        )

        return redirect('item_dashboard')

    # --------------------------------------------------
    # DASHBOARD COUNTS
    # --------------------------------------------------

    lost_count = ItemReport.objects.filter(
        reporter=student,
        item_report__iexact='lost'
    ).count()

    found_count = ItemReport.objects.filter(
        reporter=student,
        item_report__iexact='found'
    ).count()

    context = {
        'student': student,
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


# --------------------------------------------------
# SEARCH LOST AND FOUND ITEMS
# --------------------------------------------------

from django.db.models import Q


def search_items(request):

    student = get_logged_in_student(request)

    if student is None:

        request.session.flush()

        messages.error(
            request,
            "Please login first."
        )

        return redirect('user_login')

    # --------------------------------------------------
    # GET SEARCH PARAMETERS
    # --------------------------------------------------

    search_name = request.GET.get(
        'search', ''
    ).strip()

    selected_report = request.GET.get(
        'item_report', ''
    ).strip().lower()

    selected_type = request.GET.get(
        'item_type', ''
    ).strip()

    # --------------------------------------------------
    # VALIDATE REPORT TYPE
    # --------------------------------------------------

    if selected_report not in ['', 'lost', 'found']:

        messages.error(
            request,
            "Invalid report type selected."
        )

        selected_report = ''

    # --------------------------------------------------
    # RETRIEVE ALL ACTIVE REPORTS FROM ALL STUDENTS
    # IMPORTANT: Do not filter using reporter=student
    # --------------------------------------------------

    items = ItemReport.objects.filter(
        resolution_status__iexact='active'
    )

    # --------------------------------------------------
    # SEARCH BY ITEM NAME, DESCRIPTION,
    # AND UNIQUE RECOGNITION
    # --------------------------------------------------

    if search_name:

        items = items.filter(
            Q(item_name__icontains=search_name) |
            Q(description__icontains=search_name) |
            Q(unique_recognition__icontains=search_name) |
            Q(location__icontains=search_name)
        )

        # --------------------------------------------------
    # FILTER BY LOST / FOUND
    # --------------------------------------------------

    if selected_report:

        items = items.filter(
            item_report__iexact=selected_report
        )

    # --------------------------------------------------
    # FILTER BY ITEM CATEGORY
    # --------------------------------------------------

    if selected_type:

        items = items.filter(
            item_type__iexact=selected_type
        )

    # --------------------------------------------------
    # INCLUDE REPORTER DETAILS
    # AND ORDER SEARCH RESULTS
    # --------------------------------------------------

    items = items.select_related(
        'reporter'
    ).order_by('-date_reported')

    # --------------------------------------------------
    # CONTEXT
    # --------------------------------------------------

    context = {
        'student': student,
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
# MY REPORTS
# --------------------------------------------------

def my_reports(request):

    student = get_logged_in_student(request)

    if student is None:

        request.session.flush()

        messages.error(
            request,
            "Please login first."
        )

        return redirect('user_login')

    reports = ItemReport.objects.filter(
        reporter=student
    ).order_by('-date_reported')

    lost_count = reports.filter(
        item_report__iexact='lost'
    ).count()

    found_count = reports.filter(
        item_report__iexact='found'
    ).count()

    context = {
        'student': student,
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

    student = get_logged_in_student(request)

    if student is None:

        request.session.flush()

        messages.error(
            request,
            "Please login first."
        )

        return redirect('user_login')

    if request.method == 'POST':

        dob_value = request.POST.get(
            'dob', ''
        ).strip()

        gender = request.POST.get(
            'gender', ''
        ).strip()

        dob = parse_date(dob_value)

        if not dob:

            messages.error(
                request,
                "Please enter a valid date of birth."
            )

        elif gender not in ['Male', 'Female', 'Other']:

            messages.error(
                request,
                "Please select a valid gender."
            )

        else:

            student.dob = dob
            student.gender = gender

            student.save()

            messages.success(
                request,
                "Your profile has been updated successfully!"
            )

            return redirect('update_profile')

    context = {
        'student': student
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
