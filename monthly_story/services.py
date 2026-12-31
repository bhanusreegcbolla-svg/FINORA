import calendar

from datetime import date
from decimal import Decimal

from django.db.models import Sum, Count

from transactions.models import Transaction


def get_monthly_financial_data(user, month, year):

    # Validate selected month and year
    if not 1 <= month <= 12:
        raise ValueError("Invalid month.")

    if year < 1:
        raise ValueError("Invalid year.")

    # Get the selected month's date range
    last_day = calendar.monthrange(year, month)[1]

    start_date = date(year, month, 1)
    end_date = date(year, month, last_day)

    # Fetch only the logged-in user's active transactions
    transactions = Transaction.objects.filter(
        user=user,
        date__range=(start_date, end_date)
    )

    # Separate income and expenses
    income_transactions = transactions.filter(
        transaction_type='INCOME'
    )

    expense_transactions = transactions.filter(
        transaction_type='EXPENSE'
    )

    # Calculate totals
    total_income = (
        income_transactions.aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
    )

    total_expenses = (
        expense_transactions.aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
    )

    net_savings = total_income - total_expenses

    # Calculate savings percentage
    savings_percentage = (
        (net_savings / total_income) * 100
        if total_income > 0
        else Decimal('0.00')
    )

    # Calculate category-wise income
    income_categories = income_transactions.values(
        'category'
    ).annotate(
        total=Sum('amount'),
        count=Count('id')
    ).order_by('-total')

    # Calculate category-wise expenses
    expense_categories = expense_transactions.values(
        'category'
    ).annotate(
        total=Sum('amount'),
        count=Count('id')
    ).order_by('-total')

    # Calculate payment method breakdown
    payment_methods = transactions.values(
        'payment_method'
    ).annotate(
        total=Sum('amount'),
        count=Count('id')
    ).order_by('-total')

    # Find biggest expense
    biggest_expense = expense_transactions.order_by(
        '-amount'
    ).first()

    # Find highest spending category
    highest_spending_category = (
        expense_categories[0]['category']
        if expense_categories.exists()
        else None
    )

    # Previous month calculation
    if month == 1:
        previous_month = 12
        previous_year = year - 1
    else:
        previous_month = month - 1
        previous_year = year

    previous_start = date(previous_year, previous_month, 1)

    previous_end = date(
        previous_year,
        previous_month,
        calendar.monthrange(previous_year, previous_month)[1]
    )

    previous_transactions = Transaction.objects.filter(
        user=user,
        date__range=(previous_start, previous_end)
    )

    previous_income = (
        previous_transactions.filter(
            transaction_type='INCOME'
        ).aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
    )

    previous_expenses = (
        previous_transactions.filter(
            transaction_type='EXPENSE'
        ).aggregate(total=Sum('amount'))['total']
        or Decimal('0.00')
    )

    previous_savings = previous_income - previous_expenses

    # Prepare data for AI and future frontend display
    financial_data = {

        'month': calendar.month_name[month],
        'year': year,

        'overview': {
            'total_income': str(total_income),
            'total_expenses': str(total_expenses),
            'net_savings': str(net_savings),
            'savings_percentage': round(
                float(savings_percentage), 2
            ),
            'total_transactions': transactions.count(),
        },

        'income_analysis': [
            {
                'category': item['category'],
                'amount': str(item['total']),
                'transaction_count': item['count'],
            }
            for item in income_categories
        ],

        'expense_analysis': [
            {
                'category': item['category'],
                'amount': str(item['total']),
                'transaction_count': item['count'],
            }
            for item in expense_categories
        ],

        'payment_analysis': [
            {
                'payment_method': item['payment_method'],
                'amount': str(item['total']),
                'transaction_count': item['count'],
            }
            for item in payment_methods
        ],

        'highlights': {
            'highest_spending_category': highest_spending_category,

            'biggest_expense': {
                'amount': str(biggest_expense.amount),
                'description': biggest_expense.description,
                'category': biggest_expense.category,
                'date': biggest_expense.date.isoformat(),
            } if biggest_expense else None,
        },

        'previous_month_comparison': {
            'month': calendar.month_name[previous_month],
            'year': previous_year,
            'total_income': str(previous_income),
            'total_expenses': str(previous_expenses),
            'net_savings': str(previous_savings),
        }
    }

    return financial_data