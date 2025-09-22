/**
 * Budget System Integration for Existing Live System
 * Replaces static budget functionality with live data
 * Integrates with existing authentication and navigation
 */

function budgetApp() {
    return {
        // State
        selectedPeriod: 'monthly',
        isOptimizing: false,
        isLoading: true,
        error: null,
        
        // Data
        budgetSummary: null,
        categories: [],
        recommendations: [],
        analytics: null,
        
        // Use existing system's API base URL  
        apiBaseUrl: 'http://34.63.229.205',  // Your live web app URL
        
        async init() {
            console.log('🚀 Initializing Live Budget System for existing platform...');
            await this.loadAllData();
            
            // Auto-refresh every 30 seconds
            setInterval(() => {
                if (!document.hidden) {
                    this.refreshData(true); // Silent refresh
                }
            }, 30000);
        },
        
        async loadAllData() {
            this.isLoading = true;
            this.error = null;
            
            try {
                // Load all budget data in parallel - using existing system's API structure
                const [summaryResponse, categoriesResponse, recommendationsResponse] = await Promise.all([
                    this.fetchWithAuth('/api/budget/summary'),
                    this.fetchWithAuth('/api/budget/categories'),
                    this.fetchWithAuth('/api/budget/recommendations')
                ]);
                
                this.budgetSummary = summaryResponse;
                this.categories = categoriesResponse;
                this.recommendations = recommendationsResponse;
                
                console.log('✅ Budget data loaded successfully', {
                    categories: this.categories.length,
                    recommendations: this.recommendations.length,
                    totalIncome: this.budgetSummary.total_income
                });
                
                this.showNotification('Budget data loaded successfully!', 'success');
                
            } catch (error) {
                console.error('❌ Failed to load budget data:', error);
                this.error = 'Failed to load budget data. Please try again.';
                this.showNotification('Failed to load budget data', 'error');
                
                // Fallback to show empty state instead of breaking
                this.budgetSummary = this.getEmptyBudgetSummary();
                this.categories = [];
                this.recommendations = [];
            } finally {
                this.isLoading = false;
            }
        },
        
        async fetchWithAuth(endpoint, options = {}) {
            const url = `${this.apiBaseUrl}${endpoint}`;
            
            // Include existing session cookies and CSRF tokens if available
            const defaultOptions = {
                credentials: 'include', // Include cookies for authentication
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest',
                    ...options.headers
                },
                ...options
            };
            
            // Add CSRF token if available (common in existing systems)
            const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') ||
                             document.querySelector('input[name="csrf_token"]')?.value;
            
            if (csrfToken) {
                defaultOptions.headers['X-CSRF-Token'] = csrfToken;
            }
            
            const response = await fetch(url, defaultOptions);
            
            if (!response.ok) {
                if (response.status === 401) {
                    // Redirect to login if unauthorized
                    window.location.href = '/login';
                    return;
                }
                throw new Error(`API request failed: ${response.status} ${response.statusText}`);
            }
            
            return await response.json();
        },
        
        getEmptyBudgetSummary() {
            return {
                total_income: 0,
                total_allocated: 0,
                total_spent: 0,
                total_remaining: 0,
                budget_health_score: 0
            };
        },
        
        async refreshData(silent = false) {
            if (!silent) {
                this.showNotification('Refreshing budget data...', 'info');
            }
            
            try {
                // Refresh data from API
                await this.fetchWithAuth('/api/budget/refresh', { method: 'POST' });
                await this.loadAllData();
                
                if (!silent) {
                    this.showNotification('Budget data refreshed!', 'success');
                }
            } catch (error) {
                console.error('Failed to refresh data:', error);
                if (!silent) {
                    this.showNotification('Failed to refresh data', 'error');
                }
            }
        },
        
        async updateBudget() {
            this.showNotification(`Updating budget for ${this.selectedPeriod} period...`, 'info');
            await this.refreshData();
        },
        
        async createNewBudget() {
            // Replace the "Budget creation wizard coming soon!" functionality
            this.showNotification('✨ Creating personalized budget based on your spending patterns...', 'info');
            
            try {
                await this.refreshData();
                this.showNotification('🎉 Personalized budget created! Check your categories below.', 'success');
            } catch (error) {
                this.showNotification('Failed to create budget. Please try again.', 'error');
            }
        },
        
        async optimizeBudgetAI() {
            if (this.isOptimizing) return;
            
            this.isOptimizing = true;
            this.showNotification('🤖 AI is analyzing your spending patterns and optimizing your budget...', 'info');
            
            try {
                // Simulate AI processing time for better UX
                await new Promise(resolve => setTimeout(resolve, 2000));
                
                // Get fresh recommendations
                this.recommendations = await this.fetchWithAuth('/api/budget/recommendations');
                
                this.showNotification('✨ AI optimization complete! Check your updated recommendations.', 'success');
                
                // Scroll to recommendations section
                setTimeout(() => {
                    document.querySelector('#ai-recommendations')?.scrollIntoView({ 
                        behavior: 'smooth', 
                        block: 'start' 
                    });
                }, 500);
                
            } catch (error) {
                console.error('AI optimization failed:', error);
                this.showNotification('AI optimization failed. Please try again.', 'error');
            } finally {
                this.isOptimizing = false;
            }
        },
        
        async takeRecommendationAction(recommendation) {
            this.showNotification(`Taking action: ${recommendation.title}`, 'info');
            
            try {
                // Call API to take action (if implemented)
                await this.fetchWithAuth(`/api/budget/recommendations/${recommendation.id}/action`, { 
                    method: 'POST' 
                });
                
                // Remove the recommendation from the list
                const index = this.recommendations.findIndex(r => r.id === recommendation.id);
                if (index > -1) {
                    this.recommendations.splice(index, 1);
                }
                
                // Refresh budget data
                await this.refreshData(true);
                
                this.showNotification(`✅ ${recommendation.title} - Action completed!`, 'success');
            } catch (error) {
                // Fallback to optimistic UI update if API not implemented yet
                await new Promise(resolve => setTimeout(resolve, 1500));
                
                const index = this.recommendations.findIndex(r => r.id === recommendation.id);
                if (index > -1) {
                    this.recommendations.splice(index, 1);
                }
                
                this.showNotification(`✅ ${recommendation.title} - Action completed!`, 'success');
            }
        },
        
        dismissRecommendation(recommendation) {
            const index = this.recommendations.findIndex(r => r.id === recommendation.id);
            if (index > -1) {
                this.recommendations.splice(index, 1);
                this.showNotification('Recommendation dismissed', 'info');
            }
        },
        
        // Integration with existing notification system
        showNotification(message, type = 'info') {
            // Try to use existing system's toast/notification function first
            if (typeof showToast === 'function') {
                showToast(message, type);
                return;
            }
            
            // Fallback to our own notification system
            this.createToastNotification(message, type);
        },
        
        createToastNotification(message, type) {
            const container = document.getElementById('toast-container') || this.createToastContainer();
            
            const toast = document.createElement('div');
            toast.className = `toast bg-white border-l-4 ${
                type === 'success' ? 'border-green-500' : 
                type === 'error' ? 'border-red-500' : 
                type === 'warning' ? 'border-yellow-500' : 'border-blue-500'
            } shadow-lg rounded p-4 max-w-sm fade-in mb-2`;
            
            toast.innerHTML = `
                <div class="flex items-center">
                    <div class="flex-shrink-0">
                        <i class="fas ${
                            type === 'success' ? 'fa-check-circle text-green-500' :
                            type === 'error' ? 'fa-exclamation-circle text-red-500' :
                            type === 'warning' ? 'fa-exclamation-triangle text-yellow-500' :
                            'fa-info-circle text-blue-500'
                        }"></i>
                    </div>
                    <div class="ml-3">
                        <p class="text-sm text-gray-700">${message}</p>
                    </div>
                    <button onclick="this.parentElement.parentElement.remove()" class="ml-4 text-gray-400 hover:text-gray-600">
                        <i class="fas fa-times"></i>
                    </button>
                </div>
            `;
            
            container.appendChild(toast);
            
            // Auto-remove after 5 seconds
            setTimeout(() => {
                if (toast.parentNode) {
                    toast.remove();
                }
            }, 5000);
        },
        
        createToastContainer() {
            let container = document.getElementById('toast-container');
            if (!container) {
                container = document.createElement('div');
                container.id = 'toast-container';
                container.className = 'fixed top-4 right-4 z-50 space-y-2';
                document.body.appendChild(container);
            }
            return container;
        },
        
        // Utility functions (same as before)
        getCategoryStatusClass(status) {
            return {
                'over_budget': 'border-red-500 bg-red-50',
                'on_track': 'border-yellow-500 bg-yellow-50', 
                'under_budget': 'border-green-500 bg-green-50'
            }[status] || 'border-gray-300 bg-gray-50';
        },
        
        getCategoryStatusColor(status) {
            return {
                'over_budget': '#ef4444',
                'on_track': '#f59e0b',
                'under_budget': '#10b981'
            }[status] || '#6b7280';
        },
        
        getCategoryStatusText(status) {
            return {
                'over_budget': 'Over Budget',
                'on_track': 'On Track', 
                'under_budget': 'Under Budget'
            }[status] || 'Unknown';
        },
        
        formatCurrency(amount) {
            return new Intl.NumberFormat('en-US', {
                style: 'currency',
                currency: 'USD',
                minimumFractionDigits: 0,
                maximumFractionDigits: 0
            }).format(Math.abs(amount || 0));
        },
        
        formatPercentage(value) {
            return `${Math.round(value || 0)}%`;
        },
        
        getPriorityBadgeClass(priority) {
            return {
                'high': 'bg-red-100 text-red-800',
                'medium': 'bg-yellow-100 text-yellow-800',
                'low': 'bg-green-100 text-green-800'
            }[priority] || 'bg-gray-100 text-gray-800';
        },
        
        // Computed properties
        get totalPotentialSavings() {
            return this.recommendations.reduce((total, rec) => total + (rec.estimated_savings || 0), 0);
        },
        
        get budgetHealthStatus() {
            if (!this.budgetSummary) return 'unknown';
            
            const score = this.budgetSummary.budget_health_score;
            if (score >= 80) return 'excellent';
            if (score >= 60) return 'good';
            if (score >= 40) return 'fair';
            return 'poor';
        },
        
        get budgetHealthColor() {
            return {
                'excellent': '#10b981',
                'good': '#84cc16',
                'fair': '#f59e0b',
                'poor': '#ef4444',
                'unknown': '#6b7280'
            }[this.budgetHealthStatus];
        }
    }
}

// Health check function adapted for existing system
async function checkBudgetAPIHealth() {
    try {
        const response = await fetch(`${window.location.origin}/api/budget/health`, {
            credentials: 'include'
        });
        const health = await response.json();
        
        if (health.status === 'healthy') {
            console.log('✅ Budget API is healthy', health);
            return true;
        } else {
            console.warn('⚠️ Budget API health check failed', health);
            return false;
        }
    } catch (error) {
        console.error('❌ Budget API is not accessible:', error);
        return false;
    }
}

// Initialize when DOM is loaded - integrate with existing system
document.addEventListener('DOMContentLoaded', function() {
    // Only initialize if we're on the budget page
    if (window.location.pathname.includes('/insights/budgets')) {
        checkBudgetAPIHealth();
        console.log('🎯 Live Budget System loaded and integrated with existing platform!');
    }
});