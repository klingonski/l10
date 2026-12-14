"""
Data models for the apartment management system.
"""

import json
from typing import Dict, List

from pydantic import BaseModel


class Parameters(BaseModel):
    """
    Configuration parameters for paths and transfer limits.

    Attributes
    ----------
    apartments_json_path : str
        Path to the apartments JSON file.
    tenants_json_path : str
        Path to the tenants JSON file.
    transfers_json_path : str
        Path to the transfers JSON file.
    bills_json_path : str
        Path to the bills JSON file.
    tenants_blacklist_json_path : str
        Path to the tenant blacklist JSON file.
    apartment_events_json_path : str
        Path to the apartment events JSON file.
    max_transfer_pln : float
        Maximum allowed positive transfer amount.
    max_refund_pln : float
        Maximum allowed refund amount.
    """

    apartments_json_path: str = "data/apartments.json"
    tenants_json_path: str = "data/tenants.json"
    transfers_json_path: str = "data/transfers.json"
    bills_json_path: str = "data/bills.json"
    tenants_blacklist_json_path: str = "data/tenants_blacklist.json"
    apartment_events_json_path: str = "data/apartment_events.json"

    max_transfer_pln: float = 4500.0
    max_refund_pln: float = 2500.0


class Room(BaseModel):
    """
    Details of a room in an apartment.

    Attributes
    ----------
    name : str
        Display name of the room.
    area_m2 : float
        Room area in square metres.
    """

    name: str
    area_m2: float


class Apartment(BaseModel):
    """
    Rental apartment data.

    Attributes
    ----------
    key : str
        Unique identifier used to reference the apartment.
    name : str
        Display name of the apartment.
    location : str
        Apartment location or address.
    area_m2 : float
        Total apartment area in square metres.
    rooms : dict[str, Room]
        Rooms indexed by their room key.
    """

    key: str
    name: str
    location: str
    area_m2: float
    rooms: Dict[str, Room]

    @staticmethod
    def from_json_file(file_path: str) -> Dict[str, "Apartment"]:
        """
        Load apartments from a JSON file.

        Args:
        ----
            file_path (str): Path to the JSON file.

        Returns:
        -------
            dict[str, Apartment]: Apartments indexed by their unique key.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, dict), "Expected a dictionary of apartments"
        return {key: Apartment(**apartment) for key, apartment in data.items()}


class Tenant(BaseModel):
    """
    Tenant rental agreement data.

    Attributes
    ----------
    name : str
        Tenant name.
    apartment : str
        Key of the apartment rented by the tenant.
    room : str
        Key or name of the room assigned to the tenant.
    rent_pln : float
        Monthly rent in PLN.
    deposit_pln : float
        Required deposit in PLN.
    date_agreement_from : str
        Agreement start date in ``YYYY-MM-DD`` format.
    date_agreement_to : str
        Agreement end date in ``YYYY-MM-DD`` format.
    """

    name: str
    apartment: str
    room: str
    rent_pln: float
    deposit_pln: float
    date_agreement_from: str
    date_agreement_to: str

    @staticmethod
    def from_json_file(file_path: str) -> Dict[str, "Tenant"]:
        """
        Load tenants from a JSON file.

        Args:
        ----
            file_path (str): Path to the JSON file.

        Returns:
        -------
            dict[str, Tenant]: Tenants indexed by their tenant key.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, dict), "Expected a dictionary of tenants"
        return {key: Tenant(**tenant) for key, tenant in data.items()}


