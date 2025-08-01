def format_currency(amount: float, currency_code: str) -> str:
    """
    Formats an amount with the specified currency code.
    e.g., 1234567.89, "USD" -> "1,234,567.89 USD"
    """
    # For all currencies, use a consistent, locale-independent formatting.
    # We use a comma as a thousands separator and 2 decimal places.
    return f"{amount:,.2f} {currency_code.upper()}"

def escape_markdown_v2(text: str) -> str:
    """
    Escapes special characters for Telegram MarkdownV2 format.
    Characters that need escaping: _ * [ ] ( ) ~ ` > # + - = | { } . !
    """
    special_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
    for char in special_chars:
        text = text.replace(char, f'\\{char}')
    return text

# Example usage (for testing)
if __name__ == "__main__":
    print(f"1234567.89 UZS: {format_currency(1234567.89, 'UZS')}")
    print(f"123.45 USD: {format_currency(123.45, 'USD')}")
    print(f"9876.54 EUR: {format_currency(9876.54, 'EUR')}")
    print(f"50000 RUB: {format_currency(50000, 'RUB')}")
    
    # Test markdown escaping
    test_text = "Hello! This is a test with special chars: _*[]()~`>#+-=|{}.!"
    print(f"Original: {test_text}")
    print(f"Escaped: {escape_markdown_v2(test_text)}")