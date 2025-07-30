// UI Components and Utilities for AIPPro Interview System

// Global state management
const AppState = {
    currentPage: 'home',
    currentSession: null,
    currentQuestion: 1,
    totalQuestions: 0,
    interviewStarted: false,
    recordingState: 'idle', // idle, recording, processing
    mediaRecorder: null,
    recordingTimer: null,
    recordingStartTime: null,
    audioChunks: [],
    sessionsData: [],
    currentOffset: 0,
    totalSessions: 0,
    // Follow-up question state
    hasFollowUp: false,
    followUpQuestion: null,
    isFollowUpMode: false,
    currentFollowUpNumber: 0, // Track consecutive follow-ups for current question
};

// Loading overlay utility
class LoadingOverlay {
    static show(message = 'Loading...') {
        const overlay = document.getElementById('loading-overlay');
        const messageElement = overlay.querySelector('p');
        messageElement.textContent = message;
        overlay.classList.add('show');
    }

    static updateMessage(message) {
        const overlay = document.getElementById('loading-overlay');
        const messageElement = overlay.querySelector('p');
        if (messageElement) {
            messageElement.textContent = message;
        }
    }

    static hide() {
        const overlay = document.getElementById('loading-overlay');
        overlay.classList.remove('show');
    }
}

// Toast notification system
class ToastManager {
    static show(message, type = 'info', duration = 5000) {
        const container = document.getElementById('toast-container');
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        
        const icon = this.getIcon(type);
        toast.innerHTML = `
            <i class="fas ${icon}"></i>
            <span>${message}</span>
            <button class="toast-close" onclick="this.parentElement.remove()">
                <i class="fas fa-times"></i>
            </button>
        `;
        
        container.appendChild(toast);
        
        // Auto-remove after duration
        setTimeout(() => {
            if (toast.parentElement) {
                toast.remove();
            }
        }, duration);
    }

    static getIcon(type) {
        const icons = {
            success: 'fa-check-circle',
            error: 'fa-exclamation-circle',
            warning: 'fa-exclamation-triangle',
            info: 'fa-info-circle'
        };
        return icons[type] || icons.info;
    }

    static success(message, duration = 5000) {
        this.show(message, 'success', duration);
    }

    static error(message, duration = 7000) {
        this.show(message, 'error', duration);
    }

    static warning(message, duration = 6000) {
        this.show(message, 'warning', duration);
    }

    static info(message, duration = 5000) {
        this.show(message, 'info', duration);
    }
}

// Modal management
class ModalManager {
    static show(modalId) {
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.classList.add('show');
            document.body.style.overflow = 'hidden';
        }
    }

    static hide(modalId) {
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.classList.remove('show');
            document.body.style.overflow = 'auto';
        }
    }

    static hideAll() {
        const modals = document.querySelectorAll('.modal');
        modals.forEach(modal => {
            modal.classList.remove('show');
        });
        document.body.style.overflow = 'auto';
    }
}

// Form validation utility
class FormValidator {
    static validateEmail(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    }

    static validateRequired(value) {
        return value && value.trim().length > 0;
    }

    static validateMinLength(value, minLength) {
        return value && value.length >= minLength;
    }

    static validateFileType(file, allowedTypes) {
        return allowedTypes.includes(file.type);
    }

    static validateFileSize(file, maxSizeInMB) {
        return file.size <= maxSizeInMB * 1024 * 1024;
    }

    static showFieldError(fieldId, message) {
        const field = document.getElementById(fieldId);
        if (field) {
            field.style.borderColor = '#dc3545';
            
            // Remove existing error message
            const existingError = field.parentElement.querySelector('.field-error');
            if (existingError) {
                existingError.remove();
            }
            
            // Add new error message
            const errorDiv = document.createElement('div');
            errorDiv.className = 'field-error';
            errorDiv.style.color = '#dc3545';
            errorDiv.style.fontSize = '0.875rem';
            errorDiv.style.marginTop = '0.25rem';
            errorDiv.textContent = message;
            field.parentElement.appendChild(errorDiv);
        }
    }

    static clearFieldError(fieldId) {
        const field = document.getElementById(fieldId);
        if (field) {
            field.style.borderColor = '#e9ecef';
            const errorDiv = field.parentElement.querySelector('.field-error');
            if (errorDiv) {
                errorDiv.remove();
            }
        }
    }

    static clearAllErrors(formId) {
        const form = document.getElementById(formId);
        if (form) {
            const errors = form.querySelectorAll('.field-error');
            errors.forEach(error => error.remove());
            
            const fields = form.querySelectorAll('input, textarea, select');
            fields.forEach(field => {
                field.style.borderColor = '#e9ecef';
            });
        }
    }
}

