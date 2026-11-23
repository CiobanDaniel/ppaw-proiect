import unittest
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

from backend.services.revenue import MINIMUM_WITHDRAWAL_AMOUNT, calculate_balance


class RevenueBalanceTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 23, tzinfo=UTC)

    def venit(self, amount, days_until_available=0, cancelled=False):
        return SimpleNamespace(
            suma_castigata=Decimal(amount),
            devine_disponibil_la=self.now + timedelta(days=days_until_available),
            este_anulat=cancelled,
        )

    def cerere(self, amount, state='in_asteptare', expires_in_days=1):
        return SimpleNamespace(
            suma=Decimal(amount),
            stare=state,
            expira_la=self.now + timedelta(days=expires_in_days),
        )

    def test_pending_revenue_is_not_withdrawable(self):
        balance = calculate_balance([self.venit('80.00', days_until_available=1)], [], self.now)
        self.assertEqual(balance.in_asteptare, Decimal('80.00'))
        self.assertEqual(balance.disponibil_pentru_retragere, Decimal('0.00'))

    def test_active_reservations_and_paid_requests_reduce_balance(self):
        balance = calculate_balance(
            [self.venit('200.00')],
            [self.cerere('50.00'), self.cerere('70.00', state='aprobata')],
            self.now,
        )
        self.assertEqual(balance.rezervat, Decimal('50.00'))
        self.assertEqual(balance.platit, Decimal('70.00'))
        self.assertEqual(balance.disponibil_pentru_retragere, Decimal('80.00'))

    def test_expired_and_cancelled_entries_do_not_block_balance(self):
        balance = calculate_balance(
            [self.venit('120.00'), self.venit('40.00', cancelled=True)],
            [self.cerere('30.00', expires_in_days=-1)],
            self.now,
        )
        self.assertEqual(balance.disponibil_pentru_retragere, Decimal('120.00'))
        self.assertEqual(MINIMUM_WITHDRAWAL_AMOUNT, Decimal('50.00'))
