"""
Test suite for CustomerFilter (Bestandskunden verification)
"""

import json
import pytest
from datetime import datetime
from pathlib import Path
from agent.customer_filter import CustomerFilter


@pytest.fixture
def tmp_whitelist(tmp_path):
    """Create a temporary whitelist file for testing"""
    whitelist_file = tmp_path / "bestandskunden.json"
    initial_data = {
        "bestandskunden": [
            {
                "name": "Max Müller",
                "phone": "+491234567890",
                "whatsapp": "+491234567890",
                "added_date": "2026-01-15T00:00:00"
            },
            {
                "name": "Anna Schmidt",
                "phone": "+491987654321",
                "whatsapp": "+491987654321",
                "added_date": "2026-02-20T00:00:00"
            }
        ]
    }
    with open(whitelist_file, 'w') as f:
        json.dump(initial_data, f)

    return str(whitelist_file)


@pytest.fixture
def empty_whitelist(tmp_path):
    """Create an empty whitelist file for testing"""
    whitelist_file = tmp_path / "bestandskunden.json"
    return str(whitelist_file)


class TestCustomerFilterInitialization:
    """Test filter initialization"""

    def test_filter_initialization(self, tmp_whitelist):
        """Filter initializes from JSON"""
        cf = CustomerFilter(tmp_whitelist)
        assert cf is not None
        customers = cf.list_bestandskunden()
        assert len(customers) == 2

    def test_initialization_creates_empty_file(self, empty_whitelist):
        """Initialize with non-existent file creates it"""
        cf = CustomerFilter(empty_whitelist)
        assert Path(empty_whitelist).exists()
        customers = cf.list_bestandskunden()
        assert len(customers) == 0


class TestBestandskundeValidation:
    """Test customer validation"""

    def test_is_bestandskunde_valid(self, tmp_whitelist):
        """Recognizes known customer"""
        cf = CustomerFilter(tmp_whitelist)
        assert cf.is_bestandskunde("+491234567890") is True

    def test_is_bestandskunde_invalid(self, tmp_whitelist):
        """Rejects unknown customer"""
        cf = CustomerFilter(tmp_whitelist)
        assert cf.is_bestandskunde("+490123456789") is False

    def test_is_bestandskunde_with_spaces(self, tmp_whitelist):
        """Recognizes customer with spaces in phone number"""
        cf = CustomerFilter(tmp_whitelist)
        assert cf.is_bestandskunde("+49 123 456 7890") is True

    def test_is_bestandskunde_with_dashes(self, tmp_whitelist):
        """Recognizes customer with dashes in phone number"""
        cf = CustomerFilter(tmp_whitelist)
        assert cf.is_bestandskunde("+49-123-456-7890") is True

    def test_is_bestandskunde_with_parentheses(self, tmp_whitelist):
        """Recognizes customer with parentheses in phone number"""
        cf = CustomerFilter(tmp_whitelist)
        assert cf.is_bestandskunde("+49(123)456-7890") is True


class TestGetCustomerName:
    """Test customer name retrieval"""

    def test_get_customer_name(self, tmp_whitelist):
        """Retrieves customer name"""
        cf = CustomerFilter(tmp_whitelist)
        name = cf.get_customer_name("+491234567890")
        assert name == "Max Müller"

    def test_get_customer_name_unknown(self, tmp_whitelist):
        """Returns None for unknown customer"""
        cf = CustomerFilter(tmp_whitelist)
        name = cf.get_customer_name("+490123456789")
        assert name is None

    def test_get_customer_name_with_normalization(self, tmp_whitelist):
        """Retrieves customer name with normalized phone"""
        cf = CustomerFilter(tmp_whitelist)
        name = cf.get_customer_name("+49 123 456 7890")
        assert name == "Max Müller"


class TestPhoneNormalization:
    """Test phone number normalization"""

    def test_normalize_phone_number(self, tmp_whitelist):
        """Normalizes various formats"""
        cf = CustomerFilter(tmp_whitelist)
        # Test with spaces
        assert cf._normalize_phone("+49 123 456 7890") == "+491234567890"
        # Test with dashes
        assert cf._normalize_phone("+49-123-456-7890") == "+491234567890"
        # Test with parentheses
        assert cf._normalize_phone("+49(123)456-7890") == "+491234567890"
        # Test without plus
        assert cf._normalize_phone("49 123 456 7890") == "491234567890"

    def test_normalize_already_normalized(self, tmp_whitelist):
        """Leaves already normalized numbers unchanged"""
        cf = CustomerFilter(tmp_whitelist)
        assert cf._normalize_phone("+491234567890") == "+491234567890"


