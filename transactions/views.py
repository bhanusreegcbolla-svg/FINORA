import csv
import calendar

from datetime import date, datetime
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import (
    Sum, Count, Case, When, Value, CharField, F, Q
)
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .models import Transaction
from .forms import TransactionForm


# ==================================================
# CONSTANTS
# ==================================================

INCOME_CATEGORIES = [
    'Salary',
    'Business & Work',
    'Investments',
    'Other Income',
]

EXPENSE_CATEGORIES = [
    'Food',
    'Shopping',
    'Health',
    'Bills & Payments',
    'Travel & Transport',
    'Other',
]

PAYMENT_METHODS = [
    'UPI',
    'Cash',
    'Card',
    'Bank Transfer',
    'Other',
    'Unknown',
]


# ==================================================
# MONTH HELPERS
# ==================================================

def get_selected_month(request):

    current_month = date.today().strftime('%Y-%m')

    selected_month = request.GET.get(
        'month',
        current_month
    )

    try:
        selected_date = datetime.strptime(
            selected_month,
            '%Y-%m'
        )

        selected_month = selected_date.strftime('%Y-%m')

    except (ValueError, TypeError):
        selected_month = current_month

    year, month = map(
        int,
        selected_month.split('-')
    )

    return selected_month, year, month


def get_month_options():

    today = date.today()
    options = []

    for i in range(12):

        month_number = today.month - i
        year = today.year

        while month_number <= 0:
            month_number += 12
            year -= 1

        options.append({
            'value': f'{year}-{month_number:02d}',
            'label': f'{calendar.month_name[month_number]} {year}',
        })

    return options


def filter_by_month(queryset, year, month):

    return queryset.filter(
        date__year=year,
        date__month=month
    )


# ==================================================
# MY MONEY OVERVIEW
# ==================================================

@login_required
def my_money(request):

    selected_month, year, month = get_selected_month(request)

    transactions = Transaction.objects.filter(
        user=request.user
    )

    monthly_transactions = filter_by_month(
        transactions,
        year,
        month
    )

    # Previous month calculation

    if month == 1:
        previous_year = year - 1
        previous_month = 12
    else:
        previous_year = year
        previous_month = month - 1

    previous_transactions = filter_by_month(
        transactions,
        previous_year,
        previous_month
    )

    # Current month income

    total_income = (
        monthly_transactions
        .filter(transaction_type='INCOME')
        .aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
    )

    # Current month expenses

    total_expenses = (
        monthly_transactions
        .filter(transaction_type='EXPENSE')
        .aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
    )

    # Previous month income

    previous_income = (
        previous_transactions
        .filter(transaction_type='INCOME')
        .aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
    )

    # Previous month expenses

    previous_expenses = (
        previous_transactions
        .filter(transaction_type='EXPENSE')
        .aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
    )

    # Monthly net savings

    net_savings = total_income - total_expenses

    # Income comparison

    if previous_income > 0:

        income_percentage = round(
            float(
                (total_income - previous_income)
                / previous_income * 100
            ),
            1
        )

        income_comparison_available = True

    else:

        income_percentage = None
        income_comparison_available = False

    # Expense comparison

    if previous_expenses > 0:

        expense_percentage = round(
            float(
                (total_expenses - previous_expenses)
                / previous_expenses * 100
            ),
            1
        )

        expense_comparison_available = True

    else:

        expense_percentage = None
        expense_comparison_available = False

    # Existing progress indicators retained
    # We will improve their presentation in the HTML phase.

    income_progress = 100 if total_income > 0 else 0
    expense_progress = 100 if total_expenses > 0 else 0

    # Latest two transactions in selected month

    recent_transactions = monthly_transactions.order_by(
        '-date',
        '-created_at'
    )[:2]

    context = {

        # This represents monthly net savings,
        # not an actual bank account balance.

        'total_balance': net_savings,

        'total_income': total_income,
        'total_expenses': total_expenses,
        'net_savings': net_savings,

        'income_progress': income_progress,
        'expense_progress': expense_progress,

        'income_percentage': income_percentage,
        'expense_percentage': expense_percentage,

        'income_comparison_available':
            income_comparison_available,

        'expense_comparison_available':
            expense_comparison_available,

        'recent_transactions': recent_transactions,

        'transaction_form': TransactionForm(),

        'month_options': get_month_options(),
        'selected_month': selected_month,
    }

    return render(
        request,
        'transactions/my_money.html',
        context
    )


