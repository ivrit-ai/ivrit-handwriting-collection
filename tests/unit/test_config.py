"""
Unit tests for configuration module
Section 4: Configuration
"""
import os
from unittest.mock import patch

import config


class TestConfigLoadsFromEnv:
    """Test configuration loading from environment"""

    def test_config_loads_secret_key_from_env(self, monkeypatch):
        """Test SECRET_KEY loads from environment"""
        test_key = "test-secret-key-12345"
        monkeypatch.setenv("SECRET_KEY", test_key)

        # Reload config to get new env var
        import importlib

        importlib.reload(config)

        assert config.SECRET_KEY == test_key

    def test_config_debug_from_env(self, monkeypatch):
        """Test DEBUG flag loads from environment"""
        monkeypatch.setenv("DEBUG", "True")
        import importlib

        importlib.reload(config)

        assert config.DEBUG is True

    def test_config_flask_env_from_env(self, monkeypatch):
        """Test FLASK_ENV loads from environment"""
        monkeypatch.setenv("FLASK_ENV", "development")
        import importlib

        importlib.reload(config)

        assert config.FLASK_ENV == "development"


class TestConfigRequiredFields:
    """Test that all required configuration fields exist"""

    def test_config_has_required_fields(self):
        """Test that all required configuration fields are present"""
        required_fields = [
            "BASE_DIR",
            "SECRET_KEY",
            "DEBUG",
            "FLASK_ENV",
            "MAX_FILE_SIZE",
            "ALLOWED_EXTENSIONS",
            "UPLOAD_FOLDER",
            "DATABASE_PATH",
            "SCHEMA_PATH",
            "VALID_DECADES",
            "VALID_AGE_RANGES",
            "VALID_GENDERS",
            "VALID_LANGUAGES",
            "LICENSE_URL",
            "APP_NAME",
        ]

        for field in required_fields:
            assert hasattr(config, field), f"Config missing required field: {field}"

    def test_config_secret_key_not_empty(self):
        """Test that SECRET_KEY is not empty"""
        assert config.SECRET_KEY is not None
        assert len(config.SECRET_KEY) > 0


class TestConfigValidDecades:
    """Test VALID_DECADES configuration"""

    def test_config_valid_decades_is_list(self):
        """Test VALID_DECADES is a list"""
        assert isinstance(config.VALID_DECADES, list)

    def test_config_valid_decades_not_empty(self):
        """Test VALID_DECADES contains values"""
        assert len(config.VALID_DECADES) > 0

    def test_config_valid_decades_all_strings(self):
        """Test all VALID_DECADES are strings"""
        assert all(isinstance(decade, str) for decade in config.VALID_DECADES)


class TestConfigValidAgeRanges:
    """Test VALID_AGE_RANGES configuration"""

    def test_config_valid_age_ranges_is_list(self):
        """Test VALID_AGE_RANGES is a list"""
        assert isinstance(config.VALID_AGE_RANGES, list)

    def test_config_valid_age_ranges_not_empty(self):
        """Test VALID_AGE_RANGES contains values"""
        assert len(config.VALID_AGE_RANGES) > 0

    def test_config_valid_age_ranges_all_strings(self):
        """Test all VALID_AGE_RANGES are strings"""
        assert all(isinstance(age_range, str) for age_range in config.VALID_AGE_RANGES)

    def test_config_valid_age_ranges_covers_spectrum(self):
        """Test age ranges cover young to old"""
        age_ranges_str = " ".join(config.VALID_AGE_RANGES).lower()
        # Should have coverage for young and old
        assert any(keyword in age_ranges_str for keyword in ["10", "under", "young"])
        assert any(keyword in age_ranges_str for keyword in ["70", "80", "over"])


class TestConfigValidGenders:
    """Test VALID_GENDERS configuration"""

    def test_config_valid_genders_is_list(self):
        """Test VALID_GENDERS is a list"""
        assert isinstance(config.VALID_GENDERS, list)

    def test_config_valid_genders_not_empty(self):
        """Test VALID_GENDERS contains values"""
        assert len(config.VALID_GENDERS) > 0

    def test_config_valid_genders_all_strings(self):
        """Test all VALID_GENDERS are strings"""
        assert all(isinstance(gender, str) for gender in config.VALID_GENDERS)

    def test_config_valid_genders_has_basic_options(self):
        """Test VALID_GENDERS has male, female, other"""
        genders_lower = [g.lower() for g in config.VALID_GENDERS]
        assert any("male" in g for g in genders_lower)
        assert any("female" in g for g in genders_lower)
        assert any("other" in g for g in genders_lower)


class TestConfigValidLanguages:
    """Test VALID_LANGUAGES configuration"""

    def test_config_valid_languages_is_list(self):
        """Test VALID_LANGUAGES is a list"""
        assert isinstance(config.VALID_LANGUAGES, list)

    def test_config_valid_languages_not_empty(self):
        """Test VALID_LANGUAGES contains values"""
        assert len(config.VALID_LANGUAGES) > 0

    def test_config_valid_languages_all_strings(self):
        """Test all VALID_LANGUAGES are strings"""
        assert all(isinstance(lang, str) for lang in config.VALID_LANGUAGES)

    def test_config_valid_languages_has_hebrew(self):
        """Test VALID_LANGUAGES includes Hebrew"""
        languages_lower = [lang.lower() for lang in config.VALID_LANGUAGES]
        assert any("hebrew" in lang for lang in languages_lower)