// Date and time utilities
class DateTimeUtils {
    static formatDate(date, options = {}) {
        const defaultOptions = {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        };
        return new Date(date).toLocaleDateString('en-US', { ...defaultOptions, ...options });
    }

    static formatDuration(seconds) {
        if (!seconds) return 'N/A';
        
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        const secs = seconds % 60;
        
        if (hours > 0) {
            return `${hours}h ${minutes}m ${secs}s`;
        } else if (minutes > 0) {
            return `${minutes}m ${secs}s`;
        } else {
            return `${secs}s`;
        }
    }

    static formatTimer(seconds) {
        const minutes = Math.floor(seconds / 60);
        const secs = seconds % 60;
        return `${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }

    static getRelativeTime(date) {
        const now = new Date();
        const diff = now - new Date(date);
        const seconds = Math.floor(diff / 1000);
        
        if (seconds < 60) return 'Just now';
        if (seconds < 3600) return `${Math.floor(seconds / 60)} minutes ago`;
        if (seconds < 86400) return `${Math.floor(seconds / 3600)} hours ago`;
        if (seconds < 2592000) return `${Math.floor(seconds / 86400)} days ago`;
        return this.formatDate(date);
    }
}

// Audio recording utility
class AudioRecorder {
    constructor() {
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.stream = null;
        this.isRecording = false;
    }

    async initialize() {
        try {
            this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            
            // Check for supported mime types
            const mimeType = this.getSupportedMimeType();
            
            this.mediaRecorder = new MediaRecorder(this.stream, { mimeType });
            this.mimeType = mimeType;
            
            this.mediaRecorder.ondataavailable = (event) => {
                this.audioChunks.push(event.data);
            };
            
            return true;
        } catch (error) {
            console.error('Error initializing audio recorder:', error);
            throw new Error('Failed to access microphone. Please check permissions.');
        }
    }
    
    getSupportedMimeType() {
        // Check for supported audio mime types in order of preference
        const types = [
            'audio/webm',
            'audio/webm;codecs=opus',
            'audio/mp4',
            'audio/mpeg',
            'audio/wav'
        ];
        
        for (const type of types) {
            if (MediaRecorder.isTypeSupported(type)) {
                console.log('Using audio format:', type);
                return type;
            }
        }
        
        // Default to webm if nothing else is supported
        return 'audio/webm';
    }

    start() {
        if (!this.mediaRecorder) {
            throw new Error('Audio recorder not initialized');
        }
        
        this.audioChunks = [];
        this.mediaRecorder.start();
        this.isRecording = true;
    }

    stop() {
        return new Promise((resolve) => {
            if (!this.mediaRecorder || !this.isRecording) {
                resolve(null);
                return;
            }
            
            this.mediaRecorder.onstop = () => {
                const audioBlob = new Blob(this.audioChunks, { type: this.mimeType });
                this.isRecording = false;
                resolve(audioBlob);
            };
            
            this.mediaRecorder.stop();
        });
    }

    cleanup() {
        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
        }
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.stream = null;
        this.isRecording = false;
    }
}

// File upload utility
class FileUploader {
    static createFileInput(accept, multiple = false) {
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = accept;
        input.multiple = multiple;
        input.style.display = 'none';
        return input;
    }

    static async readFileAsText(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = (e) => resolve(e.target.result);
            reader.onerror = (e) => reject(e);
            reader.readAsText(file);
        });
    }

    static async readFileAsArrayBuffer(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = (e) => resolve(e.target.result);
            reader.onerror = (e) => reject(e);
            reader.readAsArrayBuffer(file);
        });
    }

    static formatFileSize(bytes) {
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        if (bytes === 0) return '0 Bytes';
        const i = Math.floor(Math.log(bytes) / Math.log(1024));
        return Math.round(bytes / Math.pow(1024, i) * 100) / 100 + ' ' + sizes[i];
    }

    static getFileExtension(filename) {
        return filename.split('.').pop().toLowerCase();
    }

    static isValidFileType(file, allowedTypes) {
        const extension = this.getFileExtension(file.name);
        return allowedTypes.includes(extension);
    }
}

// Progress bar utility
class ProgressBar {
    constructor(containerId) {
        this.container = document.getElementById(containerId);
        this.progressBar = null;
        this.progressText = null;
        this.create();
    }

    create() {
        this.container.innerHTML = `
            <div class="progress-bar">
                <div class="progress-fill" style="width: 0%"></div>
            </div>
            <div class="progress-text">0%</div>
        `;
        
        this.progressBar = this.container.querySelector('.progress-fill');
        this.progressText = this.container.querySelector('.progress-text');
    }

    update(percentage, text = null) {
        if (this.progressBar) {
            this.progressBar.style.width = `${percentage}%`;
        }
        
        if (this.progressText) {
            this.progressText.textContent = text || `${percentage}%`;
        }
    }

    complete() {
        this.update(100, 'Complete!');
    }

    reset() {
        this.update(0);
    }
}

// Table utility
class TableRenderer {
    static createTable(data, columns, options = {}) {
        const table = document.createElement('table');
        table.className = 'table';
        
        // Create header
        const thead = document.createElement('thead');
        const headerRow = document.createElement('tr');
        
        columns.forEach(column => {
            const th = document.createElement('th');
            th.textContent = column.title;
            if (column.width) {
                th.style.width = column.width;
            }
            headerRow.appendChild(th);
        });
        
        thead.appendChild(headerRow);
        table.appendChild(thead);
        
        // Create body
        const tbody = document.createElement('tbody');
        
        data.forEach(row => {
            const tr = document.createElement('tr');
            
            columns.forEach(column => {
                const td = document.createElement('td');
                
                if (column.render) {
                    td.innerHTML = column.render(row[column.key], row);
                } else {
                    td.textContent = row[column.key] || '';
                }
                
                tr.appendChild(td);
            });
            
            tbody.appendChild(tr);
        });
        
        table.appendChild(tbody);
        return table;
    }

    static renderStatusBadge(status) {
        const statusClass = status.toLowerCase().replace('_', '-');
        return `<span class="status-badge ${statusClass}">${status}</span>`;
    }
}

// Chart utility (simple charts without external libraries)
class SimpleChart {
    static createDonutChart(data, containerId) {
        const container = document.getElementById(containerId);
        const total = data.reduce((sum, item) => sum + item.value, 0);
        
        let cumulativePercentage = 0;
        const segments = data.map(item => {
            const percentage = (item.value / total) * 100;
            const segment = {
                ...item,
                percentage,
                offset: cumulativePercentage
            };
            cumulativePercentage += percentage;
            return segment;
        });
        
        const svg = `
            <svg width="200" height="200" viewBox="0 0 200 200">
                <circle cx="100" cy="100" r="80" fill="none" stroke="#e9ecef" stroke-width="20"/>
                ${segments.map(segment => this.createSegment(segment)).join('')}
                <text x="100" y="100" text-anchor="middle" dy="0.35em" font-size="24" font-weight="bold" fill="#495057">
                    ${total}
                </text>
            </svg>
        `;
        
        container.innerHTML = svg;
    }

    static createSegment(segment) {
        const { percentage, offset, color } = segment;
        const angle = (percentage / 100) * 360;
        const offsetAngle = (offset / 100) * 360;
        
        if (percentage === 0) return '';
        
        const startAngle = (offsetAngle - 90) * (Math.PI / 180);
        const endAngle = (offsetAngle + angle - 90) * (Math.PI / 180);
        
        const largeArcFlag = angle > 180 ? 1 : 0;
        
        const x1 = 100 + 80 * Math.cos(startAngle);
        const y1 = 100 + 80 * Math.sin(startAngle);
        const x2 = 100 + 80 * Math.cos(endAngle);
        const y2 = 100 + 80 * Math.sin(endAngle);
        
        return `
            <path d="M 100 100 L ${x1} ${y1} A 80 80 0 ${largeArcFlag} 1 ${x2} ${y2} Z" 
                  fill="${color}" opacity="0.8"/>
        `;
    }
}

// Utility functions
const Utils = {
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },

    throttle(func, limit) {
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
    },

    generateId() {
        return Math.random().toString(36).substr(2, 9);
    },

    copyToClipboard(text) {
        navigator.clipboard.writeText(text).then(() => {
            ToastManager.success('Copied to clipboard!');
        }).catch(() => {
            ToastManager.error('Failed to copy to clipboard');
        });
    },

    downloadJSON(data, filename) {
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    },

    formatBytes(bytes, decimals = 2) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    },

    capitalizeFirst(raw) {
    // Coerce everything (including null/undefined) to a primitive string
    const str = raw == null
        ? ''
        : String(raw);

    if (str.length === 0) {
        return '';
    }

    return str.charAt(0).toUpperCase() + str.slice(1);
    },

    formatScore(score, maxScore = 10) {
        const percentage = (score / maxScore) * 100;
        return `${score}/${maxScore} (${percentage.toFixed(1)}%)`;
    },

    getScoreColor(score, maxScore = 10) {
        const percentage = (score / maxScore) * 100;
        if (percentage >= 80) return '#28a745';
        if (percentage >= 60) return '#ffc107';
        if (percentage >= 40) return '#fd7e14';
        return '#dc3545';
    }
};

// Export for module use
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        AppState,
        LoadingOverlay,
        ToastManager,
        ModalManager,
        FormValidator,
        DateTimeUtils,
        AudioRecorder,
        FileUploader,
        ProgressBar,
        TableRenderer,
        SimpleChart,
        Utils
    };
}