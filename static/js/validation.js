/**
 * Form Validation for Hebrew Handwriting Collection
 */

document.addEventListener('DOMContentLoaded', function() {
    const metadataForm = document.getElementById('metadataForm');

    if (!metadataForm) return;

    // Form elements - updated for new form structure
    const decadeHidden = document.getElementById('decade_written');
    const ageRangeHidden = document.getElementById('writer_age_range');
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

    // Validate entire form
    function validateForm() {
        const errors = [];

        // Validate decade (from hidden input, set by slider)
        if (!decadeHidden || !decadeHidden.value || !validDecades.includes(decadeHidden.value)) {
            errors.push('יש לבחור עשור בו נכתב הטקסט');
        }

        // Validate age range (from hidden input, set by slider)
        if (!ageRangeHidden || !ageRangeHidden.value || !validAgeRanges.includes(ageRangeHidden.value)) {
            errors.push('יש לבחור טווח גיל של הכותב');
        }

        // Validate gender (radio buttons)
        const genderSelected = document.querySelector('input[name="writer_gender"]:checked');
        if (!genderSelected || !validGenders.includes(genderSelected.value)) {
            errors.push('יש לבחור מין');
        }

        // Validate language (radio buttons)
        const languageSelected = document.querySelector('input[name="native_language"]:checked');
        if (!languageSelected || !validLanguages.includes(languageSelected.value)) {
            errors.push('יש לבחור שפת אם');
        }

        // If "other" language selected, check if text is provided
        if (languageSelected && languageSelected.value === 'other') {
            const otherLangInput = document.getElementById('native_language_other');
            if (!otherLangInput || !otherLangInput.value.trim()) {
                errors.push('יש לציין את שפת האם');
            }
        }

        // Validate legibility
        const legibility = parseInt(legibilityInput.value);
        if (isNaN(legibility) || legibility < 1 || legibility > 10) {
            errors.push('ציון הקריאות חייב להיות בין 1 ל-10');
        }

        // Validate consent
        if (!consentCheckbox || !consentCheckbox.checked) {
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

    // Form submission
    metadataForm.addEventListener('submit', function(e) {
        e.preventDefault();

        // Validate form
        const validation = validateForm();

        if (!validation.valid) {
            // Show errors
            showErrors(validation.errors);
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
