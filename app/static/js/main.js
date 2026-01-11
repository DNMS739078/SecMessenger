// Main JavaScript file for s3cMessenger

// Document Ready Function
document.addEventListener('DOMContentLoaded', function() {
    // Initialize all components
    initSidebar();
    initDropdowns();
    initForms();
    initTables();
    initTooltips();
    initModals();
    initEmailCompose();
});

// Initialize Sidebar Function
function initSidebar() {
    // Get elements
    const menuToggle = document.querySelector('.menu-toggle');
    const sidebar = document.querySelector('.sidebar');
    const mainContent = document.querySelector('.main-content');
    const header = document.querySelector('.header');
    
    // Check if elements exist
    if (!menuToggle || !sidebar || !mainContent || !header) {
        return;
    }
    
    // Add click event listener to menu toggle
    menuToggle.addEventListener('click', function() {
        // Toggle sidebar
        sidebar.classList.toggle('collapsed');
        
        // Toggle main content
        mainContent.classList.toggle('expanded');
        
        // Toggle header
        header.classList.toggle('expanded');
        
        // Save sidebar state to localStorage
        const isCollapsed = sidebar.classList.contains('collapsed');
        localStorage.setItem('sidebarCollapsed', isCollapsed);
    });
    
    // Load sidebar state from localStorage
    const isCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';
    if (isCollapsed) {
        sidebar.classList.add('collapsed');
        mainContent.classList.add('expanded');
        header.classList.add('expanded');
    }
    
    // Initialize sub-menus
    const subMenuToggles = document.querySelectorAll('.sidebar-menu a[data-toggle="sub-menu"]');
    subMenuToggles.forEach(function(toggle) {
        toggle.addEventListener('click', function(e) {
            e.preventDefault();
            const subMenu = this.nextElementSibling;
            if (subMenu && subMenu.classList.contains('sub-menu')) {
                subMenu.classList.toggle('show');
                this.classList.toggle('active');
            }
        });
    });
}

// Initialize Dropdowns Function
function initDropdowns() {
    // Use Bootstrap 5's native dropdown functionality if available
    if (typeof bootstrap !== 'undefined' && bootstrap.Dropdown) {
        // Initialize all dropdowns with Bootstrap 5
        const dropdownToggles = document.querySelectorAll('[data-bs-toggle="dropdown"]');
        dropdownToggles.forEach(function(toggle) {
            new bootstrap.Dropdown(toggle);
        });
    } else {
        // Fallback to custom implementation if Bootstrap is not available
        const dropdownToggles = document.querySelectorAll('.dropdown-toggle');
        
        dropdownToggles.forEach(function(toggle) {
            toggle.addEventListener('click', function(e) {
                e.preventDefault();
                // Find the dropdown menu in the same parent container
                const dropdown = this.closest('.dropdown').querySelector('.dropdown-menu');
                if (dropdown) {
                    dropdown.classList.toggle('show');
                }
            });
        });
        
        // Close dropdowns when clicking outside
        document.addEventListener('click', function(e) {
            const dropdowns = document.querySelectorAll('.dropdown-menu.show');
            dropdowns.forEach(function(dropdown) {
                if (!dropdown.contains(e.target) && !e.target.closest('.dropdown-toggle')) {
                    dropdown.classList.remove('show');
                }
            });
        });
    }
}

// Initialize Forms Function
function initForms() {
    const forms = document.querySelectorAll('form');
    
    forms.forEach(function(form) {
        // Add submit event listener to all forms
        form.addEventListener('submit', function(e) {
            // Prevent default form submission for AJAX forms
            if (form.hasAttribute('data-ajax')) {
                e.preventDefault();
                handleAjaxFormSubmit(form);
            }
            
            // Validate form if validation is enabled
            if (form.hasAttribute('data-validate')) {
                if (!validateForm(form)) {
                    e.preventDefault();
                }
            }
        });
        
        // Add input event listeners for real-time validation
        const inputs = form.querySelectorAll('input, textarea, select');
        inputs.forEach(function(input) {
            input.addEventListener('input', function() {
                validateField(input);
            });
        });
    });
}