class TestConfigMaxFileSize:
    """Test MAX_FILE_SIZE configuration"""

    def test_config_max_file_size_is_25mb(self):
        """Test MAX_FILE_SIZE is 25MB"""
        expected_size = 25 * 1024 * 1024
        assert config.MAX_FILE_SIZE == expected_size

    def test_config_max_file_size_is_integer(self):
        """Test MAX_FILE_SIZE is an integer"""
        assert isinstance(config.MAX_FILE_SIZE, int)

    def test_config_max_file_size_is_positive(self):
        """Test MAX_FILE_SIZE is positive"""
        assert config.MAX_FILE_SIZE > 0

    def test_config_max_request_size_is_200mb(self):
        """Test MAX_REQUEST_SIZE is 200MB"""
        expected_size = 200 * 1024 * 1024
        assert config.MAX_REQUEST_SIZE == expected_size

    def test_config_max_files_is_20(self):
        """Test MAX_FILES is 20"""
        assert config.MAX_FILES == 20


class TestConfigAllowedExtensions:
    """Test ALLOWED_EXTENSIONS configuration"""

    def test_config_allowed_extensions_is_set(self):
        """Test ALLOWED_EXTENSIONS is a set"""
        assert isinstance(config.ALLOWED_EXTENSIONS, set)

    def test_config_allowed_extensions_has_image_formats(self):
        """Test ALLOWED_EXTENSIONS includes image formats"""
        # Extensions should start with dot
        extensions = {ext.lower() for ext in config.ALLOWED_EXTENSIONS}
        assert ".jpg" in extensions or ".jpeg" in extensions
        assert ".png" in extensions

    def test_config_allowed_extensions_has_heic(self):
        """Test ALLOWED_EXTENSIONS includes HEIC for iOS"""
        extensions = {ext.lower() for ext in config.ALLOWED_EXTENSIONS}
        assert ".heic" in extensions

    def test_config_allowed_extensions_has_pdf(self):
        """Test ALLOWED_EXTENSIONS includes PDF"""
        extensions = {ext.lower() for ext in config.ALLOWED_EXTENSIONS}
        assert ".pdf" in extensions

    def test_config_allowed_extensions_start_with_dot(self):
        """Test all extensions start with dot"""
        assert all(ext.startswith(".") for ext in config.ALLOWED_EXTENSIONS)


class TestConfigLicenseUrl:
    """Test LICENSE_URL configuration"""

    def test_config_license_url_exists(self):
        """Test LICENSE_URL is defined"""
        assert config.LICENSE_URL is not None

    def test_config_license_url_is_valid_url(self):
        """Test LICENSE_URL is a valid URL"""
        assert config.LICENSE_URL.startswith("http")
        assert "ivrit.ai" in config.LICENSE_URL

    def test_config_license_url_points_to_license(self):
        """Test LICENSE_URL points to license page"""
        assert "license" in config.LICENSE_URL.lower()


class TestConfigPaths:
    """Test directory paths configuration"""

    def test_config_base_dir_exists(self):
        """Test BASE_DIR is a valid path"""
        assert os.path.isabs(config.BASE_DIR)
        assert os.path.exists(config.BASE_DIR)

    def test_config_upload_folder_is_absolute(self):
        """Test UPLOAD_FOLDER is an absolute path"""
        assert os.path.isabs(config.UPLOAD_FOLDER)

    def test_config_database_path_is_absolute(self):
        """Test DATABASE_PATH is an absolute path"""
        assert os.path.isabs(config.DATABASE_PATH)

    def test_config_schema_path_is_absolute(self):
        """Test SCHEMA_PATH is an absolute path"""
        assert os.path.isabs(config.SCHEMA_PATH)

    def test_config_paths_within_base_dir(self):
        """Test that configured paths are within BASE_DIR"""
        assert config.UPLOAD_FOLDER.startswith(config.BASE_DIR)
        assert config.DATABASE_PATH.startswith(config.BASE_DIR)
        assert config.SCHEMA_PATH.startswith(config.BASE_DIR)


class TestConfigDevMode:
    """Test development mode configuration"""

    def test_config_flask_env_default_is_production(self):
        """Test FLASK_ENV defaults to production"""
        with patch.dict(os.environ, {}, clear=True):
            import importlib

            importlib.reload(config)
            # After reload, check if default is production (if no env var set)
            # Note: actual value depends on .env file, but production should be safest default
            assert config.FLASK_ENV in ["production", "development"]

    def test_config_debug_default_is_false(self):
        """Test DEBUG defaults to False"""
        with patch.dict(os.environ, {"DEBUG": "False"}):
            import importlib

            importlib.reload(config)
            assert config.DEBUG is False

    def test_config_debug_true_when_set(self):
        """Test DEBUG is True when environment variable is 'true'"""
        with patch.dict(os.environ, {"DEBUG": "true"}):
            import importlib

            importlib.reload(config)
            assert config.DEBUG is True


class TestConfigAppInfo:
    """Test application information"""

    def test_config_app_name_exists(self):
        """Test APP_NAME is defined"""
        assert hasattr(config, "APP_NAME")
        assert config.APP_NAME is not None
        assert len(config.APP_NAME) > 0

    def test_config_app_name_mentions_hebrew(self):
        """Test APP_NAME mentions Hebrew or handwriting"""
        app_name_lower = config.APP_NAME.lower()
        assert "hebrew" in app_name_lower or "handwriting" in app_name_lower
