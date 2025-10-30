// static/dynamic-dashboard.js - Separate JS for insights dashboard

class DynamicDashboard {
    constructor() {
        this.currentData = null;
        this.charts = {};
        this.init();
    }

    init() {
        this.loadInitialData();
        this.setupEventListeners();
        this.startAutoRefresh();
    }

    async loadInitialData() {
        // Get coordinates from URL parameters or localStorage
        const urlParams = new URLSearchParams(window.location.search);
        const lat = urlParams.get('lat') || localStorage.getItem('selectedLat') || 18.52;
        const lon = urlParams.get('lon') || localStorage.getItem('selectedLon') || 73.85;

        console.log(`📍 Loading data for: ${lat}, ${lon}`);
        console.log('🌐 API URL:', `/api/insights-data?lat=${lat}&lon=${lon}`);

        try {
            this.showLoading();
            const response = await fetch(`/api/insights-data?lat=${lat}&lon=${lon}`);

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            console.log('📊 Data received:', data);

            this.currentData = data;
            this.updateDashboard(data);
            this.hideLoading();

        } catch (error) {
            console.error('Error loading dashboard data:', error);
            this.showError('Failed to load data. Using simulated data.');
            this.updateDashboard(this.getFallbackData());
        }
    }

    updateDashboard(data) {
        console.log('🔄 Updating dashboard with:', data);
        this.updateKPIs(data);
        this.renderCharts(data);
        // this.updateInsights(data.insights); // Comment out for now
        // this.updateAlerts(data.alerts); // Comment out for now
    }

    updateKPIs(data) {
    console.log('📈 Updating KPIs with:', data);

    // Update location display
    if (data.location) {
        console.log('📍 Location data:', data.location);
        this.updateLocationDisplay(data.location.lat, data.location.lon, data.location.city);
    }

    // Temperature KPI
    if (data.temperature && data.temperature.current !== undefined) {
        this.updateKPIValue('temp-kpi-value', `${data.temperature.current}°C`);
        this.updateKPITrend('temp-kpi-trend', `Trend: ${data.temperature.change || '-2°C'}`, 'down');
    }

    // AQI KPI
    if (data.aqi && data.aqi.current !== undefined) {
        this.updateKPIValue('aqi-kpi-value', data.aqi.current);
        this.updateKPITrend('aqi-kpi-trend', `Status: ${this.getAQIStatus(data.aqi.current)}`, 'neutral');
    }

    // Rainfall KPI
    if (data.rainfall && data.rainfall.current !== undefined) {
        this.updateKPIValue('rainfall-kpi-value', `${data.rainfall.current}mm`);
        this.updateKPITrend('rainfall-kpi-trend', `Anomaly: ${data.rainfall.anomaly || '+34%'}`, 'up');
    }

    // Energy KPI
    if (data.energy && data.energy.saved !== undefined) {
        this.updateKPIValue('energy-kpi-value', `${data.energy.saved} MWh`);
        this.updateKPITrend('energy-kpi-trend', 'From solar initiatives', 'up');
    }
}

    // ADD THESE HELPER FUNCTIONS:
updateKPIValue(elementId, value) {
    const element = document.getElementById(elementId);
    if (element) {
        element.textContent = value;
    }
}

updateKPITrend(elementId, text, trendType) {
    const element = document.getElementById(elementId);
    if (element) {
        element.textContent = text;
        element.className = 'kpi-trend ' + 
            (trendType === 'up' ? 'trend-up' : 
             trendType === 'down' ? 'trend-down' : 'trend-neutral');
    }
}

    updateLocationDisplay(lat, lon, city) {
    const locationEl = document.getElementById('current-location');
    if (locationEl) {
        locationEl.innerHTML = `
            <div style="text-align: center;">
                <strong>📍 Current Location:</strong> Lat: ${lat.toFixed(4)}, Lon: ${lon.toFixed(4)}
                ${city ? `<br><small>🌆 ${city}</small>` : ''}
            </div>
        `;
    } else {
        console.log('❌ Location element not found!');
    }
}

    getAQIStatus(aqi) {
        if (aqi <= 50) return 'Good';
        if (aqi <= 100) return 'Moderate';
        if (aqi <= 150) return 'Unhealthy for Sensitive Groups';
        if (aqi <= 200) return 'Unhealthy';
        if (aqi <= 300) return 'Very Unhealthy';
        return 'Hazardous';
    }

    updateKPI(kpiId, value, trend, trendType) {
        const kpiElement = document.getElementById(kpiId);
        if (kpiElement) {
            const valueEl = kpiElement.querySelector('.kpi-value');
            const trendEl = kpiElement.querySelector('.kpi-trend');

            if (valueEl) valueEl.textContent = value;
            if (trendEl) trendEl.textContent = trend;

            // Update trend styling
            if (trendEl) {
                trendEl.className = 'kpi-trend ' +
                    (trendType === 'up' ? 'trend-up' :
                        trendType === 'down' ? 'trend-down' : 'trend-neutral');
            }

            // Add pulse animation
            kpiElement.classList.add('pulse');
            setTimeout(() => kpiElement.classList.remove('pulse'), 1000);
        }
    }