# ==================================================
# INCOME DETAILS
# ==================================================

@login_required
def income_details(request):

    selected_month, year, month = get_selected_month(request)

    transactions = Transaction.objects.filter(
        user=request.user,
        transaction_type='INCOME'
    )

    monthly_transactions = filter_by_month(
        transactions,
        year,
        month
    )

    total_income = (
        monthly_transactions.aggregate(
            total=Sum('amount')
        )['total']
        or Decimal('0.00')
    )

    category_totals = {
        item['category']: item
        for item in monthly_transactions
        .values('category')
        .annotate(
            total=Sum('amount'),
            count=Count('id')
        )
    }

    breakdown = []

    for category in INCOME_CATEGORIES:

        data = category_totals.get(category, {})

        amount = data.get('total') or Decimal('0.00')

        percentage = (
            float(amount / total_income * 100)
            if total_income else 0
        )

        breakdown.append({
            'name': category,
            'total': amount,
            'count': data.get('count', 0),
            'percentage': percentage,
        })

    context = {
        'page_title': 'Income Details',
        'page_description':
            'Understand where your income comes from.',
        'breakdown_title': 'Income Categories',
        'total_amount': total_income,
        'breakdown': breakdown,

        'transactions': monthly_transactions.order_by(
            '-date',
            '-created_at'
        ),

        'selected_month': selected_month,
        'month_options': get_month_options(),
        'type_label': 'Income',
    }

    return render(
        request,
        'transactions/transaction_details.html',
        context
    )


# ==================================================
# EXPENSE DETAILS
# ==================================================

@login_required
def expense_details(request):

    selected_month, year, month = get_selected_month(request)

    transactions = Transaction.objects.filter(
        user=request.user,
        transaction_type='EXPENSE'
    )

    monthly_transactions = filter_by_month(
        transactions,
        year,
        month
    )

    total_expenses = (
        monthly_transactions.aggregate(
            total=Sum('amount')
        )['total']
        or Decimal('0.00')
    )

    category_totals = {
        item['category']: item
        for item in monthly_transactions
        .values('category')
        .annotate(
            total=Sum('amount'),
            count=Count('id')
        )
    }

    breakdown = []

    for category in EXPENSE_CATEGORIES:

        data = category_totals.get(category, {})

        amount = data.get('total') or Decimal('0.00')

        percentage = (
            float(amount / total_expenses * 100)
            if total_expenses else 0
        )

        breakdown.append({
            'name': category,
            'total': amount,
            'count': data.get('count', 0),
            'percentage': percentage,
        })

    context = {
        'page_title': 'Expense Details',
        'page_description':
            'Understand where your money is being spent.',
        'breakdown_title': 'Expense Categories',
        'total_amount': total_expenses,
        'breakdown': breakdown,

        'transactions': monthly_transactions.order_by(
            '-date',
            '-created_at'
        ),

        'selected_month': selected_month,
        'month_options': get_month_options(),
        'type_label': 'Expense',
    }

    return render(
        request,
        'transactions/transaction_details.html',
        context
    )


# ==================================================
# PAYMENT METHOD DETAILS
# ==================================================

