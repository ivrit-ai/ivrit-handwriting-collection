/**
 * File Upload Handling for Hebrew Handwriting Collection
 */

document.addEventListener('DOMContentLoaded', function() {
    // Get elements
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');
    const cameraInput = document.getElementById('cameraInput');
    const cameraBtn = document.getElementById('cameraBtn');
    const uploadForm = document.getElementById('uploadForm');
    const filePreview = document.getElementById('filePreview');
    const fileList = document.getElementById('fileList');
    const continueBtn = document.getElementById('continueBtn');

    // Check if we're on the upload page
    if (!uploadArea) return;

    let selectedFiles = [];

    // Detect mobile device
    function isMobileDevice() {
        return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);
    }

    // Show/hide camera button based on device
    if (isMobileDevice() && cameraBtn) {
        cameraBtn.style.display = 'inline-block';
    }

    // Camera button (upload area click is handled natively via label)
    if (cameraBtn) {
        cameraBtn.addEventListener('click', function(e) {
            e.preventDefault();
            cameraInput.click();
        });
    }

    // Handle file selection
    function handleFiles(files) {
        if (files.length === 0) return;

        // Convert FileList to Array and add to selectedFiles
        const filesArray = Array.from(files);

        // Check max files limit (20 files)
        const maxFiles = 20;
        if (selectedFiles.length + filesArray.length > maxFiles) {
            alert(`ניתן להעלות עד ${maxFiles} קבצים בכל פעם`);
            return;
        }

        // Validate and add files
        filesArray.forEach(file => {
            // Check file size (25 MB)
            const maxSize = 25 * 1024 * 1024;
            if (file.size > maxSize) {
                alert(`הקובץ ${file.name} גדול מדי (מקסימום 25 MB)`);
                return;
            }

            // Check file type
            const allowedTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/heic', 'image/heif', 'application/pdf'];
            const allowedExtensions = ['.jpg', '.jpeg', '.png', '.heic', '.heif', '.pdf'];
            const ext = '.' + file.name.split('.').pop().toLowerCase();

            if (!allowedTypes.includes(file.type) && !allowedExtensions.includes(ext)) {
                alert(`סוג הקובץ ${file.name} אינו נתמך`);
                return;
            }

            selectedFiles.push(file);
        });

        // Update UI
        updateFilePreview();
    }

    // Update file preview
    function updateFilePreview() {
        const fileSummary = document.getElementById('fileSummary');

        if (selectedFiles.length === 0) {
            filePreview.style.display = 'none';
            continueBtn.disabled = true;
            return;
        }

        // Show preview
        filePreview.style.display = 'block';
        continueBtn.disabled = false;

        // Calculate total size
        const totalSize = selectedFiles.reduce((sum, file) => sum + file.size, 0);

        // Update summary
        fileSummary.textContent = `${selectedFiles.length} קבצים נבחרו (${formatFileSize(totalSize)})`;

        // Clear list
        fileList.innerHTML = '';

        // Add files to list
        selectedFiles.forEach((file, index) => {
            const li = document.createElement('li');

            const nameSpan = document.createElement('span');
            nameSpan.className = 'file-name';
            nameSpan.textContent = file.name;

            const sizeSpan = document.createElement('span');
            sizeSpan.className = 'file-size';
            sizeSpan.textContent = formatFileSize(file.size);

            const removeBtn = document.createElement('button');
            removeBtn.type = 'button';
            removeBtn.textContent = '✕';
            removeBtn.className = 'btn-remove';
            removeBtn.style.cssText = 'background:none;border:none;color:#ef4444;cursor:pointer;font-size:1.2rem;padding:0.25rem 0.5rem;';
            removeBtn.onclick = function() {
                selectedFiles.splice(index, 1);
                updateFilePreview();
            };

            li.appendChild(nameSpan);
            li.appendChild(sizeSpan);
            li.appendChild(removeBtn);
            fileList.appendChild(li);
        });
    }

    // Format file size
    function formatFileSize(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
        if (bytes < 1024 * 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
        return (bytes / (1024 * 1024 * 1024)).toFixed(1) + ' GB';
    }

    // File input change event
    if (fileInput) {
        fileInput.addEventListener('change', function(e) {
            handleFiles(this.files);
        });
    }

    // Camera input change event
    if (cameraInput) {
        cameraInput.addEventListener('change', function(e) {
            handleFiles(this.files);
        });
    }

    // Drag and drop
    if (uploadArea) {
        uploadArea.addEventListener('dragover', function(e) {
            e.preventDefault();
            e.stopPropagation();
            uploadArea.classList.add('dragover');
        });

        uploadArea.addEventListener('dragleave', function(e) {
            e.preventDefault();
            e.stopPropagation();
            uploadArea.classList.remove('dragover');
        });

        uploadArea.addEventListener('drop', function(e) {
            e.preventDefault();
            e.stopPropagation();
            uploadArea.classList.remove('dragover');

            const files = e.dataTransfer.files;
            handleFiles(files);
        });
    }

    // Form submission
    if (uploadForm) {
        uploadForm.addEventListener('submit', function(e) {
            if (selectedFiles.length === 0) {
                e.preventDefault();
                alert('אנא בחר לפחות קובץ אחד');
                return;
            }

            // Create a new DataTransfer object to set files
            const dataTransfer = new DataTransfer();
            selectedFiles.forEach(file => {
                dataTransfer.items.add(file);
            });

            // Update the file input with selected files
            fileInput.files = dataTransfer.files;

            // Show loading state
            continueBtn.textContent = 'מעלה קבצים...';
            continueBtn.disabled = true;
        });
    }
});
