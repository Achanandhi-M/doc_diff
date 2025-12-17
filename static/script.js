// PDF Diff Platform - Frontend JavaScript

// Global state
let currentJobId = null;

// DOM Elements
const compareForm = document.getElementById('compareForm');
const oldPdfInput = document.getElementById('oldPdf');
const newPdfInput = document.getElementById('newPdf');
const chapterNameInput = document.getElementById('chapterName');
const compareBtn = document.getElementById('compareBtn');

const oldPdfZone = document.getElementById('oldPdfZone');
const newPdfZone = document.getElementById('newPdfZone');
const oldPdfName = document.getElementById('oldPdfName');
const newPdfName = document.getElementById('newPdfName');

const progressSection = document.getElementById('progressSection');
const resultsSection = document.getElementById('resultsSection');
const errorSection = document.getElementById('errorSection');

const progressText = document.getElementById('progressText');
const progressDetail = document.getElementById('progressDetail');

const downloadBtn = document.getElementById('downloadBtn');
const newComparisonBtn = document.getElementById('newComparisonBtn');
const retryBtn = document.getElementById('retryBtn');

const errorMessage = document.getElementById('errorMessage');

// File Upload Handlers
function setupFileUpload(inputElement, zoneElement, nameElement) {
    // Click to browse
    zoneElement.addEventListener('click', (e) => {
        if (e.target !== inputElement) {
            inputElement.click();
        }
    });

    // File selected
    inputElement.addEventListener('change', (e) => {
        const file = e.target.files[0];
        if (file) {
            nameElement.textContent = `✓ ${file.name}`;
            zoneElement.style.borderColor = 'var(--success)';
        }
    });

    // Drag and drop
    zoneElement.addEventListener('dragover', (e) => {
        e.preventDefault();
        zoneElement.classList.add('drag-over');
    });

    zoneElement.addEventListener('dragleave', () => {
        zoneElement.classList.remove('drag-over');
    });

    zoneElement.addEventListener('drop', (e) => {
        e.preventDefault();
        zoneElement.classList.remove('drag-over');

        const files = e.dataTransfer.files;
        if (files.length > 0 && files[0].type === 'application/pdf') {
            inputElement.files = files;
            nameElement.textContent = `✓ ${files[0].name}`;
            zoneElement.style.borderColor = 'var(--success)';
        }
    });
}

// Initialize file uploads
setupFileUpload(oldPdfInput, oldPdfZone, oldPdfName);
setupFileUpload(newPdfInput, newPdfZone, newPdfName);

// Form submission
compareForm.addEventListener('submit', async (e) => {
    e.preventDefault();

    const oldPdf = oldPdfInput.files[0];
    const newPdf = newPdfInput.files[0];
    const chapterName = chapterNameInput.value.trim();

    if (!oldPdf || !newPdf || !chapterName) {
        showError('Please upload both PDFs and enter a chapter name');
        return;
    }

    // Show progress
    showProgress();

    // Create FormData
    const formData = new FormData();
    formData.append('old_pdf', oldPdf);
    formData.append('new_pdf', newPdf);
    formData.append('chapter_name', chapterName);

    try {
        // Call API
        updateProgress('Uploading PDFs...', 'Please wait while we process your files');

        const response = await fetch('/api/compare', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Comparison failed');
        }

        // Success
        currentJobId = data.job_id;
        showResults(data.summary);

    } catch (error) {
        console.error('Error:', error);
        showError(error.message || 'An error occurred during comparison');
    }
});

// Show/hide sections
function showProgress() {
    document.querySelector('.upload-section').style.display = 'none';
    progressSection.style.display = 'block';
    resultsSection.style.display = 'none';
    errorSection.style.display = 'none';
}