@login_required
def payment_details(request):

    selected_month, year, month = get_selected_month(request)

    transactions = Transaction.objects.filter(
        user=request.user,
        transaction_type='EXPENSE'
    )

    monthly_transactions = filter_by_month(
        transactions,
        year,
        month
    )

    monthly_transactions = monthly_transactions.annotate(
        payment_label=Case(
            When(payment_method='', then=Value('Unknown')),
            When(payment_method__isnull=True, then=Value('Unknown')),
            default=F('payment_method'),
            output_field=CharField(),
        )
    )

    total_paid = (
        monthly_transactions.aggregate(
            total=Sum('amount')
        )['total']
        or Decimal('0.00')
    )

    payment_totals = {
        item['payment_label']: item
        for item in monthly_transactions
        .values('payment_label')
        .annotate(
            total=Sum('amount'),
            count=Count('id')
        )
    }

    breakdown = []

    for method in PAYMENT_METHODS:

        data = payment_totals.get(method, {})

        amount = data.get('total') or Decimal('0.00')

        percentage = (
            float(amount / total_paid * 100)
            if total_paid else 0
        )

        breakdown.append({
            'name': method,
            'total': amount,
            'count': data.get('count', 0),
            'percentage': percentage,
        })

    transaction_list = monthly_transactions.order_by(
        '-date',
        '-created_at'
    )

    context = {
        'page_title': 'Payment Details',
        'page_description':
            'See how you have paid for your expenses.',
        'breakdown_title': 'Payment Method Breakdown',
        'total_amount': total_paid,
        'breakdown': breakdown,
        'transactions': transaction_list,

        'selected_month': selected_month,
        'month_options': get_month_options(),
        'type_label': 'Expense',
    }

    return render(
        request,
        'transactions/transaction_details.html',
        context
    )


# ==================================================
# ADD TRANSACTION
# ==================================================

@login_required
@require_POST
def add_transaction(request):

    form = TransactionForm(request.POST)

    if form.is_valid():

        transaction = form.save(commit=False)

        transaction.user = request.user

        if not transaction.payment_method:
            transaction.payment_method = 'Unknown'

        transaction.save()

        return JsonResponse({
            'success': True,
            'message': 'Transaction added successfully!',
            'transaction_id': transaction.id,
        })

    return JsonResponse({
        'success': False,
        'errors': form.errors.get_json_data(),
    }, status=400)


# ==================================================
# ALL TRANSACTIONS
# ==================================================