// Validate Form Function
function validateForm(form) {
    let isValid = true;
    const inputs = form.querySelectorAll('input[required], textarea[required], select[required]');
    
    inputs.forEach(function(input) {
        if (!validateField(input)) {
            isValid = false;
        }
    });
    
    return isValid;
}

// Validate Field Function
function validateField(input) {
    const value = input.value.trim();
    const isValid = !!value;
    
    // Remove existing error messages
    const errorElement = input.parentElement.querySelector('.error-message');
    if (errorElement) {
        errorElement.remove();
    }
    
    // Remove invalid class
    input.classList.remove('is-invalid');
    
    if (!isValid) {
        // Add invalid class
        input.classList.add('is-invalid');
        
        // Create error message
        const errorMessage = document.createElement('div');
        errorMessage.className = 'error-message text-danger mt-1';
        errorMessage.textContent = `${input.placeholder || 'This field'} is required.`;
        input.parentElement.appendChild(errorMessage);
    }
    
    return isValid;
}

// Handle AJAX Form Submission
function handleAjaxFormSubmit(form) {
    const url = form.action;
    const method = form.method || 'POST';
    const data = new FormData(form);
    
    // Show loading spinner
    const submitButton = form.querySelector('button[type="submit"]');
    const originalText = submitButton.textContent;
    submitButton.disabled = true;
    submitButton.innerHTML = '<span class="loading-spinner"></span> Processing...';
    
    // Send AJAX request
    fetch(url, {
        method: method,
        body: data,
        credentials: 'same-origin'
    })
    .then(response => response.json())
    .then(data => {
        // Handle response
        if (data.success) {
            // Show success message
            showAlert('success', data.message || 'Operation completed successfully.');
            
            // Reset form if needed
            if (form.hasAttribute('data-reset')) {
                form.reset();
            }
            
            // Reload page if needed
            if (data.reload) {
                window.location.reload();
            }
            
            // Redirect if needed
            if (data.redirect) {
                window.location.href = data.redirect;
            }
        } else {
            // Show error message
            showAlert('danger', data.message || 'Operation failed. Please try again.');
        }
    })
    .catch(error => {
        // Show error message
        showAlert('danger', 'An error occurred. Please try again.');
        console.error('AJAX Error:', error);
    })
    .finally(() => {
        // Hide loading spinner
        submitButton.disabled = false;
        submitButton.textContent = originalText;
    });
}

// Initialize Tables Function
function initTables() {
    const tables = document.querySelectorAll('.table');
    
    tables.forEach(function(table) {
        // Add responsive class if needed
        if (!table.parentElement.classList.contains('table-responsive')) {
            const wrapper = document.createElement('div');
            wrapper.className = 'table-responsive';
            table.parentElement.insertBefore(wrapper, table);
            wrapper.appendChild(table);
        }
        
        // Initialize table checkboxes
        const checkboxes = table.querySelectorAll('input[type="checkbox"]');
        checkboxes.forEach(function(checkbox) {
            checkbox.addEventListener('change', function() {
                updateTableSelection(table);
            });
        });
        
        // Initialize select all checkbox
        const selectAllCheckbox = table.querySelector('thead input[type="checkbox"]');
        if (selectAllCheckbox) {
            selectAllCheckbox.addEventListener('change', function() {
                const isChecked = this.checked;
                const tbodyCheckboxes = table.querySelectorAll('tbody input[type="checkbox"]');
                tbodyCheckboxes.forEach(function(checkbox) {
                    checkbox.checked = isChecked;
                });
                updateTableSelection(table);
            });
        }
    });
}

// Update Table Selection Function
function updateTableSelection(table) {
    const checkboxes = table.querySelectorAll('tbody input[type="checkbox"]');
    const checkedCheckboxes = table.querySelectorAll('tbody input[type="checkbox"]:checked');
    const selectAllCheckbox = table.querySelector('thead input[type="checkbox"]');
    
    // Update select all checkbox state
    if (selectAllCheckbox) {
        selectAllCheckbox.checked = checkboxes.length > 0 && checkboxes.length === checkedCheckboxes.length;
        selectAllCheckbox.indeterminate = checkedCheckboxes.length > 0 && checkedCheckboxes.length < checkboxes.length;
    }
    
    // Enable/disable bulk actions
    const bulkActions = document.querySelectorAll('.bulk-action');
    bulkActions.forEach(function(action) {
        action.disabled = checkedCheckboxes.length === 0;
    });
}

