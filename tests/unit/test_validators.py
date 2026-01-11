"""
Unit tests for form validation functions
Section 1: Form Validators
"""

import config
from utils import validators


class TestValidateDecade:
    """Test validate_decade function"""

    def test_validate_decade_valid(self):
        """Test validation with all valid decade values"""
        for decade in config.VALID_DECADES:
            assert validators.validate_decade(decade) is True

    def test_validate_decade_invalid(self):
        """Test validation with invalid decade values"""
        invalid_decades = ["Invalid", "2030", "", "1800", "xyz"]
        for decade in invalid_decades:
            assert validators.validate_decade(decade) is False


class TestValidateAgeRange:
    """Test validate_age_range function"""

    def test_validate_age_range_valid(self):
        """Test validation with all valid age ranges"""
        for age_range in config.VALID_AGE_RANGES:
            assert validators.validate_age_range(age_range) is True

    def test_validate_age_range_invalid(self):
        """Test validation with invalid age ranges"""
        invalid_ranges = ["Invalid", "100-110", "", "5", "abc"]
        for age_range in invalid_ranges:
            assert validators.validate_age_range(age_range) is False


class TestValidateGender:
    """Test validate_gender function"""

    def test_validate_gender_valid(self):
        """Test validation with valid gender values"""
        for gender in config.VALID_GENDERS:
            assert validators.validate_gender(gender) is True

    def test_validate_gender_invalid(self):
        """Test validation with invalid gender values"""
        invalid_genders = ["Invalid", "Unknown", "", "X", "123"]
        for gender in invalid_genders:
            assert validators.validate_gender(gender) is False


class TestValidateLanguage:
    """Test validate_language function"""

    def test_validate_language_valid(self):
        """Test validation with valid language values"""
        for language in config.VALID_LANGUAGES:
            assert validators.validate_language(language) is True

    def test_validate_language_invalid(self):
        """Test validation with invalid language values"""
        invalid_languages = ["Invalid", "English", "", "123", "עברית"]
        for language in invalid_languages:
            assert validators.validate_language(language) is False


class TestValidateLegibility:
    """Test validate_legibility function"""

    def test_validate_legibility_valid(self):
        """Test validation with valid legibility scores (1-10)"""
        for score in range(1, 11):
            assert validators.validate_legibility(score) is True
            assert validators.validate_legibility(str(score)) is True

    def test_validate_legibility_invalid_out_of_range(self):
        """Test validation with out of range scores"""
        invalid_scores = [0, 11, 15, 100, -1, -10]
        for score in invalid_scores:
            assert validators.validate_legibility(score) is False

    def test_validate_legibility_invalid_non_numeric(self):
        """Test validation with non-numeric values"""
        invalid_values = ["abc", "ten", "", "5.5", None]
        for value in invalid_values:
            assert validators.validate_legibility(value) is False


class TestValidateConsent:
    """Test validate_consent function"""

    def test_validate_consent_valid(self):
        """Test validation with valid consent values"""
        valid_consents = ["on", True, "1"]
        for consent in valid_consents:
            assert validators.validate_consent(consent) is True

    def test_validate_consent_invalid(self):
        """Test validation with invalid consent values"""
        invalid_consents = ["", False, "0", "off", None, "yes"]
        for consent in invalid_consents:
            assert validators.validate_consent(consent) is False


