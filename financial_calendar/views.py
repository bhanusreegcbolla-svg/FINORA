import calendar
from datetime import date

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from django.utils import timezone

from .models import FinancialEvent
from .forms import FinancialEventForm, DocumentUploadForm
from .ai_services import extract_financial_events


@login_required
def financial_calendar_view(request):

    today = timezone.localdate()

    # ---------------------------------
    # 1. GET SELECTED MONTH AND YEAR
    # ---------------------------------

    try:
        selected_month = int(
            request.GET.get('month', today.month)
        )

        selected_year = int(
            request.GET.get('year', today.year)
        )

        if not 1 <= selected_month <= 12:
            raise ValueError

        if not 1900 <= selected_year <= 2100:
            raise ValueError

    except (ValueError, TypeError):
        selected_month = today.month
        selected_year = today.year

    # ---------------------------------
    # 2. HANDLE MANUAL EVENT CREATION
    # ---------------------------------

    if request.method == 'POST':

        form = FinancialEventForm(request.POST)

        if form.is_valid():

            event = form.save(commit=False)
            event.user = request.user
            event.save()

            messages.success(
                request,
                'Financial event added successfully!'
            )

            return redirect(
                f'/financial-calendar/?month={selected_month}'
                f'&year={selected_year}'
            )

    else:
        form = FinancialEventForm()

    # ---------------------------------
    # 3. GET USER'S FINANCIAL EVENTS
    # ---------------------------------

    user_events = FinancialEvent.objects.filter(
        user=request.user
    )

    monthly_events = user_events.filter(
        due_date__year=selected_year,
        due_date__month=selected_month
    )

    # ---------------------------------
    # 4. CALCULATE OVERVIEW CARDS
    # ---------------------------------

    upcoming_payments = monthly_events.filter(
        event_type=FinancialEvent.EXPENSE,
        status=FinancialEvent.UPCOMING,
        due_date__gte=today
    )

    overdue_payments = monthly_events.filter(
        event_type=FinancialEvent.EXPENSE,
        status=FinancialEvent.UPCOMING,
        due_date__lt=today
    )

    # Include paid expenses and received income.
    completed_payments = monthly_events.filter(
        status__in=[
            FinancialEvent.PAID,
            FinancialEvent.RECEIVED
        ]
    )

    expected_income = monthly_events.filter(
        event_type=FinancialEvent.INCOME,
        status=FinancialEvent.UPCOMING
    )

    # All unpaid expenses, including overdue payments.
    total_amount_due = monthly_events.filter(
        event_type=FinancialEvent.EXPENSE,
        status=FinancialEvent.UPCOMING
    ).aggregate(
        total=Sum('amount')
    )['total'] or 0

    completed_amount = completed_payments.aggregate(
        total=Sum('amount')
    )['total'] or 0

    expected_income_amount = expected_income.aggregate(
        total=Sum('amount')
    )['total'] or 0

    # ---------------------------------
    # 5. CALENDAR FILTER
    # ---------------------------------

    selected_filter = request.GET.get('filter', 'all')

    filtered_events = monthly_events

    if selected_filter == 'upcoming':

        filtered_events = upcoming_payments

    elif selected_filter == 'due':

        # Show all unpaid expenses.
        filtered_events = monthly_events.filter(
            event_type=FinancialEvent.EXPENSE,
            status=FinancialEvent.UPCOMING
        )

    elif selected_filter == 'income':

        filtered_events = expected_income

    elif selected_filter == 'overdue':

        filtered_events = overdue_payments

    elif selected_filter == 'completed':

        filtered_events = completed_payments

    else:

        selected_filter = 'all'

    filtered_events = filtered_events.order_by(
        'due_date',
        'created_at'
    )

    # ---------------------------------
    # 6. GENERATE CALENDAR DAYS
    # ---------------------------------

    calendar_data = calendar.Calendar(
        firstweekday=6
    ).monthdayscalendar(
        selected_year,
        selected_month
    )

    events_by_day = {}

    for event in filtered_events:

        day = event.due_date.day

        if day not in events_by_day:
            events_by_day[day] = []

        events_by_day[day].append(event)

    calendar_weeks = []

    for week in calendar_data:

        week_days = []

        for day in week:

            week_days.append({

                'day': day,

                'events': events_by_day.get(day, []),

                'is_today': (
                    day != 0
                    and date(
                        selected_year,
                        selected_month,
                        day
                    ) == today
                )

            })

        calendar_weeks.append(week_days)

    # ---------------------------------
    # 7. PREVIOUS AND NEXT MONTH
    # ---------------------------------

    if selected_month == 1:

        previous_month = 12
        previous_year = selected_year - 1

    else:

        previous_month = selected_month - 1
        previous_year = selected_year

    if selected_month == 12:

        next_month = 1
        next_year = selected_year + 1

    else:

        next_month = selected_month + 1
        next_year = selected_year

    # ---------------------------------
    # 8. PAGE CONTEXT
    # ---------------------------------

    context = {

        'form': form,

        'today': today,

        'selected_month': selected_month,
        'selected_year': selected_year,

        'month_name': calendar.month_name[selected_month],

        'previous_month': previous_month,
        'previous_year': previous_year,

        'next_month': next_month,
        'next_year': next_year,

        'calendar_weeks': calendar_weeks,

        'selected_filter': selected_filter,

        # Overview counts
        'upcoming_count': upcoming_payments.count(),
        'overdue_count': overdue_payments.count(),
        'completed_count': completed_payments.count(),
        'income_count': expected_income.count(),

        # Overview amounts
        'total_amount_due': total_amount_due,
        'completed_amount': completed_amount,
        'expected_income_amount': expected_income_amount,

        # Event collections
        'monthly_events': monthly_events,
        'filtered_events': filtered_events,

    }

    return render(
        request,
        'financial_calendar/financial_calendar.html',
        context
    )
