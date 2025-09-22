/**
 * Live Budget Frontend Components
 * Replaces static budget data with dynamic API-driven content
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
        
        // API configuration
        apiBaseUrl: 'http://localhost:8001',
        
        async init() {
            console.log('🚀 Initializing Live Budget System...');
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
                // Load all budget data in parallel
                const [summaryResponse, categoriesResponse, recommendationsResponse, analyticsResponse] = await Promise.all([
                    this.fetchAPI('/api/budget/summary'),
                    this.fetchAPI('/api/budget/categories'),
                    this.fetchAPI('/api/budget/recommendations'),
                    this.fetchAPI('/api/budget/analytics')
                ]);
                
                this.budgetSummary = summaryResponse;
                this.categories = categoriesResponse;
                this.recommendations = recommendationsResponse;
                this.analytics = analyticsResponse;
                
                console.log('✅ Budget data loaded successfully', {
                    categories: this.categories.length,
                    recommendations: this.recommendations.length,
                    totalIncome: this.budgetSummary.total_income
                });
                
                showToast('Budget data loaded successfully!', 'success');
                
            } catch (error) {
                console.error('❌ Failed to load budget data:', error);
                this.error = 'Failed to load budget data. Please try again.';
                showToast('Failed to load budget data', 'error');
            } finally {
                this.isLoading = false;
            }
        },
        
        async fetchAPI(endpoint, options = {}) {
            const url = `${this.apiBaseUrl}${endpoint}`;
            const response = await fetch(url, {
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                },
                ...options
            });
            
            if (!response.ok) {
                throw new Error(`API request failed: ${response.status} ${response.statusText}`);
            }
            
            return await response.json();
        },
        
        async refreshData(silent = false) {
            if (!silent) {
                showToast('Refreshing budget data...', 'info');
            }
            
            try {
                // Refresh data from API
                await this.fetchAPI('/api/budget/refresh', { method: 'POST' });
                await this.loadAllData();
                
                if (!silent) {
                    showToast('Budget data refreshed!', 'success');
                }
            } catch (error) {
                console.error('Failed to refresh data:', error);
                if (!silent) {
                    showToast('Failed to refresh data', 'error');
                }
            }
        },
        
        async updateBudget() {
            showToast(`Updating budget for ${this.selectedPeriod} period...`, 'info');
            
            // For now, just refresh with current period
            // In future, this could adjust the time period for calculations
            await this.refreshData();
        },
        
        async createNewBudget() {
            showToast('Creating personalized budget based on your spending patterns...', 'info');
            
            try {
                // Refresh data to generate new budget recommendations
                await this.refreshData();
                showToast('Personalized budget created! Check your categories below.', 'success');
            } catch (error) {
                showToast('Failed to create budget. Please try again.', 'error');
            }
        },
        
        async optimizeBudgetAI() {
            if (this.isOptimizing) return;
            
            this.isOptimizing = true;
            showToast('🤖 AI is analyzing your spending patterns and optimizing your budget...', 'info');
            
            try {
                // Simulate AI processing time
                await new Promise(resolve => setTimeout(resolve, 2000));
                
                // Get fresh recommendations
                this.recommendations = await this.fetchAPI('/api/budget/recommendations');
                this.analytics = await this.fetchAPI('/api/budget/analytics');
                
                showToast('✨ AI optimization complete! Check your updated recommendations.', 'success');
                
                // Scroll to recommendations section
                setTimeout(() => {
                    document.querySelector('#ai-recommendations')?.scrollIntoView({ 
                        behavior: 'smooth', 
                        block: 'start' 
                    });
                }, 500);
                
            } catch (error) {
                console.error('AI optimization failed:', error);
                showToast('AI optimization failed. Please try again.', 'error');
            } finally {
                this.isOptimizing = false;
            }
        },
        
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
            }).format(Math.abs(amount));
        },
        
        formatPercentage(value) {
            return `${Math.round(value)}%`;
        },
        
        getPriorityBadgeClass(priority) {
            return {
                'high': 'bg-red-100 text-red-800',
                'medium': 'bg-yellow-100 text-yellow-800',
                'low': 'bg-green-100 text-green-800'
            }[priority] || 'bg-gray-100 text-gray-800';
        },
        
        async takeRecommendationAction(recommendation) {
            showToast(`Taking action: ${recommendation.title}`, 'info');
            
            // Simulate action processing
            await new Promise(resolve => setTimeout(resolve, 1500));
            
            // Remove the recommendation from the list
            const index = this.recommendations.findIndex(r => r.id === recommendation.id);
            if (index > -1) {
                this.recommendations.splice(index, 1);
            }
            
            // Refresh budget data
            await this.refreshData(true);
            
            showToast(`✅ ${recommendation.title} - Action completed!`, 'success');
        },
        
        dismissRecommendation(recommendation) {
            const index = this.recommendations.findIndex(r => r.id === recommendation.id);
            if (index > -1) {
                this.recommendations.splice(index, 1);
                showToast('Recommendation dismissed', 'info');
            }
        },
        
        // Computed properties
        get totalPotentialSavings() {
            return this.recommendations.reduce((total, rec) => total + rec.estimated_savings, 0);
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

// Global utility functions
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast bg-white border-l-4 ${
        type === 'success' ? 'border-green-500' : 
        type === 'error' ? 'border-red-500' : 
        type === 'warning' ? 'border-yellow-500' : 'border-blue-500'
    } shadow-lg rounded p-4 max-w-sm fade-in`;
    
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
    
    document.getElementById('toast-container').appendChild(toast);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (toast.parentNode) {
            toast.remove();
        }
    }, 5000);
}

// Health check function
async function checkAPIHealth() {
    try {
        const response = await fetch('http://localhost:8001/api/budget/health');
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
        showToast('Budget API is not accessible. Please check if the service is running on port 8001.', 'warning');
        return false;
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Check API health first
    checkAPIHealth();
    
    console.log('🎯 Live Budget System loaded and ready!');
});