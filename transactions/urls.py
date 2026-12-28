from django.urls import path
from . import views

app_name = 'transactions'

urlpatterns = [

    # My Money
    path(
        'my-money/',
        views.my_money,
        name='my_money'
    ),

    # Transaction Management
    path(
        'transactions/',
        views.transaction_list,
        name='transaction_list'
    ),

    path(
        'transactions/add/',
        views.add_transaction,
        name='add_transaction'
    ),

    # Income, Expense and Payment Details
    path(
        'income-details/',
        views.income_details,
        name='income_details'
    ),

    path(
        'expense-details/',
        views.expense_details,
        name='expense_details'
    ),

    path(
        'payment-details/',
        views.payment_details,
        name='payment_details'
    ),

    # Edit Transaction
    path(
        'transactions/edit/<int:transaction_id>/',
        views.edit_transaction,
        name='edit_transaction'
    ),

    # Delete Transaction
    path(
        'transactions/delete/<int:transaction_id>/',
        views.delete_transaction,
        name='delete_transaction'
    ),

    # Restore Transaction
    path(
        'transactions/restore/<int:transaction_id>/',
        views.restore_transaction,
        name='restore_transaction'
    ),

]