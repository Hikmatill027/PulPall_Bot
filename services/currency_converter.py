import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(PROJECT_ROOT)

import aiohttp
import logging
from typing import Dict, Optional
from datetime import datetime
from config import CBU_API_URL, SUPPORTED_CURRENCIES, BASE_CURRENCY
from utils.text_formatter import format_uzs

logger = logging.getLogger(__name__)


class CurrencyConverter:
    _instance = None
    _rates: Dict[str, float] = {}
    _last_updated: Optional[datetime] = None
    # For MVP, we'll keep it simple and fetch on demand.
    # For production, consider caching and periodic updates.

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(CurrencyConverter, cls).__new__(cls)
        return cls._instance

    async def _fetch_rates(self) -> bool:
        """Fetches current exchange rates from CBU API."""
        try:
            # Create SSL context that ignores certificate verification for development
            import ssl
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            async with aiohttp.ClientSession(connector=connector) as session:
                async with session.get(CBU_API_URL) as response:
                    response.raise_for_status() # Raise an exception for bad status codes
                    data = await response.json()

            new_rates = {}
            for item in data:
                # CBU API gives rates relative to UZS (e.g., 1 USD = X UZS)
                # We need rates of other currencies relative to BASE_CURRENCY (UZS in our case)
                if item['Ccy'] in SUPPORTED_CURRENCIES and item['Ccy'] != BASE_CURRENCY:
                    # 'Rate' is string, convert to float
                    try:
                        new_rates[item['Ccy']] = float(item['Rate'])
                    except ValueError:
                        logger.error(f"Failed to convert rate for {item['Ccy']}: {item['Rate']}")
                        return False # Indicate failure if rate conversion fails

            # Add the base currency rate (1 UZS = 1 UZS)
            new_rates[BASE_CURRENCY] = 1.0

            self._rates = new_rates
            self._last_updated = datetime.now()
            logger.info(f"Successfully fetched {len(self._rates)} currency rates from CBU API.")
            return True

        except aiohttp.ClientError as e:
            logger.error(f"Failed to connect to CBU API: {e}")
            return False
        except Exception as e:
            logger.error(f"An unexpected error occurred while fetching CBU rates: {e}")
            return False

    def _get_fallback_rates(self) -> Dict[str, float]:
        """Returns fallback exchange rates when API is unavailable."""
        # These are approximate rates - in production, you might want to store
        # the last known good rates in a database or config file
        fallback_rates = {
            'USD': 12500.0,  # 1 USD ≈ 12500 UZS
            'EUR': 13500.0,  # 1 EUR ≈ 13500 UZS
            'RUB': 135.0,    # 1 RUB ≈ 135 UZS
            'UZS': 1.0       # Base currency
        }
        logger.warning("Using fallback exchange rates due to API unavailability")
        return fallback_rates

    async def convert(self, amount: float, from_currency: str) -> Optional[float]:
        """
        Converts an amount from `from_currency` to the `BASE_CURRENCY` (UZS).
        Fetches rates if not available or outdated.
        Uses fallback rates if API is unavailable.
        Returns None if conversion fails.
        """
        from_currency = from_currency.upper()

        if from_currency == BASE_CURRENCY:
            return amount

        # Check if rates are available or need to be fetched
        if not self._rates or from_currency not in self._rates:
            success = await self._fetch_rates()
            if not success:
                # Use fallback rates if API is unavailable
                self._rates = self._get_fallback_rates()
                logger.warning(f"Using fallback rates for {from_currency}")
            
            # Re-check after fetching/fallback, if still not found, then it's an unsupported currency
            if from_currency not in self._rates:
                logger.error(f"Currency '{from_currency}' not found in rates.")
                return None

        # Perform the conversion
        # Amount in UZS = Amount_in_foreign_currency * Rate_of_foreign_currency_to_UZS
        try:
            exchange_rate = self._rates.get(from_currency)
            if exchange_rate is None:
                # Should not happen if previous checks are robust, but for safety
                logger.error(f"No exchange rate found for {from_currency} despite fetch attempt.")
                return None
            
            return amount * exchange_rate
        except TypeError: # Catches cases where amount is not a number
            logger.error(f"Invalid amount type for conversion: {amount}")
            return None
        except Exception as e:
            logger.error(f"Error during conversion of {amount} {from_currency}: {e}")
            return None


# Global instance to be used throughout the bot
currency_converter = CurrencyConverter()

# Example usage (for testing) - You can run this file directly to test the API
if __name__ == "__main__":
    import asyncio
    from datetime import datetime # Import datetime here for example usage

    async def test_conversion():
        print("Testing CurrencyConverter...")
        # Make sure CBU_API_URL is correctly set in config.py for this to work
        
        # Test 1: USD to UZS
        usd_amount = 100.0
        uzs_equivalent = await currency_converter.convert(usd_amount, "USD")
        if uzs_equivalent is not None:
            print(f"{usd_amount} USD = {format_uzs(uzs_equivalent)}")
        else:
            print(f"Failed to convert {usd_amount} USD.")

        # Test 2: EUR to UZS
        eur_amount = 50.0
        uzs_equivalent = await currency_converter.convert(eur_amount, "EUR")
        if uzs_equivalent is not None:
            print(f"{eur_amount} EUR = {format_uzs(uzs_equivalent)}")
        else:
            print(f"Failed to convert {eur_amount} EUR.")

        # Test 3: UZS to UZS
        uzs_amount = 100000.0
        uzs_equivalent = await currency_converter.convert(uzs_amount, "UZS")
        if uzs_equivalent is not None:
            print(f"{uzs_amount} UZS = {format_uzs(uzs_equivalent)}")
        else:
            print(f"Failed to convert {uzs_amount} UZS.")

        # Test 4: Unsupported currency (should return None and log error)
        jpy_amount = 1000.0
        uzs_equivalent = await currency_converter.convert(jpy_amount, "JPY")
        if uzs_equivalent is None:
            print(f"Correctly failed to convert {jpy_amount} JPY (unsupported).")

    # Run the test
    asyncio.run(test_conversion())