class TestValidateFormData:
    """Test validate_form_data function with complete forms"""

    def test_validate_form_data_complete_valid(self, sample_form_data):
        """Test validation with complete valid form data"""
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is True
        assert len(result["errors"]) == 0

    def test_validate_form_data_missing_decade(self, sample_form_data):
        """Test validation with missing decade field"""
        sample_form_data["decade_written"] = ""
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is False
        assert "יש לבחור עשור בו נכתב הטקסט" in result["errors"]

    def test_validate_form_data_invalid_decade(self, sample_form_data):
        """Test validation with invalid decade value"""
        sample_form_data["decade_written"] = "Invalid Decade"
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is False
        assert "העשור שנבחר אינו תקין" in result["errors"]

    def test_validate_form_data_missing_age_range(self, sample_form_data):
        """Test validation with missing age range"""
        sample_form_data["writer_age_range"] = ""
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is False
        assert "יש לבחור טווח גיל של הכותב" in result["errors"]

    def test_validate_form_data_invalid_age_range(self, sample_form_data):
        """Test validation with invalid age range"""
        sample_form_data["writer_age_range"] = "Invalid Age"
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is False
        assert "טווח הגיל שנבחר אינו תקין" in result["errors"]

    def test_validate_form_data_missing_gender(self, sample_form_data):
        """Test validation with missing gender"""
        sample_form_data["writer_gender"] = ""
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is False
        assert "יש לבחור מין" in result["errors"]

    def test_validate_form_data_invalid_gender(self, sample_form_data):
        """Test validation with invalid gender"""
        sample_form_data["writer_gender"] = "Invalid Gender"
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is False
        assert "המין שנבחר אינו תקין" in result["errors"]

    def test_validate_form_data_missing_language(self, sample_form_data):
        """Test validation with missing language"""
        sample_form_data["native_language"] = ""
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is False
        assert "יש לבחור שפת אם" in result["errors"]

    def test_validate_form_data_invalid_language(self, sample_form_data):
        """Test validation with invalid language"""
        sample_form_data["native_language"] = "Invalid Language"
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is False
        assert "השפה שנבחרה אינה תקינה" in result["errors"]

    def test_validate_form_data_invalid_legibility_out_of_range(self, sample_form_data):
        """Test validation with legibility score out of range"""
        sample_form_data["legibility_score"] = "15"
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is False
        assert "ציון הקריאות חייב להיות בין 1 ל-10" in result["errors"]

    def test_validate_form_data_invalid_legibility_non_numeric(self, sample_form_data):
        """Test validation with non-numeric legibility score"""
        sample_form_data["legibility_score"] = "abc"
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is False
        assert "ציון הקריאות אינו תקין" in result["errors"]

    def test_validate_form_data_missing_consent(self, sample_form_data):
        """Test validation with missing consent"""
        sample_form_data["consent_given"] = ""
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is False
        assert "יש לאשר את תנאי השימוש" in result["errors"]

    def test_validate_form_data_invalid_consent(self, sample_form_data):
        """Test validation with invalid consent value"""
        sample_form_data["consent_given"] = "off"
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is False
        assert "יש לאשר את תנאי השימוש" in result["errors"]

    def test_validate_form_data_all_invalid(self):
        """Test validation with all fields invalid"""
        invalid_data = {
            "decade_written": "Invalid",
            "writer_age_range": "Invalid",
            "writer_gender": "Invalid",
            "native_language": "Invalid",
            "legibility_score": "20",
            "consent_given": "",
        }
        result = validators.validate_form_data(invalid_data)
        assert result["valid"] is False
        # Should have at least 6 errors (one for each required field)
        assert len(result["errors"]) >= 6

    def test_validate_form_data_optional_notes(self, sample_form_data):
        """Test that additional notes are optional"""
        # Remove notes field
        sample_form_data.pop("additional_notes", None)
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is True

        # Empty notes should also be valid
        sample_form_data["additional_notes"] = ""
        result = validators.validate_form_data(sample_form_data)
        assert result["valid"] is True

    def test_hebrew_error_messages(self):
        """Test that all error messages are in Hebrew"""
        empty_data = {}
        result = validators.validate_form_data(empty_data)
        assert result["valid"] is False

        # Check that all error messages contain Hebrew characters
        for error in result["errors"]:
            # Hebrew unicode range: U+0590 to U+05FF
            has_hebrew = any("\u0590" <= char <= "\u05FF" for char in error)
            assert has_hebrew, f"Error message not in Hebrew: {error}"
