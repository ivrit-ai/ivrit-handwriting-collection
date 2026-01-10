"""
Form validation utilities for Hebrew Handwriting Collection Application
"""
import config


def validate_form_data(form_data):
    """
    Validate all form fields

    Args:
        form_data (dict or ImmutableMultiDict): Form data from request

    Returns:
        dict: {
            'valid': bool,
            'errors': list of error messages in Hebrew
        }
    """
    errors = []

    # Validate decade
    decade = form_data.get('decade_written', '').strip()
    if not decade:
        errors.append('יש לבחור עשור בו נכתב הטקסט')
    elif decade not in config.VALID_DECADES:
        errors.append('העשור שנבחר אינו תקין')

    # Validate age range
    age_range = form_data.get('writer_age_range', '').strip()
    if not age_range:
        errors.append('יש לבחור טווח גיל של הכותב')
    elif age_range not in config.VALID_AGE_RANGES:
        errors.append('טווח הגיל שנבחר אינו תקין')

    # Validate gender
    gender = form_data.get('writer_gender', '').strip()
    if not gender:
        errors.append('יש לבחור מין')
    elif gender not in config.VALID_GENDERS:
        errors.append('המין שנבחר אינו תקין')

    # Validate language
    language = form_data.get('native_language', '').strip()
    if not language:
        errors.append('יש לבחור שפת אם')
    elif language not in config.VALID_LANGUAGES:
        errors.append('השפה שנבחרה אינה תקינה')

    # Validate legibility score
    try:
        legibility = int(form_data.get('legibility_score', 0))
        if not 1 <= legibility <= 10:
            errors.append('ציון הקריאות חייב להיות בין 1 ל-10')
    except (ValueError, TypeError):
        errors.append('ציון הקריאות אינו תקין')

    # Validate consent
    consent = form_data.get('consent_given')
    if not consent or consent != 'on':
        errors.append('יש לאשר את תנאי השימוש')

    # Additional notes are optional - no validation needed

    return {
        'valid': len(errors) == 0,
        'errors': errors
    }


def validate_decade(value):
    """Validate decade field"""
    return value in config.VALID_DECADES


def validate_age_range(value):
    """Validate age range field"""
    return value in config.VALID_AGE_RANGES


def validate_gender(value):
    """Validate gender field"""
    return value in config.VALID_GENDERS


def validate_language(value):
    """Validate language field"""
    return value in config.VALID_LANGUAGES


def validate_legibility(value):
    """Validate legibility score (1-10)"""
    try:
        score = int(value)
        return 1 <= score <= 10
    except (ValueError, TypeError):
        return False


def validate_consent(value):
    """Validate consent checkbox"""
    return value == 'on' or value is True or value == '1'
