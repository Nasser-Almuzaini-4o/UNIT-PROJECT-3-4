from decimal import Decimal, InvalidOperation

from django import template


register = template.Library()


# Money format (1,500 or 1,500.50)
@register.filter
def money(value):
    if value in (None, ""):
        return ""
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        return value
    if amount == amount.to_integral_value():
        return f"{amount:,.0f}"
    return f"{amount:,.2f}"