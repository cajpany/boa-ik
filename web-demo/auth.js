// Simple Authentication for Demo
class DemoAuth {
    constructor() {
        this.isAuthenticated = this.checkAuth();
        this.setupAuth();
    }
    
    checkAuth() {
        // Check if already authenticated in this session
        return sessionStorage.getItem('demo_auth') === 'authenticated';
    }
    
    setupAuth() {
        if (!this.isAuthenticated && DEMO_CONFIG.REQUIRE_AUTH) {
            this.showAuthModal();
        }
    }
    
    showAuthModal() {
        const modal = document.createElement('div');
        modal.className = 'fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50';
        modal.innerHTML = `
            <div class="bg-white p-8 rounded-lg shadow-xl max-w-md w-full mx-4">
                <div class="text-center mb-6">
                    <i class="fas fa-lock text-4xl text-blue-600 mb-4"></i>
                    <h2 class="text-2xl font-bold text-gray-900">Demo Access</h2>
                    <p class="text-gray-600 mt-2">Enter the demo passcode to continue</p>
                </div>
                
                <div class="space-y-4">
                    <input 
                        type="password" 
                        id="authPassword" 
                        placeholder="Demo passcode"
                        class="w-full p-3 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                        onkeypress="if(event.key==='Enter') demoAuth.authenticate()"
                    >
                    <button 
                        onclick="demoAuth.authenticate()"
                        class="w-full bg-blue-600 text-white py-3 px-4 rounded-lg hover:bg-blue-700 transition"
                    >
                        <i class="fas fa-unlock mr-2"></i>Access Demo
                    </button>
                </div>
                
                <div class="mt-6 text-center">
                    <p class="text-sm text-gray-500">
                        <i class="fas fa-info-circle mr-1"></i>
                        For hackathon judges and stakeholders
                    </p>
                </div>
            </div>
        `;
        
        document.body.appendChild(modal);
        document.getElementById('authPassword').focus();
    }
    
    authenticate() {
        const password = document.getElementById('authPassword').value;
        const validPasswords = [
            'hackathon2024',
            'gke10',
            'bankofanthos',
            'demo123'
        ];
        
        if (validPasswords.includes(password.toLowerCase())) {
            sessionStorage.setItem('demo_auth', 'authenticated');
            this.isAuthenticated = true;
            document.querySelector('.fixed.inset-0').remove();
            
            // Show success message
            this.showNotification('Access granted! Welcome to the AI demo.', 'success');
        } else {
            this.showNotification('Invalid passcode. Try: hackathon2024', 'error');
            document.getElementById('authPassword').value = '';
            document.getElementById('authPassword').focus();
        }
    }
    
    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `fixed top-4 right-4 p-4 rounded-lg shadow-lg z-50 ${
            type === 'success' ? 'bg-green-500 text-white' : 
            type === 'error' ? 'bg-red-500 text-white' : 
            'bg-blue-500 text-white'
        }`;
        notification.innerHTML = `
            <div class="flex items-center space-x-2">
                <i class="fas ${
                    type === 'success' ? 'fa-check-circle' : 
                    type === 'error' ? 'fa-exclamation-circle' : 
                    'fa-info-circle'
                }"></i>
                <span>${message}</span>
            </div>
        `;
        
        document.body.appendChild(notification);
        setTimeout(() => notification.remove(), 5000);
    }
    
    requireAuth(callback) {
        if (this.isAuthenticated || !DEMO_CONFIG.REQUIRE_AUTH) {
            callback();
        } else {
            this.showNotification('Please authenticate first', 'error');
        }
    }
}

// Initialize auth if required
let demoAuth;
document.addEventListener('DOMContentLoaded', function() {
    demoAuth = new DemoAuth();
});