const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('fileInput');
const loader = document.getElementById('loader');
const resultsArea = document.getElementById('resultsArea');
const uploadSection = document.querySelector('.upload-area');

// Drag and drop events
['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
    dropZone.addEventListener(eventName, preventDefaults, false);
});

function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
}

['dragenter', 'dragover'].forEach(eventName => {
    dropZone.addEventListener(eventName, () => {
        dropZone.classList.add('dragover');
    }, false);
});

['dragleave', 'drop'].forEach(eventName => {
    dropZone.addEventListener(eventName, () => {
        dropZone.classList.remove('dragover');
    }, false);
});

dropZone.addEventListener('drop', (e) => {
    const dt = e.dataTransfer;
    const files = dt.files;
    handleFiles(files);
});

fileInput.addEventListener('change', function() {
    handleFiles(this.files);
});

function handleFiles(files) {
    if (files.length === 0) return;
    
    const file = files[0];
    if (!file.type.match('image.*')) {
        alert('Please upload an image file (JPG, PNG, WEBP)');
        return;
    }
    
    uploadImage(file);
}

function uploadImage(file) {
    // UI state change
    uploadSection.style.display = 'none';
    loader.style.display = 'flex';
    resultsArea.style.display = 'none';
    
    const formData = new FormData();
    formData.append('image', file);
    
    // Animate processing text to make it look like a real cloud function cold start
    const processingTexts = [
        "Uploading to Storage...",
        "Triggering Event...",
        "Spinning up Cloud Function...",
        "Resizing & Compressing...",
        "Applying Watermark...",
        "Saving to Destination..."
    ];
    let textIdx = 0;
    const textEl = loader.querySelector('p');
    
    const textInterval = setInterval(() => {
        if(textIdx < processingTexts.length) {
            textEl.innerText = processingTexts[textIdx];
            textIdx++;
        }
    }, 600);
    
    fetch('/upload', {
        method: 'POST',
        body: formData
    })
    .then(response => {
        if (!response.ok) throw new Error('Upload failed');
        return response.json();
    })
    .then(data => {
        clearInterval(textInterval);
        setTimeout(() => showResults(data), 500); // slight delay for effect
    })
    .catch(error => {
        clearInterval(textInterval);
        alert(error.message);
        resetUI();
    });
}

function showResults(data) {
    loader.style.display = 'none';
    resultsArea.style.display = 'block';
    
    // Update images
    document.getElementById('originalImg').src = data.original_url;
    document.getElementById('processedImg').src = data.processed_url;
    
    // Update Download Link
    document.getElementById('downloadBtn').href = data.processed_url;
    
    // Update stats with counter animation
    animateValue("oldSize", 0, data.stats.original_size_kb, 1000, " KB");
    animateValue("newSize", 0, data.stats.new_size_kb, 1000, " KB");
    animateValue("reduction", 0, data.stats.reduction_pct, 1000, "%");
}

function resetUI() {
    uploadSection.style.display = 'block';
    loader.style.display = 'none';
    resultsArea.style.display = 'none';
    fileInput.value = '';
}

function animateValue(id, start, end, duration, suffix) {
    const obj = document.getElementById(id);
    let startTimestamp = null;
    const step = (timestamp) => {
        if (!startTimestamp) startTimestamp = timestamp;
        const progress = Math.min((timestamp - startTimestamp) / duration, 1);
        const current = (progress * (end - start) + start).toFixed(2);
        obj.innerHTML = current + suffix;
        if (progress < 1) {
            window.requestAnimationFrame(step);
        }
    };
    window.requestAnimationFrame(step);
}
