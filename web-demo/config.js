// Demo Configuration
const DEMO_CONFIG = {
    // Rate limiting for demo calls
    MAX_REQUESTS_PER_MINUTE: 30,
    
    // Demo mode (falls back to simulated responses if API calls fail)
    DEMO_MODE_ENABLED: true,
    
    // Hackathon mode (allows public access)
    HACKATHON_MODE: true,
    
    // Require authentication (set to true for controlled access)
    REQUIRE_AUTH: false,
    
    // API endpoints (publicly visible for hackathon demo)
    API_ENDPOINTS: {
        MCP_SERVER: 'http://34.29.142.69',
        AI_AGENT: 'http://34.46.157.136',
        BANK_FRONTEND: 'http://34.44.90.53'
    },
    
    // Demo session timeout (auto-refresh every 30 minutes)
    SESSION_TIMEOUT: 30 * 60 * 1000
};

// Simple rate limiting
class RateLimiter {
    constructor(maxRequests = 30, windowMs = 60000) {
        this.requests = [];
        this.maxRequests = maxRequests;
        this.windowMs = windowMs;
    }
    
    canMakeRequest() {
        const now = Date.now();
        this.requests = this.requests.filter(time => now - time < this.windowMs);
        
        if (this.requests.length >= this.maxRequests) {
            return false;
        }
        
        this.requests.push(now);
        return true;
    }
}

// Global rate limiter
const apiRateLimiter = new RateLimiter(
    DEMO_CONFIG.MAX_REQUESTS_PER_MINUTE,
    60000
);