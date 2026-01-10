/**
 * Form Validation for Hebrew Handwriting Collection
 */

document.addEventListener('DOMContentLoaded', function() {
    const metadataForm = document.getElementById('metadataForm');

    if (!metadataForm) return;

    // Form elements
    const decadeSelect = document.getElementById('decade_written');
    const ageRangeSelect = document.getElementById('writer_age_range');
    const genderSelect = document.getElementById('writer_gender');
    const languageSelect = document.getElementById('native_language');
    const legibilityInput = document.getElementById('legibility_score');
    const consentCheckbox = document.getElementById('consent_given');
    const submitBtn = document.getElementById('submitBtn');

    // Validation rules
    const validDecades = [
        'after_2020', '2010_2020', '2000_2010', '1990_2000',
        '1980_1990', '1970_1980', '1960_1970', '1950_earlier'
    ];

    const validAgeRanges = [
        'under_10', '10_20', '20_30', '30_40', '40_50',
        '50_60', '60_70', '70_80', 'over_80'
    ];

    const validGenders = ['male', 'female', 'other'];
    const validLanguages = ['hebrew', 'other'];

    // Validate individual field
    function validateField(field, value, validOptions, errorMessage) {
        if (!value || value === '') {
            return { valid: false, error: errorMessage };
        }

        if (validOptions && !validOptions.includes(value)) {
            return { valid: false, error: errorMessage };
        }

        return { valid: true };
    }

    // Validate entire form
    function validateForm() {
        const errors = [];

        // Validate decade
        const decadeResult = validateField(
            decadeSelect,
            decadeSelect.value,
            validDecades,
            'יש לבחור עשור בו נכתב הטקסט'
        );
        if (!decadeResult.valid) errors.push(decadeResult.error);

        // Validate age range
        const ageResult = validateField(
            ageRangeSelect,
            ageRangeSelect.value,
            validAgeRanges,
            'יש לבחור טווח גיל של הכותב'
        );
        if (!ageResult.valid) errors.push(ageResult.error);

        // Validate gender
        const genderResult = validateField(
            genderSelect,
            genderSelect.value,
            validGenders,
            'יש לבחור מין'
        );
        if (!genderResult.valid) errors.push(genderResult.error);

        // Validate language
        const languageResult = validateField(
            languageSelect,
            languageSelect.value,
            validLanguages,
            'יש לבחור שפת אם'
        );
        if (!languageResult.valid) errors.push(languageResult.error);

        // Validate legibility
        const legibility = parseInt(legibilityInput.value);
        if (isNaN(legibility) || legibility < 1 || legibility > 10) {
            errors.push('ציון הקריאות חייב להיות בין 1 ל-10');
        }

        // Validate consent
        if (!consentCheckbox.checked) {
            errors.push('יש לאשר את תנאי השימוש');
        }

        return {
            valid: errors.length === 0,
            errors: errors
        };
    }

    // Show error messages
    function showErrors(errors) {
        // Remove existing error display
        const existingError = document.querySelector('.validation-errors');
        if (existingError) {
            existingError.remove();
        }

        if (errors.length === 0) return;

        // Create error display
        const errorDiv = document.createElement('div');
        errorDiv.className = 'validation-errors';
        errorDiv.style.cssText = `
            background-color: #fee2e2;
            border: 2px solid #ef4444;
            border-radius: 8px;
            padding: 1rem;
            margin: 1rem 0;
            text-align: right;
        `;

        const errorTitle = document.createElement('p');
        errorTitle.style.fontWeight = 'bold';
        errorTitle.style.color = '#991b1b';
        errorTitle.textContent = 'נמצאו שגיאות בטופס:';
        errorDiv.appendChild(errorTitle);

        const errorList = document.createElement('ul');
        errorList.style.cssText = 'list-style: none; margin: 0.5rem 0 0 0; padding: 0;';
        errors.forEach(error => {
            const li = document.createElement('li');
            li.style.cssText = 'color: #991b1b; padding: 0.25rem 0;';
            li.textContent = '⚠ ' + error;
            errorList.appendChild(li);
        });
        errorDiv.appendChild(errorList);

        // Insert before form
        metadataForm.insertBefore(errorDiv, metadataForm.firstChild);

        // Scroll to errors
        errorDiv.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }

    // Add visual feedback to invalid fields
    function highlightInvalidFields(errors) {
        // Reset all fields
        [decadeSelect, ageRangeSelect, genderSelect, languageSelect, legibilityInput].forEach(field => {
            if (field) {
                field.style.borderColor = '';
            }
        });

        // Highlight invalid fields
        if (errors.includes('יש לבחור עשור בו נכתב הטקסט')) {
            decadeSelect.style.borderColor = '#ef4444';
        }
        if (errors.includes('יש לבחור טווח גיל של הכותב')) {
            ageRangeSelect.style.borderColor = '#ef4444';
        }
        if (errors.includes('יש לבחור מין')) {
            genderSelect.style.borderColor = '#ef4444';
        }
        if (errors.includes('יש לבחור שפת אם')) {
            languageSelect.style.borderColor = '#ef4444';
        }
        if (errors.some(e => e.includes('קריאות'))) {
            legibilityInput.style.borderColor = '#ef4444';
        }
    }

    // Form submission
    metadataForm.addEventListener('submit', function(e) {
        e.preventDefault();

        // Validate form
        const validation = validateForm();

        if (!validation.valid) {
            // Show errors
            showErrors(validation.errors);
            highlightInvalidFields(validation.errors);
            return false;
        }

        // Remove any error messages
        const existingError = document.querySelector('.validation-errors');
        if (existingError) {
            existingError.remove();
        }

        // Show loading state
        submitBtn.textContent = 'שולח...';
        submitBtn.disabled = true;

        // Submit the form
        this.submit();
    });

    // Real-time validation on blur
    [decadeSelect, ageRangeSelect, genderSelect, languageSelect].forEach(field => {
        if (field) {
            field.addEventListener('blur', function() {
                if (this.value === '') {
                    this.style.borderColor = '#ef4444';
                } else {
                    this.style.borderColor = '';
                }
            });

            field.addEventListener('change', function() {
                if (this.value !== '') {
                    this.style.borderColor = '';
                }
            });
        }
    });

    // Consent checkbox validation
    if (consentCheckbox) {
        consentCheckbox.addEventListener('change', function() {
            const consentGroup = this.closest('.consent-group');
            if (this.checked) {
                consentGroup.style.borderColor = '';
            } else {
                consentGroup.style.borderColor = '#ef4444';
            }
        });
    }
});