    renderCharts(data) {
        console.log('📊 Rendering charts with:', data);

        // Initialize charts only if Chart.js is available
        if (typeof Chart === 'undefined') {
            console.error('Chart.js not available');
            return;
        }

        // Render temperature chart
        if (data.temperature && data.temperature.trend) {
            this.renderChart('temperature-chart',
                'Temperature Trend (°C)',
                data.temperature.trend,
                'rgba(255, 99, 132, 0.8)'
            );
        }

        // Render AQI chart
        if (data.aqi && data.aqi.trend) {
            this.renderChart('aqi-chart',
                'Air Quality Index (AQI)',
                data.aqi.trend,
                'rgba(54, 162, 235, 0.8)'
            );
        }

        // Render rainfall chart
        if (data.rainfall && data.rainfall.trend) {
            this.renderChart('rainfall-chart',
                'Rainfall Pattern (mm)',
                data.rainfall.trend,
                'rgba(75, 192, 192, 0.8)'
            );
        }

        // Render energy chart
        if (data.energy && data.energy.generation) {
            this.renderChart('energy-chart',
                'Energy Generation (MWh)',
                data.energy.generation,
                'rgba(255, 205, 86, 0.8)'
            );
        }
    }

    renderChart(canvasId, label, data, color) {
        const ctx = document.getElementById(canvasId);
        if (!ctx) {
            console.error(`Canvas element not found: ${canvasId}`);
            return;
        }

        // Destroy existing chart if it exists
        if (this.charts[canvasId]) {
            this.charts[canvasId].destroy();
        }

        // Generate labels based on data length
        const labels = Array.from({ length: data.length }, (_, i) => `Point ${i + 1}`);

        this.charts[canvasId] = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: label,
                    data: data,
                    borderColor: color,
                    backgroundColor: color.replace('0.8', '0.1'),
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        display: true
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

    setupEventListeners() {
        // Refresh button
        const refreshBtn = document.getElementById('refresh-insights');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => this.refreshData());
        }

        // Map integration
        this.setupMapIntegration();
    }

    setupMapIntegration() {
        // Check if map is available before setting up events
        if (typeof map !== 'undefined' && map && typeof map.on === 'function') {
            map.on('moveend', this.handleMapMove.bind(this));
            console.log('🗺️ Map integration setup complete');
        } else {
            console.warn('🗺️ Map not available for integration');
            this.setupFallbackAreaSelector();
        }
    }

    setupFallbackAreaSelector() {
        // Simple fallback for area selection
        const areaBtn = document.getElementById('select-area-btn');
        if (areaBtn) {
            areaBtn.addEventListener('click', () => {
                const lat = 18.52, lon = 73.85;
                this.handleAreaSelected(lat, lon);
            });
        }
    }

    handleMapMove() {
        if (map) {
            const center = map.getCenter();
            this.handleAreaSelected(center.lat, center.lng);
        }
    }

    handleAreaSelected(lat, lon) {
        console.log(`📍 Area selected: ${lat}, ${lon}`);
        this.loadInitialData(lat, lon);
    }

    async refreshData() {
        // Get coordinates from URL parameters or localStorage
        const urlParams = new URLSearchParams(window.location.search);
        const lat = urlParams.get('lat') || localStorage.getItem('selectedLat') || 18.52;
        const lon = urlParams.get('lon') || localStorage.getItem('selectedLon') || 73.85;

        console.log(`🔄 Refreshing data for: ${lat}, ${lon}`);
        await this.loadInitialData(lat, lon);
    }

    startAutoRefresh() {
        // Auto-refresh every 5 minutes
        setInterval(() => {
            this.refreshData();
        }, 300000);
    }

    showLoading() {
        const loadingEl = document.getElementById('dashboard-loading');
        if (loadingEl) {
            loadingEl.style.display = 'block';
        }

        // Show loading states in KPIs
        document.querySelectorAll('.kpi-value').forEach(el => {
            el.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
        });
    }

    hideLoading() {
        const loadingEl = document.getElementById('dashboard-loading');
        if (loadingEl) {
            loadingEl.style.display = 'none';
        }
    }

    showError(message) {
        console.error('Dashboard error:', message);
        // You could show a toast notification here
    }

    getFallbackData() {
        return {
            temperature: {
                current: 25.6,
                trend: [24, 25, 26, 25, 24, 23, 22, 21, 22, 23, 24, 25]
            },
            aqi: {
                current: 53,
                trend: [50, 52, 53, 55, 54, 53, 52, 51, 50, 49, 48, 47]
            },
            rainfall: {
                current: 0.7,
                trend: [0.5, 0.6, 0.7, 0.8, 0.7, 0.6, 0.5, 0.4, 0.5, 0.6, 0.7, 0.6]
            },
            energy: {
                saved: 202,
                generation: [190, 195, 202, 198, 205, 200, 195, 190, 195, 200, 205, 202]
            }
        };
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', function () {
    window.dynamicDashboard = new DynamicDashboard();
});