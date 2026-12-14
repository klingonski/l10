"""
Manager class for handling apartment management operations.
"""

from typing import List
from datetime import datetime

from src.models import (
    Apartment,
    Bill,
    Parameters,
    Tenant,
    ApartmentEvent,
    TenantBlacklistEntry,
    TenantSettlement,
    Transfer,
    ApartmentSettlement,
)


class Manager:
    """
    Manage apartments, tenants, financial records, and rental settlements.

    Attributes
    ----------
    parameters : Parameters
        Paths to JSON data files and limits used by transfer validation.
    apartments : dict[str, Apartment]
        Apartments indexed by their unique apartment key.
    tenants : dict[str, Tenant]
        Tenants indexed by their tenant identifier.
    transfers : list[Transfer]
        Payments and refunds loaded from the transfers JSON file.
    bills : list[Bill]
        Bills and other financial obligations loaded from the bills JSON file.
    tenants_blacklist : list[TenantBlacklistEntry]
        Tenants that should be treated as blacklisted.
    apartment_events : list[ApartmentEvent]
        Repair requests or other events; empty until ``load_additional_data`` is called.
    """

    def __init__(self, parameters: Parameters):
        """
        Initialize the manager and load the primary JSON data files.

        Args:
        ----
            parameters (Parameters): Configuration containing data paths and transfer limits.
        """
        self.parameters = parameters

        self.apartments = {}
        self.tenants = {}
        self.transfers = []
        self.bills = []
        self.tenants_blacklist = []
        self.apartment_events = []

        self.load_data()

    def load_data(self):
        """Load apartments, tenants, transfers, bills, and blacklist entries."""
        self.apartments = Apartment.from_json_file(self.parameters.apartments_json_path)
        self.tenants = Tenant.from_json_file(self.parameters.tenants_json_path)
        self.transfers = Transfer.from_json_file(self.parameters.transfers_json_path)
        self.bills = Bill.from_json_file(self.parameters.bills_json_path)
        self.tenants_blacklist = TenantBlacklistEntry.from_json_file(
            self.parameters.tenants_blacklist_json_path
        )

    def load_additional_data(self):
        """Load apartment events from the configured JSON file."""
        self.apartment_events = ApartmentEvent.from_json_file(
            self.parameters.apartment_events_json_path
        )

    def generate_apartment_events_report(
        self, apartment_key: str, only_unsolved: bool = True
    ) -> List[ApartmentEvent]:
        """
        Generate a report of apartment events.

        Args:
        ----
            apartment_key (str): Unique key of the apartment.
            only_unsolved (bool): When ``True``, include only unresolved events.

        Returns:
        -------
            list[ApartmentEvent]: Events assigned to the apartment.

        Raises:
        -------
            ValueError: If ``apartment_key`` does not exist.
        """
        if apartment_key not in self.apartments:
            raise ValueError("Apartment key does not exist")
        return [
            event
            for event in self.apartment_events
            if event.apartment == apartment_key
            and (not event.solved or not only_unsolved)
        ]

    def check_tenants_apartment_keys(self) -> bool:
        """
        Check whether every tenant references an existing apartment.

        Returns:
        -------
            bool: ``True`` when all tenant apartment keys are valid.
        """
        for tenant in self.tenants.values():
            if tenant.apartment not in self.apartments:
                return False
        return True

    def get_apartment(self, apartment_key: str) -> Apartment | None:
        """
        Return an apartment by its key.

        Args:
        ----
            apartment_key (str): Unique key of the apartment.

        Returns:
        -------
            Apartment | None: The matching apartment, or ``None`` if it is not found.
        """
        return self.apartments.get(apartment_key, None)

    def get_apartment_costs(
        self, apartment_key: str, year: int = None, month: int = None
    ) -> float | None:
        """
        Calculate apartment costs, optionally restricted to a settlement period.

        Args:
        ----
            apartment_key (str): Unique key of the apartment.
            year (int | None): Settlement year to include.
            month (int | None): Settlement month to include, from 1 to 12.

        Returns:
        -------
            float | None: Sum of matching bills, or ``None`` for an unknown apartment.

        Raises:
        -------
            ValueError: If ``month`` is outside the range 1--12.
        """
        if month is not None and (month < 1 or month > 12):
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = 0.0
        for bill in self.bills:
            if (
                bill.apartment == apartment_key
                and (year is None or bill.settlement_year == year)
                and (month is None or bill.settlement_month == month)
            ):
                total_cost += bill.amount_pln
        return total_cost

    def get_settlement(
        self, apartment_key: str, year: int, month: int
    ) -> ApartmentSettlement | None:
        """
        Get the apartment settlement for a specific year and month.

        Args:
        ----
            apartment_key (str): Unique key of the apartment.
            year (int): Settlement year.
            month (int): Settlement month, from 1 to 12.

        Returns:
        -------
            ApartmentSettlement | None: Settlement for the apartment and period,
            or ``None`` if the apartment does not exist.

        Raises:
        -------
            ValueError: If ``month`` is outside the range 1--12.
        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = self.get_apartment_costs(apartment_key, year, month)
        if total_cost is None:
            return None

        return ApartmentSettlement(
            key=f"{apartment_key}-{year}-{month}",
            apartment=apartment_key,
            year=year,
            month=month,
            total_due_pln=total_cost,
        )

    def create_tenants_settlements(
        self, apartment_settlement: ApartmentSettlement
    ) -> List[TenantSettlement] | None:
        """
        Divide an apartment settlement equally between its tenants.

        Args:
        ----
            apartment_settlement (ApartmentSettlement): Settlement to distribute.

        Returns:
        -------
            list[TenantSettlement] | None: Tenant portions, ``None`` for an unknown
            apartment, or an empty list when the apartment has no tenants.

        Raises:
        -------
            ValueError: If the settlement month is outside the range 1--12.
        """
        if apartment_settlement.month < 1 or apartment_settlement.month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_settlement.apartment not in self.apartments:
            return None
        tenants_in_apartment = [
            tenant
            for tenant in self.tenants.values()
            if tenant.apartment == apartment_settlement.apartment
        ]
        if not tenants_in_apartment:
            return []

        return [
            TenantSettlement(
                tenant=tenant.name,
                apartment_settlement=apartment_settlement.key,
                month=apartment_settlement.month,
                year=apartment_settlement.year,
                total_due_pln=apartment_settlement.total_due_pln
                / len(tenants_in_apartment),
            )
            for tenant in tenants_in_apartment
        ]

    def get_debtors(self, apartment_key: str, year: int, month: int) -> List[str]:
        """
        Get tenants whose payments are lower than their settlement share.

        Args:
        ----
            apartment_key (str): Unique key of the apartment.
            year (int): Settlement year.
            month (int): Settlement month, from 1 to 12.

        Returns:
        -------
            list[str]: Names of tenants with outstanding amounts.

        Raises:
        -------
            ValueError: If ``month`` is outside the range 1--12.
        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        output = []
        settlement = self.get_settlement(apartment_key, year, month)
        tenant_settlements = self.create_tenants_settlements(settlement)

        for tenant_settlement in tenant_settlements:
            tenant_transfers = [
                transfer
                for transfer in self.transfers
                if self.tenants[transfer.tenant].name == tenant_settlement.tenant
                and transfer.settlement_year == year
                and transfer.settlement_month == month
            ]
            total_paid = sum(
                transfer.amount_pln
                for transfer in tenant_transfers
                if transfer.settlement_year == year
                and transfer.settlement_month == month
            )
            if total_paid < tenant_settlement.total_due_pln:
                output.append(tenant_settlement.tenant)
        return output

    def calculate_tax(self, year: int, month: int, tax_rate: float) -> float:
        """
        Calculate tax from transfer income for a settlement period.

        Args:
        ----
            year (int): Settlement year.
            month (int): Settlement month, from 1 to 12.
            tax_rate (float): Tax rate expressed as a decimal fraction.

        Returns:
        -------
            float: Tax amount rounded to the nearest whole PLN.
        """
        total_income = sum(
            transfer.amount_pln
            for transfer in self.transfers
            if transfer.settlement_year == year and transfer.settlement_month == month
        )
        return round(total_income * tax_rate, 0)

    def check_deposits(self) -> float:
        """
        Calculate the difference between recorded deposits and tenant deposits due.

        Returns:
        -------
            float: Positive value means recorded deposits exceed deposits due;
            a negative value means the due amount is higher.
        """
        total_deposits = 0.0
        total_due = 0.0
        for _, tenant in self.tenants.items():
            total_deposits += sum(
                transfer.amount_pln
                for transfer in self.transfers
                if self.tenants[transfer.tenant].name == tenant.name
                and transfer.type == "deposit"
            )
            total_due += tenant.deposit_pln

        return total_deposits - total_due

    def get_annual_balance(self, year: int) -> float:
        """
        Calculate the annual balance for a year.

        Args:
        ----
            year (int): Year for which to calculate the balance.

        Returns:
        -------
            float: Total transfer income minus total bills for the year.
        """
        total_income = sum(
            transfer.amount_pln
            for transfer in self.transfers
            if transfer.settlement_year == year
        )
        total_due = sum(
            bill.amount_pln for bill in self.bills if bill.settlement_year == year
        )
        return total_income - total_due

    def has_any_bills(self, apartment_key: str, year: int, month: int) -> bool:
        """
        Check whether an apartment has bills for a settlement period.

        Args:
        ----
            apartment_key (str): Unique key of the apartment.
            year (int): Settlement year.
            month (int): Settlement month, from 1 to 12.

        Returns:
        -------
            bool: ``True`` when at least one bill exists.

        Raises:
        -------
            ValueError: If ``month`` is invalid or ``apartment_key`` is unknown.
        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            raise ValueError("Apartment key does not exist")
        return any(
            bill
            for bill in self.bills
            if bill.apartment == apartment_key
            and bill.settlement_year == year
            and bill.settlement_month == month
        )

    def check_transfers_amount_range(self) -> bool:
        """
        Check whether every transfer is within the configured amount limits.

        Returns:
        -------
            bool: ``True`` when all transfer amounts are valid.
        """
        for transfer in self.transfers:
            if (
                transfer.amount_pln > self.parameters.max_transfer_pln
                or transfer.amount_pln < -self.parameters.max_refund_pln
            ):
                return False
        return True

    def check_tenant_blacklist(self, tenant_name: str) -> bool:
        """
        Check whether a tenant is present on the blacklist.

        Args:
        ----
            tenant_name (str): Tenant name to search for.

        Returns:
        -------
            bool: ``True`` when the tenant is blacklisted.
        """
        return any(
            entry for entry in self.tenants_blacklist if entry.tenant == tenant_name
        )

    def check_transfers_tenant(self) -> bool:
        """
        Check transfer tenant references and settlement agreement periods.

        Returns:
        -------
            bool: ``True`` when every transfer is assigned to a known tenant and
            its settlement year falls within that tenant's agreement period.
        """
        for transfer in self.transfers:
            if transfer.tenant not in self.tenants:
                return False
            if (
                transfer.settlement_year is not None
                and transfer.settlement_month is not None
            ):
                agreement_from = self.tenants[transfer.tenant].date_agreement_from
                agreement_from = datetime.strptime(agreement_from, "%Y-%m-%d").date()
                agreement_to = self.tenants[transfer.tenant].date_agreement_to
                agreement_to = datetime.strptime(agreement_to, "%Y-%m-%d").date()
                if (transfer.settlement_year < agreement_from.year) or (
                    transfer.settlement_year > agreement_to.year
                ):
                    return False

        return True
