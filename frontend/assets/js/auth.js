// Authentication management for AIPPro Interview System

class AuthManager {
    constructor() {
        this.currentUser = null;
        this.isLoggedIn = false;
        this.loadUserFromStorage();
    }

    // Local storage helpers
    saveUserToStorage(userData) {
        localStorage.setItem('aippro_user', JSON.stringify(userData));
        localStorage.setItem('aippro_logged_in', 'true');
    }

    loadUserFromStorage() {
        const userData = localStorage.getItem('aippro_user');
        const isLoggedIn = localStorage.getItem('aippro_logged_in') === 'true';
        
        if (userData && isLoggedIn) {
            this.currentUser = JSON.parse(userData);
            this.isLoggedIn = true;
            this.updateUIForLoggedInUser();
        } else {
            this.updateUIForLoggedOutUser();
        }
    }

    clearUserFromStorage() {
        localStorage.removeItem('aippro_user');
        localStorage.removeItem('aippro_logged_in');
    }

    // UI update methods
    updateUIForLoggedInUser() {
        const loginBtn = document.getElementById('login-btn');
        const userMenu = document.getElementById('user-menu');
        const userName = document.getElementById('user-name');
        const userInfoName = document.getElementById('user-info-name');
        const userInfoEmail = document.getElementById('user-info-email');

        if (loginBtn) loginBtn.style.display = 'none';
        if (userMenu) userMenu.style.display = 'block';
        
        if (this.currentUser) {
            if (userName) userName.textContent = this.currentUser.full_name || 'User';
            if (userInfoName) userInfoName.textContent = this.currentUser.full_name || 'User';
            if (userInfoEmail) userInfoEmail.textContent = this.currentUser.email || '';
        }
    }

    updateUIForLoggedOutUser() {
        const loginBtn = document.getElementById('login-btn');
        const userMenu = document.getElementById('user-menu');

        if (loginBtn) loginBtn.style.display = 'block';
        if (userMenu) userMenu.style.display = 'none';
    }

    // Authentication methods
    async login(email, password) {
        try {
            showAuthLoading(true);
            
            const response = await api.login(email, password);
            
            if (response.success && response.user) {
                this.currentUser = response.user;
                this.isLoggedIn = true;
                this.saveUserToStorage(response.user);
                this.updateUIForLoggedInUser();
                
                showToast('Login successful!', 'success');
                closeAuthModal();
                return { success: true, user: response.user };
            } else {
                showToast(response.message || 'Login failed', 'error');
                return { success: false, message: response.message };
            }
        } catch (error) {
            console.error('Login error:', error);
            showToast('Login failed. Please try again.', 'error');
            return { success: false, message: error.message };
        } finally {
            showAuthLoading(false);
        }
    }

    async signup(fullName, email, password) {
        try {
            showAuthLoading(true);
            
            const response = await api.signup(fullName, email, password);
            
            if (response.success && response.user) {
                this.currentUser = response.user;
                this.isLoggedIn = true;
                this.saveUserToStorage(response.user);
                this.updateUIForLoggedInUser();
                
                showToast('Account created successfully!', 'success');
                closeAuthModal();
                return { success: true, user: response.user };
            } else {
                showToast(response.message || 'Signup failed', 'error');
                return { success: false, message: response.message };
            }
        } catch (error) {
            console.error('Signup error:', error);
            showToast('Signup failed. Please try again.', 'error');
            return { success: false, message: error.message };
        } finally {
            showAuthLoading(false);
        }
    }

    logout() {
        this.currentUser = null;
        this.isLoggedIn = false;
        this.clearUserFromStorage();
        this.updateUIForLoggedOutUser();
        
        // Close user menu if open
        const userMenuDropdown = document.getElementById('user-menu-dropdown');
        if (userMenuDropdown) {
            userMenuDropdown.classList.remove('show');
        }
        
        showToast('Logged out successfully', 'info');
    }

    async checkEmailAvailability(email) {
        try {
            const response = await api.checkEmailAvailability(email);
            return response;
        } catch (error) {
            console.error('Email check error:', error);
            return { available: false, message: 'Unable to check email availability' };
        }
    }

    // Getters
    getCurrentUser() {
        return this.currentUser;
    }

    getIsLoggedIn() {
        return this.isLoggedIn;
    }
}

// Create global auth manager instance
const authManager = new AuthManager();

// Modal management functions
function showAuthModal(tab = 'login') {
    const modal = document.getElementById('auth-modal');
    if (modal) {
        modal.classList.add('show');
        showAuthTab(tab);
    }
}

function closeAuthModal() {
    const modal = document.getElementById('auth-modal');
    if (modal) {
        modal.classList.remove('show');
        clearAuthForms();
        
        // Ensure main page content is visible after closing auth modal
        if (typeof window.showPage === 'function') {
            window.showPage('home');
        }
    }
}