@login_required
def transaction_list(request):

    # Only active transactions of logged-in user

    transactions = Transaction.objects.filter(
        user=request.user
    )

    # ----------------------------------------------
    # SEARCH
    # ----------------------------------------------

    search_query = request.GET.get('q', '').strip()

    if search_query:

        transactions = transactions.filter(
            Q(description__icontains=search_query)
            | Q(category__icontains=search_query)
            | Q(payment_method__icontains=search_query)
        )

    # ----------------------------------------------
    # FILTER BY TRANSACTION TYPE
    # ----------------------------------------------

    selected_type = request.GET.get('type', '').strip()

    if selected_type in ['INCOME', 'EXPENSE']:

        transactions = transactions.filter(
            transaction_type=selected_type
        )

    else:
        selected_type = ''

    # ----------------------------------------------
    # FILTER BY CATEGORY
    # ----------------------------------------------

    selected_category = request.GET.get(
        'category',
        ''
    ).strip()

    valid_categories = (
        INCOME_CATEGORIES + EXPENSE_CATEGORIES
    )

    if selected_category in valid_categories:

        transactions = transactions.filter(
            category=selected_category
        )

    else:
        selected_category = ''

    # ----------------------------------------------
    # FILTER BY PAYMENT METHOD
    # ----------------------------------------------

    selected_payment_method = request.GET.get(
        'payment_method',
        ''
    ).strip()

    if selected_payment_method in PAYMENT_METHODS:

        transactions = transactions.filter(
            payment_method=selected_payment_method
        )

    else:
        selected_payment_method = ''

    # ----------------------------------------------
    # FILTER BY DATE RANGE
    # ----------------------------------------------

    start_date = request.GET.get(
        'start_date',
        ''
    ).strip()

    end_date = request.GET.get(
        'end_date',
        ''
    ).strip()

    try:

        if start_date:
            datetime.strptime(start_date, '%Y-%m-%d')
            transactions = transactions.filter(
                date__gte=start_date
            )

    except ValueError:
        start_date = ''

    try:

        if end_date:
            datetime.strptime(end_date, '%Y-%m-%d')
            transactions = transactions.filter(
                date__lte=end_date
            )

    except ValueError:
        end_date = ''

    # ----------------------------------------------
    # SORTING
    # ----------------------------------------------

    sort_option = request.GET.get(
        'sort',
        'newest'
    )

    sort_options = {
        'newest': ['-date', '-created_at'],
        'oldest': ['date', 'created_at'],
        'highest': ['-amount', '-date'],
        'lowest': ['amount', '-date'],
    }

    if sort_option not in sort_options:
        sort_option = 'newest'

    transactions = transactions.order_by(
        *sort_options[sort_option]
    )

    # ----------------------------------------------
    # CSV EXPORT
    # ----------------------------------------------

    if request.GET.get('export') == 'csv':

        response = HttpResponse(
            content_type='text/csv'
        )

        response['Content-Disposition'] = (
            'attachment; filename="finora_transactions.csv"'
        )

        writer = csv.writer(response)

        writer.writerow([
            'Date',
            'Description',
            'Category',
            'Type',
            'Payment Method',
            'Amount',
        ])

        for transaction in transactions.iterator():

            writer.writerow([
                transaction.date,
                transaction.description,
                transaction.category,
                transaction.get_transaction_type_display(),
                transaction.payment_method or 'Unknown',
                transaction.amount,
            ])

        return response

    # ----------------------------------------------
    # PAGINATION
    # ----------------------------------------------

    paginator = Paginator(
        transactions,
        15
    )

    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    # ----------------------------------------------
    # RECENTLY DELETED TRANSACTIONS
    # ----------------------------------------------

    deleted_transactions = Transaction.all_objects.filter(
        user=request.user,
        is_deleted=True
    ).order_by('-deleted_at')

    # ----------------------------------------------
    # CONTEXT
    # ----------------------------------------------

    context = {

        'transactions': page_obj.object_list,

        'page_obj': page_obj,
        'paginator': paginator,

        'deleted_transactions': deleted_transactions,

        'transaction_form': TransactionForm(),

        # Search
        'search_query': search_query,

        # Filters
        'selected_type': selected_type,
        'selected_category': selected_category,
        'selected_payment_method': selected_payment_method,

        'start_date': start_date,
        'end_date': end_date,

        # Sorting
        'sort_option': sort_option,

        # Filter choices
        'income_categories': INCOME_CATEGORIES,
        'expense_categories': EXPENSE_CATEGORIES,
        'payment_methods': PAYMENT_METHODS,
    }

    return render(
        request,
        'transactions/transaction.html',
        context
    )


# ==================================================
# EDIT TRANSACTION
# ==================================================

@login_required
def edit_transaction(request, transaction_id):

    transaction = get_object_or_404(
        Transaction.objects,
        id=transaction_id,
        user=request.user
    )

    if request.method == 'POST':

        form = TransactionForm(
            request.POST,
            instance=transaction
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                'Transaction updated successfully.'
            )

            return redirect(
                'transactions:transaction_list'
            )

    else:

        form = TransactionForm(
            instance=transaction
        )

    return render(
        request,
        'transactions/edit_transaction.html',
        {
            'form': form,
            'transaction': transaction,
        }
    )


# ==================================================
# DELETE TRANSACTION
# ==================================================

@login_required
@require_POST
def delete_transaction(request, transaction_id):

    transaction = get_object_or_404(
        Transaction.objects,
        id=transaction_id,
        user=request.user
    )

    transaction.soft_delete()

    messages.success(
        request,
        'Transaction moved to Recently Deleted successfully.'
    )

    return redirect(
        'transactions:transaction_list'
    )


# ==================================================
# RESTORE TRANSACTION
# ==================================================

@login_required
@require_POST
def restore_transaction(request, transaction_id):

    transaction = get_object_or_404(
        Transaction.all_objects,
        id=transaction_id,
        user=request.user,
        is_deleted=True
    )

    transaction.restore()

    messages.success(
        request,
        'Transaction restored successfully.'
    )

    return redirect(
        'transactions:transaction_list'
    )