function showResults(summary) {
    progressSection.style.display = 'none';
    resultsSection.style.display = 'block';
    errorSection.style.display = 'none';

    // Update statistics
    document.getElementById('totalChanges').textContent = summary.total_changes;
    document.getElementById('additions').textContent = summary.additions;
    document.getElementById('deletions').textContent = summary.deletions;
    document.getElementById('modifications').textContent = summary.modifications;
    document.getElementById('tableChanges').textContent = summary.table_changes || 0;
}

function showError(message) {
    document.querySelector('.upload-section').style.display = 'none';
    progressSection.style.display = 'none';
    resultsSection.style.display = 'none';
    errorSection.style.display = 'block';

    // Check if message contains chapter list (format: "Available chapters: ['ch1', 'ch2']")
    const chapterMatch = message.match(/Available chapters: \[(.*?)\]/);

    if (chapterMatch) {
        // Parse the chapter list
        const chaptersStr = chapterMatch[1];
        const chapters = chaptersStr.split(',').map(ch => ch.trim().replace(/^'|'$/g, ''));

        // Split the error into main message and chapter list
        const mainMessage = message.split('Available chapters:')[0].trim();

        // Create formatted HTML
        let html = `<p><strong>${mainMessage}</strong></p>`;
        html += '<p style="margin-top: 1rem;"><strong>Available chapters in your PDF:</strong></p>';
        html += '<ul style="text-align: left; margin: 1rem 0; padding-left: 2rem;">';

        chapters.forEach(chapter => {
            html += `<li style="margin: 0.5rem 0; cursor: pointer; color: #3b82f6;" 
                         onclick="document.getElementById('chapterName').value='${chapter.replace(/'/g, "\\'")}'; 
                                  document.getElementById('retryBtn').click();">
                         ${chapter}
                     </li>`;
        });

        html += '</ul>';
        html += '<p style="margin-top: 1rem; font-size: 0.9rem; color: #94a3b8;">💡 Click on a chapter name to auto-fill and retry</p>';

        errorMessage.innerHTML = html;
    } else {
        // Regular error message
        errorMessage.textContent = message;
    }
}

function resetForm() {
    document.querySelector('.upload-section').style.display = 'block';
    progressSection.style.display = 'none';
    resultsSection.style.display = 'none';
    errorSection.style.display = 'none';

    compareForm.reset();
    oldPdfName.textContent = '';
    newPdfName.textContent = '';
    oldPdfZone.style.borderColor = '';
    newPdfZone.style.borderColor = '';
    currentJobId = null;
}

function updateProgress(text, detail) {
    progressText.textContent = text;
    progressDetail.textContent = detail;
}

// Download button
downloadBtn.addEventListener('click', async () => {
    if (!currentJobId) {
        showError('No job ID available');
        return;
    }

    try {
        // Download file
        const response = await fetch(`/api/download/${currentJobId}`);

        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || 'Download failed');
        }

        // Create blob and download
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `pdf_diff_${chapterNameInput.value.replace(/\s+/g, '_')}.pdf`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);

        // Optionally cleanup
        // await cleanupJob(currentJobId);

    } catch (error) {
        console.error('Download error:', error);
        showError(error.message || 'Failed to download PDF');
    }
});

// New comparison button
newComparisonBtn.addEventListener('click', () => {
    resetForm();
});

// Retry button
retryBtn.addEventListener('click', () => {
    resetForm();
});

// Cleanup job (optional)
async function cleanupJob(jobId) {
    try {
        await fetch(`/api/cleanup/${jobId}`, {
            method: 'DELETE'
        });
    } catch (error) {
        console.error('Cleanup error:', error);
    }
}

// Add smooth scroll behavior
document.documentElement.style.scrollBehavior = 'smooth';

// Add keyboard shortcuts
document.addEventListener('keydown', (e) => {
    // Ctrl/Cmd + Enter to submit form
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        if (document.querySelector('.upload-section').style.display !== 'none') {
            compareForm.dispatchEvent(new Event('submit'));
        }
    }
});

// Log initialization
console.log('PDF Diff Platform - Frontend loaded');
console.log('Ready to compare PDFs');