@login_required
def upload_financial_document(request):

    if request.method != 'POST':
        return redirect('financial_calendar:financial_calendar')

    form = DocumentUploadForm(request.POST, request.FILES)

    # Validate uploaded document
    if not form.is_valid():

        for field_errors in form.errors.values():
            for error in field_errors:
                messages.error(request, error)

        return redirect(
            'financial_calendar:financial_calendar'
        )

    uploaded_file = form.cleaned_data['document']

    try:

        # Extract financial information using Gemini
        extracted_events = extract_financial_events(
            uploaded_file
        )

        if not extracted_events:

            messages.warning(
                request,
                'No financial events were found in this document.'
            )

            return redirect(
                'financial_calendar:financial_calendar'
            )

        if len(extracted_events) > 100:

            messages.error(
                request,
                'Too many events were extracted. Please upload a smaller document.'
            )

            return redirect(
                'financial_calendar:financial_calendar'
            )

        # Temporarily store extracted information in the session
        request.session['extracted_financial_events'] = extracted_events

        # Open review page
        return render(
            request,
            'financial_calendar/review_extracted_events.html',
            {
                'events': extracted_events,
            }
        )

    except (ValueError, RuntimeError) as error:

        messages.error(
            request,
            f'Document processing failed: {error}'
        )

        return redirect(
            'financial_calendar:financial_calendar'
        )
@login_required
def save_extracted_events(request):

    if request.method != 'POST':
        return redirect('financial_calendar:financial_calendar')

    # Retrieve extracted events from the user's session
    extracted_events = request.session.get(
        'extracted_financial_events'
    )

    if not extracted_events:
        messages.error(
            request,
            'No extracted events found. Please upload your document again.'
        )
        return redirect('financial_calendar:financial_calendar')

    # Check the submitted event count
    try:
        event_count = int(request.POST.get('event_count', 0))
    except (ValueError, TypeError):
        messages.error(request, 'Invalid event submission.')
        return redirect('financial_calendar:financial_calendar')

    if event_count != len(extracted_events) or not 0 < event_count <= 100:
        messages.error(
            request,
            'The submitted event information is invalid.'
        )
        return redirect('financial_calendar:financial_calendar')

    validated_events = []
    errors = []

    # Validate every event before saving anything
    for index in range(event_count):

        event_data = {
            'title': request.POST.get(f'title_{index}', '').strip(),
            'event_type': request.POST.get(f'event_type_{index}', ''),
            'amount': request.POST.get(f'amount_{index}', '').strip() or None,
            'category': request.POST.get(f'category_{index}', '').strip(),
            'due_date': request.POST.get(f'due_date_{index}', ''),
            'notes': request.POST.get(f'notes_{index}', '').strip(),
        }

        form = FinancialEventForm(data=event_data)

        if form.is_valid():
            validated_events.append(form)
        else:
            errors.append(
                f"Event {index + 1}: {form.errors.as_text()}"
            )

    # Do not save anything if even one event is invalid
    if errors:

        messages.error(
            request,
            'Please correct the following information: ' + ' | '.join(errors)
        )

        return redirect(
            'financial_calendar:financial_calendar'
        )

    # Save all validated events
    for form in validated_events:

        event = form.save(commit=False)
        event.user = request.user
        event.status = FinancialEvent.UPCOMING
        event.save()

    # Clear temporary extracted information
    request.session.pop('extracted_financial_events', None)

    messages.success(
        request,
        f'{event_count} financial event(s) successfully added to your calendar!'
    )

    return redirect(
        'financial_calendar:financial_calendar'
    )