function showAuthTab(tab) {
    // Update tab buttons
    const loginTab = document.getElementById('login-tab');
    const signupTab = document.getElementById('signup-tab');
    
    if (loginTab && signupTab) {
        loginTab.classList.toggle('active', tab === 'login');
        signupTab.classList.toggle('active', tab === 'signup');
    }
    
    // Update form visibility
    const loginForm = document.getElementById('login-form');
    const signupForm = document.getElementById('signup-form');
    
    if (loginForm && signupForm) {
        loginForm.classList.toggle('active', tab === 'login');
        signupForm.classList.toggle('active', tab === 'signup');
    }
}

function showAuthLoading(show) {
    const loadingDiv = document.getElementById('auth-loading');
    const loginForm = document.getElementById('login-form');
    const signupForm = document.getElementById('signup-form');
    
    if (loadingDiv) {
        loadingDiv.style.display = show ? 'block' : 'none';
    }
    
    if (loginForm && signupForm) {
        loginForm.style.display = show ? 'none' : (loginForm.classList.contains('active') ? 'block' : 'none');
        signupForm.style.display = show ? 'none' : (signupForm.classList.contains('active') ? 'block' : 'none');
    }
}

function clearAuthForms() {
    const loginForm = document.getElementById('login-form-element');
    const signupForm = document.getElementById('signup-form-element');
    
    if (loginForm) loginForm.reset();
    if (signupForm) signupForm.reset();
    
    // Clear email check status
    const emailCheckStatus = document.getElementById('email-check-status');
    if (emailCheckStatus) {
        emailCheckStatus.textContent = '';
        emailCheckStatus.className = 'form-help';
    }
}

// User menu functions
function toggleUserMenu() {
    const userMenuDropdown = document.getElementById('user-menu-dropdown');
    if (userMenuDropdown) {
        userMenuDropdown.classList.toggle('show');
    }
}

function logout() {
    authManager.logout();
}

// Email availability check with debounce
let emailCheckTimeout;
function checkEmailAvailability(email) {
    clearTimeout(emailCheckTimeout);
    
    const statusDiv = document.getElementById('email-check-status');
    if (!statusDiv) return;
    
    if (!email || email.length < 3) {
        statusDiv.textContent = '';
        statusDiv.className = 'form-help';
        return;
    }
    
    statusDiv.textContent = 'Checking...';
    statusDiv.className = 'form-help';
    
    emailCheckTimeout = setTimeout(async () => {
        const result = await authManager.checkEmailAvailability(email);
        
        if (result.available) {
            statusDiv.textContent = '✓ Email available';
            statusDiv.className = 'form-help success';
        } else {
            statusDiv.textContent = '✗ ' + result.message;
            statusDiv.className = 'form-help error';
        }
    }, 500);
}

// Event listeners
document.addEventListener('DOMContentLoaded', function() {
    // Login form submission
    const loginForm = document.getElementById('login-form-element');
    if (loginForm) {
        loginForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const formData = new FormData(loginForm);
            const email = formData.get('email');
            const password = formData.get('password');
            
            if (!email || !password) {
                showToast('Please fill in all fields', 'error');
                return;
            }
            
            await authManager.login(email, password);
        });
    }
    
    // Signup form submission
    const signupForm = document.getElementById('signup-form-element');
    if (signupForm) {
        signupForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const formData = new FormData(signupForm);
            const fullName = formData.get('full_name');
            const email = formData.get('email');
            const password = formData.get('password');
            
            if (!fullName || !email || !password) {
                showToast('Please fill in all fields', 'error');
                return;
            }
            
            if (fullName.length < 2) {
                showToast('Full name must be at least 2 characters', 'error');
                return;
            }
            
            if (password.length < 8) {
                showToast('Password must be at least 8 characters', 'error');
                return;
            }
            
            await authManager.signup(fullName, email, password);
        });
        
        // Email availability check
        const emailInput = document.getElementById('signup-email');
        if (emailInput) {
            emailInput.addEventListener('input', function(e) {
                checkEmailAvailability(e.target.value);
            });
        }
    }
    
    // Close modal when clicking outside
    const authModal = document.getElementById('auth-modal');
    if (authModal) {
        authModal.addEventListener('click', function(e) {
            if (e.target === authModal) {
                closeAuthModal();
            }
        });
    }
    
    // Close user menu when clicking outside
    document.addEventListener('click', function(e) {
        const userMenu = document.getElementById('user-menu');
        const userMenuDropdown = document.getElementById('user-menu-dropdown');
        
        if (userMenuDropdown && !userMenu.contains(e.target)) {
            userMenuDropdown.classList.remove('show');
        }
    });
});

// Toast helper function
function showToast(message, type = 'info') {
    if (typeof ToastManager !== 'undefined') {
        ToastManager.show(message, type);
    } else {
        console.log(`Toast: ${message} (${type})`);
    }
}

// Make functions globally available
window.showAuthModal = showAuthModal;
window.closeAuthModal = closeAuthModal;
window.showAuthTab = showAuthTab;
window.toggleUserMenu = toggleUserMenu;
window.logout = logout;
window.authManager = authManager;
window.showToast = showToast;