class TestAddBestandskunde:
    """Test adding customers"""

    def test_add_bestandskunde(self, tmp_whitelist):
        """Adds new customer"""
        cf = CustomerFilter(tmp_whitelist)
        initial_count = len(cf.list_bestandskunden())

        cf.add_bestandskunde({
            "name": "Bob Johnson",
            "phone": "+491122334455",
            "whatsapp": "+491122334455"
        })

        new_count = len(cf.list_bestandskunden())
        assert new_count == initial_count + 1
        assert cf.is_bestandskunde("+491122334455") is True

    def test_add_bestandskunde_timestamp(self, tmp_whitelist):
        """Adds timestamp when adding customer"""
        cf = CustomerFilter(tmp_whitelist)
        before = datetime.now()

        cf.add_bestandskunde({
            "name": "Bob Johnson",
            "phone": "+491122334455",
            "whatsapp": "+491122334455"
        })

        after = datetime.now()
        customer = cf.get_customer_data("+491122334455")
        assert customer is not None
        assert "added_date" in customer
        added_date = datetime.fromisoformat(customer["added_date"])
        assert before <= added_date <= after

    def test_add_bestandskunde_with_existing_timestamp(self, tmp_whitelist):
        """Respects existing timestamp if provided"""
        cf = CustomerFilter(tmp_whitelist)
        custom_date = "2025-01-01T12:00:00"

        cf.add_bestandskunde({
            "name": "Bob Johnson",
            "phone": "+491122334455",
            "whatsapp": "+491122334455",
            "added_date": custom_date
        })

        customer = cf.get_customer_data("+491122334455")
        assert customer["added_date"] == custom_date


class TestWhitelistPersistence:
    """Test whitelist persistence"""

    def test_whitelist_saved_on_add(self, tmp_whitelist):
        """Persistence to JSON works"""
        cf = CustomerFilter(tmp_whitelist)
        cf.add_bestandskunde({
            "name": "Bob Johnson",
            "phone": "+491122334455",
            "whatsapp": "+491122334455"
        })

        # Create new instance and verify data persisted
        cf2 = CustomerFilter(tmp_whitelist)
        assert cf2.is_bestandskunde("+491122334455") is True
        assert cf2.get_customer_name("+491122334455") == "Bob Johnson"

    def test_whitelist_saved_on_remove(self, tmp_whitelist):
        """Persistence to JSON works on remove"""
        cf = CustomerFilter(tmp_whitelist)
        cf.remove_bestandskunde("+491234567890")

        # Create new instance and verify data persisted
        cf2 = CustomerFilter(tmp_whitelist)
        assert cf2.is_bestandskunde("+491234567890") is False


class TestRemoveBestandskunde:
    """Test removing customers"""

    def test_remove_bestandskunde(self, tmp_whitelist):
        """Removes customer"""
        cf = CustomerFilter(tmp_whitelist)
        assert cf.is_bestandskunde("+491234567890") is True

        cf.remove_bestandskunde("+491234567890")

        assert cf.is_bestandskunde("+491234567890") is False

    def test_remove_nonexistent_bestandskunde(self, tmp_whitelist):
        """Removing non-existent customer doesn't raise error"""
        cf = CustomerFilter(tmp_whitelist)
        # Should not raise
        cf.remove_bestandskunde("+490123456789")
        assert True

    def test_remove_with_normalization(self, tmp_whitelist):
        """Removes customer with normalized phone"""
        cf = CustomerFilter(tmp_whitelist)
        cf.remove_bestandskunde("+49 123 456 7890")
        assert cf.is_bestandskunde("+491234567890") is False


class TestListBestandskunden:
    """Test listing customers"""

    def test_list_bestandskunden(self, tmp_whitelist):
        """Lists all customers"""
        cf = CustomerFilter(tmp_whitelist)
        customers = cf.list_bestandskunden()
        assert len(customers) == 2
        assert any(c["name"] == "Max Müller" for c in customers)
        assert any(c["name"] == "Anna Schmidt" for c in customers)

    def test_list_bestandskunden_structure(self, tmp_whitelist):
        """Lists customers with correct structure"""
        cf = CustomerFilter(tmp_whitelist)
        customers = cf.list_bestandskunden()
        for customer in customers:
            assert "name" in customer
            assert "phone" in customer
            assert "whatsapp" in customer
            assert "added_date" in customer