class TenantBlacklistEntry(BaseModel):
    """
    Blacklist record for a tenant.

    Attributes
    ----------
    tenant : str
        Name of the blacklisted tenant.
    reason : str
        Human-readable reason for blacklisting.
    """

    tenant: str
    reason: str

    @staticmethod
    def from_json_file(file_path: str) -> List["TenantBlacklistEntry"]:
        """
        Load blacklist entries from a JSON file.

        Args:
        ----
            file_path (str): Path to the JSON file.

        Returns:
        -------
            list[TenantBlacklistEntry]: Loaded blacklist entries.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of blacklist entries"
        return [TenantBlacklistEntry(**entry) for entry in data]


class Transfer(BaseModel):
    """
    Tenant payment or refund transaction.

    Attributes
    ----------
    amount_pln : float
        Transaction amount in PLN; negative values represent refunds.
    date : str
        Transaction date in ``YYYY-MM-DD`` format.
    settlement_year : int | None
        Year to which the transfer is assigned.
    settlement_month : int | None
        Month to which the transfer is assigned.
    tenant : str
        Key of the tenant making the transfer.
    type : str | None
        Optional transfer category, such as ``deposit`` or ``payment``.
    """

    amount_pln: float
    date: str
    settlement_year: int | None
    settlement_month: int | None
    tenant: str
    type: str | None = None

    @staticmethod
    def from_json_file(file_path: str) -> List["Transfer"]:
        """
        Load transfers from a JSON file.

        Args:
        ----
            file_path (str): Path to the JSON file.

        Returns:
        -------
            list[Transfer]: Loaded transfer records.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of transfers"
        return [Transfer(**transfer) for transfer in data]


class Bill(BaseModel):
    """
    Financial obligation assigned to an apartment.

    Attributes
    ----------
    amount_pln : float
        Bill amount in PLN.
    date_due : str
        Payment due date in ``YYYY-MM-DD`` format.
    apartment : str
        Key of the apartment responsible for the bill.
    settlement_year : int
        Year to which the bill is assigned.
    settlement_month : int
        Month to which the bill is assigned.
    type : str
        Bill category, such as rent or utilities.
    """

    amount_pln: float
    date_due: str
    apartment: str
    settlement_year: int
    settlement_month: int
    type: str

    @staticmethod
    def from_json_file(file_path: str) -> List["Bill"]:
        """
        Load bills from a JSON file.

        Args:
        ----
            file_path (str): Path to the JSON file.

        Returns:
        -------
            list[Bill]: Loaded bill records.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of bills"
        return [Bill(**bill) for bill in data]


class ApartmentSettlement(BaseModel):
    """
    Financial summary for an apartment in one settlement period.

    Attributes
    ----------
    key : str
        Settlement identifier derived from the apartment, year, and month.
    apartment : str
        Key of the apartment.
    month : int
        Settlement month.
    year : int
        Settlement year.
    total_due_pln : float
        Total apartment bills due for the period.
    total_transfers_pln : float
        Total transfers received for the settlement.
    balance_pln : float
        Difference between transfers and amount due.
    """

    key: str
    apartment: str
    month: int
    year: int
    total_due_pln: float
    total_transfers_pln: float = 0.0
    balance_pln: float = 0.0


class TenantSettlement(BaseModel):
    """
    Allocated financial summary for a tenant.

    Attributes
    ----------
    tenant : str
        Tenant name.
    apartment_settlement : str
        Key of the related apartment settlement.
    month : int
        Settlement month.
    year : int
        Settlement year.
    total_due_pln : float
        Tenant's allocated amount due.
    total_transfers_pln : float
        Payments attributed to the tenant.
    balance_pln : float
        Difference between transfers and amount due.
    """

    tenant: str
    apartment_settlement: str
    month: int
    year: int
    total_due_pln: float
    total_transfers_pln: float = 0.0
    balance_pln: float = 0.0


class ApartmentEvent(BaseModel):
    """
    Repair request or other event associated with an apartment.

    Attributes
    ----------
    date : str
        Event date in ``YYYY-MM-DD`` format.
    apartment : str
        Key of the related apartment.
    amount_pln : float | None
        Optional cost associated with the event.
    tenant : str | None
        Optional key of the tenant who reported or is affected by the event.
    description : str
        Human-readable event description.
    solved : bool
        Whether the event has been resolved.
    """

    date: str
    apartment: str
    amount_pln: float | None = None
    tenant: str | None = None
    description: str
    solved: bool = False

    @staticmethod
    def from_json_file(file_path: str) -> List["ApartmentEvent"]:
        """
        Load apartment events from a JSON file.

        Args:
        ----
            file_path (str): Path to the JSON file.

        Returns:
        -------
            list[ApartmentEvent]: Loaded apartment event records.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of apartment events"
        return [ApartmentEvent(**event) for event in data]