// Initialize Tooltips Function
function initTooltips() {
    // Check if Bootstrap Tooltip is available
    if (typeof bootstrap !== 'undefined' && bootstrap.Tooltip) {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.forEach(function(tooltipTriggerEl) {
            new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }
}

// Initialize Modals Function
function initModals() {
    // Check if Bootstrap Modal is available
    if (typeof bootstrap !== 'undefined' && bootstrap.Modal) {
        // Modal event listeners can be added here
    }
}

// Initialize Email Compose Function
function initEmailCompose() {
    const composeForm = document.querySelector('.compose-form');
    if (!composeForm) {
        return;
    }
    
    // Initialize summernote if available (for rich text editing)
    if (typeof $ !== 'undefined' && $.fn.summernote) {
        $('#email-body').summernote({
            height: 300,
            toolbar: [
                ['style', ['style']],
                ['font', ['bold', 'italic', 'underline', 'clear']],
                ['fontname', ['fontname']],
                ['color', ['color']],
                ['para', ['ul', 'ol', 'paragraph']],
                ['height', ['height']],
                ['table', ['table']],
                ['insert', ['link', 'picture', 'video']],
                ['view', ['fullscreen', 'codeview', 'help']]
            ]
        });
    }
    
    // Initialize attachment upload
    const attachmentInput = document.querySelector('#attachments');
    if (attachmentInput) {
        attachmentInput.addEventListener('change', function() {
            const files = this.files;
            const attachmentList = document.querySelector('#attachment-list');
            
            // Clear existing attachments
            attachmentList.innerHTML = '';
            
            // Add new attachments
            for (let i = 0; i < files.length; i++) {
                const file = files[i];
                const li = document.createElement('li');
                li.className = 'list-group-item d-flex justify-content-between align-items-center';
                li.innerHTML = `
                    <span>
                        <i class="fas fa-paperclip mr-2"></i>
                        ${file.name}
                    </span>
                    <span class="badge badge-primary">${formatFileSize(file.size)}</span>
                `;
                attachmentList.appendChild(li);
            }
        });
    }
}

// Format File Size Function
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// Show Alert Function
function showAlert(type, message) {
    // Create alert element
    const alert = document.createElement('div');
    alert.className = `alert alert-${type} alert-dismissible fade show position-fixed top-0 right-0 m-4 z-index-1050`;
    alert.innerHTML = `
        ${message}
        <button type="button" class="close" data-dismiss="alert" aria-label="Close">
            <span aria-hidden="true">&times;</span>
        </button>
    `;
    
    // Append to body
    document.body.appendChild(alert);
    
    // Auto-remove after 5 seconds
    setTimeout(function() {
        alert.remove();
    }, 5000);
    
    // Add click event listener to close button
    const closeButton = alert.querySelector('.close');
    closeButton.addEventListener('click', function() {
        alert.remove();
    });
}

// Initialize Date Pickers Function
function initDatePickers() {
    // Check if Bootstrap Datepicker is available
    if (typeof $ !== 'undefined' && $.fn.datepicker) {
        $('.datepicker').datepicker({
            format: 'yyyy-mm-dd',
            autoclose: true,
            todayHighlight: true
        });
    }
}

// Initialize Time Pickers Function
function initTimePickers() {
    // Check if Bootstrap Timepicker is available
    if (typeof $ !== 'undefined' && $.fn.timepicker) {
        $('.timepicker').timepicker({
            format: 'HH:mm',
            autoclose: true,
            showMeridian: false
        });
    }
}

// Initialize DataTables Function
function initDataTables() {
    // Check if DataTables is available
    if (typeof $ !== 'undefined' && $.fn.DataTable) {
        $('.data-table').DataTable({
            responsive: true,
            autoWidth: false,
            pageLength: 10,
            lengthChange: true,
            searching: true,
            ordering: true,
            info: true,
            paging: true
        });
    }
}

// Toggle Class Function
function toggleClass(element, className) {
    if (element) {
        element.classList.toggle(className);
    }
}

// Add Class Function
function addClass(element, className) {
    if (element) {
        element.classList.add(className);
    }
}

// Remove Class Function
function removeClass(element, className) {
    if (element) {
        element.classList.remove(className);
    }
}

// Check if Element Has Class
function hasClass(element, className) {
    return element && element.classList.contains(className);
}

// Get URL Parameter
function getUrlParameter(name) {
    const urlParams = new URLSearchParams(window.location.search);
    return urlParams.get(name);
}

// Set URL Parameter
function setUrlParameter(name, value) {
    const url = new URL(window.location.href);
    url.searchParams.set(name, value);
    window.history.pushState({path: url.href}, '', url.href);
}

// Remove URL Parameter
function removeUrlParameter(name) {
    const url = new URL(window.location.href);
    url.searchParams.delete(name);
    window.history.pushState({path: url.href}, '', url.href);
}

// Smooth Scroll Function
function smoothScroll(target) {
    const element = document.querySelector(target);
    if (element) {
        element.scrollIntoView({ behavior: 'smooth' });
    }
}

// Debounce Function
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Throttle Function
function throttle(func, limit) {
    let inThrottle;
    return function() {
        const args = arguments;
        const context = this;
        if (!inThrottle) {
            func.apply(context, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

// Copy to Clipboard Function
function copyToClipboard(text) {
    // Use navigator.clipboard if available
    if (navigator.clipboard && window.isSecureContext) {
        return navigator.clipboard.writeText(text);
    } else {
        // Fallback to document.execCommand
        const textArea = document.createElement('textarea');
        textArea.value = text;
        textArea.style.position = 'fixed';
        textArea.style.left = '-999999px';
        textArea.style.top = '-999999px';
        document.body.appendChild(textArea);
        textArea.focus();
        textArea.select();
        
        try {
            document.execCommand('copy');
            return Promise.resolve(true);
        } catch (error) {
            return Promise.reject(error);
        } finally {
            document.body.removeChild(textArea);
        }
    }
}

// Generate Random String Function
function generateRandomString(length = 16) {
    const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
    let result = '';
    for (let i = 0; i < length; i++) {
        result += chars.charAt(Math.floor(Math.random() * chars.length));
    }
    return result;
}

// Format Date Function
function formatDate(date, format = 'YYYY-MM-DD HH:mm:ss') {
    const d = new Date(date);
    
    const year = d.getFullYear();
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    const hours = String(d.getHours()).padStart(2, '0');
    const minutes = String(d.getMinutes()).padStart(2, '0');
    const seconds = String(d.getSeconds()).padStart(2, '0');
    
    return format
        .replace('YYYY', year)
        .replace('MM', month)
        .replace('DD', day)
        .replace('HH', hours)
        .replace('mm', minutes)
        .replace('ss', seconds);
}

// Show Loading Overlay
function showLoadingOverlay(element) {
    const overlay = document.createElement('div');
    overlay.className = 'loading-overlay';
    overlay.innerHTML = '<div class="loading-spinner"></div>';
    
    if (element) {
        element.style.position = 'relative';
        element.appendChild(overlay);
    } else {
        overlay.className += ' fixed top-0 left-0 w-100 h-100 d-flex align-items-center justify-content-center bg-dark bg-opacity-50 z-index-1050';
        document.body.appendChild(overlay);
    }
    
    return overlay;
}

// Hide Loading Overlay
function hideLoadingOverlay(overlay) {
    if (overlay && overlay.parentNode) {
        overlay.parentNode.removeChild(overlay);
    }
}

// Initialize Custom Components
function initCustomComponents() {
    // Initialize any custom components here
}

// Export functions for global use
window.smtp = {
    initSidebar,
    initDropdowns,
    initForms,
    initTables,
    initTooltips,
    initModals,
    initEmailCompose,
    initDatePickers,
    initTimePickers,
    initDataTables,
    initCustomComponents,
    validateForm,
    validateField,
    handleAjaxFormSubmit,
    showAlert,
    toggleClass,
    addClass,
    removeClass,
    hasClass,
    getUrlParameter,
    setUrlParameter,
    removeUrlParameter,
    smoothScroll,
    debounce,
    throttle,
    copyToClipboard,
    generateRandomString,
    formatDate,
    showLoadingOverlay,
    hideLoadingOverlay
};