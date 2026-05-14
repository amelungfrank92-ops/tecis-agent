"""
CustomerFilter - Bestandskunden (Existing Customers) Verification

Manages a whitelist of known customers and verifies incoming WhatsApp numbers
against this whitelist for the Tecis WhatsApp Agent.
"""

import json
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional


class CustomerFilter:
    """
    Verifies incoming WhatsApp numbers against a whitelist of Bestandskunden.

    Handles:
    - Loading/saving whitelist from/to JSON
    - Phone number normalization (spaces, dashes, parentheses)
    - Customer validation and retrieval
    - Adding/removing customers with persistence
    """

    def __init__(self, whitelist_file: str = "./data/bestandskunden.json"):
        """
        Initialize CustomerFilter with a whitelist file.

        Args:
            whitelist_file: Path to the JSON whitelist file
        """
        self.whitelist_file = whitelist_file
        self._load_whitelist()

    def _load_whitelist(self) -> None:
        """Load whitelist from JSON file, create if doesn't exist"""
        path = Path(self.whitelist_file)

        if path.exists():
            try:
                with open(self.whitelist_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.bestandskunden = data.get("bestandskunden", [])
            except (json.JSONDecodeError, IOError) as e:
                # If file is corrupted, start fresh
                self.bestandskunden = []
        else:
            # Create parent directories if needed
            path.parent.mkdir(parents=True, exist_ok=True)
            self.bestandskunden = []
            self._save_whitelist()

    def _save_whitelist(self) -> None:
        """Persist whitelist to JSON file"""
        path = Path(self.whitelist_file)
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(self.whitelist_file, 'w', encoding='utf-8') as f:
            json.dump(
                {"bestandskunden": self.bestandskunden},
                f,
                indent=2,
                ensure_ascii=False
            )

    def _normalize_phone(self, phone: str) -> str:
        """
        Normalize phone number by removing spaces, dashes, and parentheses.

        Args:
            phone: Phone number in various formats

        Returns:
            Normalized phone number
        """
        # Remove spaces, dashes, parentheses, and other common separators
        normalized = re.sub(r'[\s\-\(\)]+', '', phone)
        return normalized

    def is_bestandskunde(self, phone: str) -> bool:
        """
        Check if phone number is a known customer.

        Args:
            phone: Phone number to check (any format)

        Returns:
            True if customer is in whitelist, False otherwise
        """
        normalized_input = self._normalize_phone(phone)

        for customer in self.bestandskunden:
            normalized_stored = self._normalize_phone(customer["phone"])
            if normalized_input == normalized_stored:
                return True

        return False

    def get_customer_name(self, phone: str) -> Optional[str]:
        """
        Get customer name by phone number.

        Args:
            phone: Phone number to look up

        Returns:
            Customer name if found, None otherwise
        """
        normalized_input = self._normalize_phone(phone)

        for customer in self.bestandskunden:
            normalized_stored = self._normalize_phone(customer["phone"])
            if normalized_input == normalized_stored:
                return customer.get("name")

        return None

    def get_customer_data(self, phone: str) -> Optional[Dict]:
        """
        Get full customer data by phone number.

        Args:
            phone: Phone number to look up

        Returns:
            Customer data dict if found, None otherwise
        """
        normalized_input = self._normalize_phone(phone)

        for customer in self.bestandskunden:
            normalized_stored = self._normalize_phone(customer["phone"])
            if normalized_input == normalized_stored:
                return customer

        return None

    def add_bestandskunde(self, customer_data: Dict) -> None:
        """
        Add a new customer to the whitelist.

        Args:
            customer_data: Dict with keys: name, phone, whatsapp, (optional: added_date)

        Adds ISO 8601 timestamp if not provided.
        """
        # Make a copy to avoid modifying input
        customer = dict(customer_data)

        # Add timestamp if not present
        if "added_date" not in customer:
            customer["added_date"] = datetime.now().isoformat()

        self.bestandskunden.append(customer)
        self._save_whitelist()

    def remove_bestandskunde(self, phone: str) -> None:
        """
        Remove a customer from the whitelist.

        Args:
            phone: Phone number of customer to remove
        """
        normalized_input = self._normalize_phone(phone)

        # Filter out the customer with matching phone
        original_length = len(self.bestandskunden)
        self.bestandskunden = [
            customer for customer in self.bestandskunden
            if self._normalize_phone(customer["phone"]) != normalized_input
        ]

        # Only save if something was actually removed
        if len(self.bestandskunden) < original_length:
            self._save_whitelist()

    def list_bestandskunden(self) -> List[Dict]:
        """
        Get list of all customers in whitelist.

        Returns:
            List of customer dicts
        """
        return self.bestandskunden.copy()
