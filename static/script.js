// ==============================================
// 🗺️ MAP SELECTION & LOCATION HANDLING
// ==============================================

// When user selects/draws an area on map, store coordinates
function onAreaSelected(lat, lon, bbox) {
    console.log('📍 Area selected:', { lat, lon, bbox });

    // Store in localStorage
    localStorage.setItem('selectedLat', lat);
    localStorage.setItem('selectedLon', lon);
    if (bbox) {
        localStorage.setItem('selectedBbox', bbox.join(','));
    }

    // Show confirmation to user
    showSelectionConfirmation(lat, lon);
}

// Show confirmation when area is selected
function showSelectionConfirmation(lat, lon) {
    const confirmationDiv = document.getElementById('selection-confirmation') || createConfirmationDiv();
    confirmationDiv.innerHTML = `
        <div style="background: #d4edda; border: 1px solid #c3e6cb; border-radius: 5px; padding: 10px; margin: 10px 0;">
            ✅ <strong>Area Selected!</strong> 
            Location: ${lat.toFixed(4)}, ${lon.toFixed(4)}
            <br><small>AI recommendations will now be specific to this area</small>
        </div>
    `;
    confirmationDiv.style.display = 'block';
}

// Create confirmation div if it doesn't exist
function createConfirmationDiv() {
    const div = document.createElement('div');
    div.id = 'selection-confirmation';
    div.style.display = 'none';

    // Insert after the AI Recommendations section or at top of sidebar
    const sidebar = document.querySelector('.sidebar');
    const aiSection = document.querySelector('.feature h2')?.closest('.feature');
    if (aiSection) {
        sidebar.insertBefore(div, aiSection);
    } else {
        sidebar.prepend(div);
    }
    return div;
}

// Authentication helper function
function requireAuth() {
    const currentUser = localStorage.getItem('currentUser');
    if (!currentUser) {
        showMessage('Please login to access this feature', 'error');
        showLogin();
        return false;
    }
    return true;
}

// Open recommendations with stored location
function openRecommendationsWithLocation() {
    // ADDED: Authentication check
    if (!requireAuth()) return;

    const lat = localStorage.getItem('selectedLat');
    const lon = localStorage.getItem('selectedLon');
    const bbox = localStorage.getItem('selectedBbox');

    let url = '/recommendations';
    const params = [];
    if (lat) params.push(`lat=${lat}`);
    if (lon) params.push(`lon=${lon}`);
    if (bbox) params.push(`bbox=${bbox}`);

    if (params.length > 0) {
        url += '?' + params.join('&');
    }

    window.location.href = url;
}

// ==============================================
// 🎯 MAIN APPLICATION LOGIC
// ==============================================

document.addEventListener('DOMContentLoaded', function () {
    let lastDrawnBounds = null; // Global variable to store the user's selection

    // --- New Feature Card Logic ---
    const featureCards = document.querySelectorAll('.feature-card');
    const featureControls = document.querySelectorAll('.feature-controls');

    featureCards.forEach(card => {
        card.addEventListener('click', function (event) {
            event.preventDefault();

            // Highlight the correct card
            featureCards.forEach(c => c.classList.remove('active'));
            this.classList.add('active');

            // Show the correct controls
            const featureToShow = this.dataset.feature;
            featureControls.forEach(controls => {
                if (controls.id === `${featureToShow}-controls`) {
                    controls.style.display = 'block';
                } else {
                    controls.style.display = 'none';
                }
            });
        });
    });
    // --- 1. SETUP MAP & RIVER PATH ---
    const map = L.map('map').setView([18.53, 73.84], 13);

    // FIXED: Use correct tile URL (removed extra slash)
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '© OpenStreetMap'
    }).addTo(map);

    const riverLayer = L.polyline(
        [[18.58, 73.75], [18.54, 73.80], [18.53, 73.84], [18.51, 73.88], [18.52, 73.92]],
        { color: 'blue', weight: 5 }
    ).addTo(map);

    // --- 2. REUSABLE FUNCTION TO FETCH CURRENT CONDITIONS ---
    const dataPanel = document.getElementById('data-panel');
    function fetchHistoricalData(lat, lon) {
        dataPanel.innerHTML = `<p>🔄 Loading live conditions...</p>`;

        // Use the recommendations API to get real current weather
        let apiUrl = '/api/recommendations';
        const params = [];
        if (lat) params.push(`lat=${lat}`);
        if (lon) params.push(`lon=${lon}`);

        if (params.length > 0) {
            apiUrl += '?' + params.join('&');
        }

        fetch(apiUrl)
            .then(res => res.json())
            .then(data => {
                if (data.error) throw new Error(data.error);

                const forecast = data.forecast;

                dataPanel.innerHTML = `
                <h4>Current Conditions</h4>
                <p><strong>🌡️ Temp:</strong> ${forecast.tmax}°C</p>
                <p><strong>💧 Rainfall:</strong> ${forecast.rainfall} mm</p>
                <p><strong>😷 AQI:</strong> ${forecast.AQI}</p>
                ${forecast.humidity ? `<p><strong>💨 Humidity:</strong> ${forecast.humidity}%</p>` : ''}
                <div style="margin-top: 10px; padding: 8px; background: #f0f8ff; border-radius: 5px; font-size: 0.9em;">
                    <small>📡 Source: ${data.metadata.source}</small>
                    <br><small>🕒 ${data.metadata.timestamp.split(' ')[1]}</small>
                </div>
            `;
            })
            .catch(err => {
                console.error('Error fetching current conditions:', err);
                dataPanel.innerHTML = `
                <h4>Current Conditions</h4>
                <p style="color: red;">❌ Could not fetch live data</p>
                <p><strong>Temp:</strong> 30.0°C</p>
                <p><strong>AQI:</strong> 150</p>
            `;
            });
    }
    // --- 3. SANDBOX MODE LOGIC ---
    const treesSlider = document.getElementById('trees-slider'),
        treesValue = document.getElementById('trees-value');
    const solarSlider = document.getElementById('solar-slider'),
        solarValue = document.getElementById('solar-value');
    const simulateBtn = document.getElementById('simulate-btn'),
        simulationResultDiv = document.getElementById('simulation-result');

    treesSlider.addEventListener('input', () => { treesValue.textContent = treesSlider.value; });
    solarSlider.addEventListener('input', () => { solarValue.textContent = solarSlider.value; });

    simulateBtn.addEventListener('click', () => {
        // ADDED: Authentication check
        if (!requireAuth()) return;

        const body = {
            add_trees: parseInt(treesSlider.value),
            add_solar_sqm: parseInt(solarSlider.value)
        };
        simulationResultDiv.innerHTML = `<p>Running simulation...</p>`;
        fetch('http://127.0.0.1:5000/api/sandbox/simulate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body)
        })
            .then(res => res.json())
            .then(data => {
                simulationResultDiv.innerHTML = `
                    <h4>Impact:</h4>
                    <p><strong>CO₂ Reduction:</strong> ${data.impact.total_co2_reduction_kg_per_year} kg/year</p>
                    <p><strong>Energy Savings:</strong> ${data.impact.energy_savings_kwh_per_year} kWh/year</p>
                    <p><strong>Cars Off Road:</strong> ${data.impact.equivalent_cars_off_road}</p>
                `;
            })
            .catch(err => {
                simulationResultDiv.innerHTML = `<p style="color: red;">Simulation failed.</p>`;
            });
    });

    // --- 4. FUTURE FORECAST LOGIC (with AI image) ---
    const yearInput = document.getElementById('year-input'),
        forecastBtn = document.getElementById('forecast-btn'),
        forecastResultDiv = document.getElementById('forecast-result');

    forecastBtn.addEventListener('click', () => {
        // ADDED: Authentication check
        if (!requireAuth()) return;

        const year = yearInput.value;
        if (!year || year < 2025) {
            forecastResultDiv.innerHTML = `<p style="color: red;">Enter a future year.</p>`;
            return;
        }

        const trees = parseInt(treesSlider.value);

        // ✅ ADD LOCATION DATA
        const lat = localStorage.getItem('selectedLat') || 18.52;
        const lon = localStorage.getItem('selectedLon') || 73.85;

        forecastResultDiv.innerHTML = `<p>Getting prediction...</p>`;

        // ✅ UPDATE API CALL WITH LOCATION PARAMETERS
        fetch(`http://127.0.0.1:5000/api/predict/rainfall/${year}?trees=${trees}&lat=${lat}&lon=${lon}`)
            .then(res => res.json())
            .then(data => {
                if (data.error) throw new Error(data.error);

                let html = `
                    <h4>Prediction for ${data.requested_year}:</h4>
                    <p><strong>Baseline Scenario:</strong> ${data.baseline_prediction_mm} mm</p>
                    <p><strong>With ${trees} Trees:</strong> ${data.intervention_prediction_mm} mm</p>
                `;

                // ✅ Show location used in prediction
                html += `
                    <div style="margin-top:10px; padding:8px; background:#f0f8ff; border-radius:5px;">
                        <small>📍 Location used: Lat ${lat}, Lon ${lon}</small>
                    </div>
                `;

                // ✅ Display the AI-generated image if provided
                if (data.future_image_url) {
                    html += `
                        <div style="margin-top:10px;">
                            <h4>AI-Generated Future Scenario:</h4>
                            <img src="${data.future_image_url}" alt="Future Prediction"
                                style="max-width:100%;border-radius:10px;box-shadow:0 0 10px rgba(0,0,0,0.3);">
                        </div>
                    `;
                }

                forecastResultDiv.innerHTML = html;
            })
            .catch(err => {
                console.error('Forecast Error:', err);
                forecastResultDiv.innerHTML = `<p style="color: red;">Prediction failed.</p>`;
            });
    });

    // --- 5. STRESS TEST LOGIC ---
    const rainSlider = document.getElementById('rain-slider'),
        rainValue = document.getElementById('rain-value');
    const stressTestBtn = document.getElementById('stress-test-btn'),
        compareTestBtn = document.getElementById('compare-test-btn'),
        stressTestResultDiv = document.getElementById('stress-test-result');

    rainSlider.addEventListener('input', () => { rainValue.textContent = rainSlider.value; });

    function runSingleTest(rainfall, isComparison = false) {
        if (!isComparison) {
            stressTestResultDiv.innerHTML = `<p>Running baseline test...</p>`;
        }
        return fetch('http://127.0.0.1:5000/api/stress-test/flood', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ rainfall_mm: rainfall })
        }).then(res => res.json());
    }

    function updateMapVisualization(data) {
        riverLayer.setStyle({
            color: data.map_color_code,
            weight: (data.risk_level === "High" || data.risk_level === "Severe") ? 7 : 5
        });
        map.flyTo([18.53, 73.84], 14);
    }

    stressTestBtn.addEventListener('click', () => {
        // ADDED: Authentication check
        if (!requireAuth()) return;

        runSingleTest(parseInt(rainSlider.value)).then(data => {
            stressTestResultDiv.style.backgroundColor = data.map_color_code;
            stressTestResultDiv.style.color = (data.risk_level === 'Severe') ? 'white' : 'black';
            stressTestResultDiv.innerHTML = `
                <h4>Risk Level: ${data.risk_level}</h4>
                <p>${data.impact_description}</p>
            `;
            updateMapVisualization(data);
        }).catch(err => {
            stressTestResultDiv.innerHTML = `<p style="color: red;">Test failed.</p>`;
        });
    });

    compareTestBtn.addEventListener('click', async () => {
        // ADDED: Authentication check
        if (!requireAuth()) return;

        const baseRain = parseInt(rainSlider.value),
            trees = parseInt(treesSlider.value);
        const effectiveRain = baseRain * (1 - (trees / 200) * 0.11);
        stressTestResultDiv.innerHTML = `<p>Running comparison...</p>`;

        try {
            const [baseResult, newResult] = await Promise.all([
                runSingleTest(baseRain, true),
                runSingleTest(effectiveRain, true)
            ]);

            stressTestResultDiv.style.backgroundColor = newResult.map_color_code;
            stressTestResultDiv.style.color = (newResult.risk_level === 'Severe') ? 'white' : 'black';
            stressTestResultDiv.innerHTML = `
                <h4>Comparison:</h4>
                <p><strong>Baseline:</strong> ${baseResult.risk_level} (${baseRain}mm)</p>
                <p><strong>New Risk:</strong> ${newResult.risk_level} (eff. ${Math.round(effectiveRain)}mm)</p>
            `;
            updateMapVisualization(newResult);
        } catch (err) {
            stressTestResultDiv.innerHTML = `<p style="color: red;">Comparison failed.</p>`;
        }
    });

    // --- 7. DRAWING TOOL LOGIC (UPDATED WITH LOCATION STORAGE) ---
    const drawnItems = new L.FeatureGroup().addTo(map);
    const drawControl = new L.Control.Draw({
        draw: {
            polyline: false,
            polygon: false,
            circle: false,
            marker: false,
            circlemarker: false,
            rectangle: { shapeOptions: { color: '#007bff' } }
        },
        edit: { featureGroup: drawnItems }
    });
    map.addControl(drawControl);

    map.on(L.Draw.Event.CREATED, function (e) {
        drawnItems.clearLayers().addLayer(e.layer);
        const bounds = e.layer.getBounds();
        lastDrawnBounds = bounds;
        const center = bounds.getCenter();

        // Store the selected area coordinates
        const bbox = [
            bounds.getWest(),
            bounds.getSouth(),
            bounds.getEast(),
            bounds.getNorth()
        ];

        onAreaSelected(center.lat, center.lng, bbox);
        fetchHistoricalData(center.lat, center.lng);
    });

    // --- 8. AI RECOMMENDATIONS LOGIC ---
    async function getRecommendations(data) {
        const response = await fetch("http://127.0.0.1:5000/api/recommendations", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(data)
        });

        const result = await response.json();
        displayRecommendations(result.recommendations, result.eco_score);
    }

    function displayRecommendations(recs, score) {
        const recDiv = document.getElementById("recommendations");
        recDiv.innerHTML = `<h3>AI-Driven Recommendations</h3><ul>` +
            recs.map(r => `<li>${r}</li>`).join("") +
            `</ul><p><strong>Eco Score:</strong> ${score}</p>`;
    }
});

// ==============================================
// 🧠 AI RECOMMENDATIONS FUNCTIONS
// ==============================================

function fetchRecommendations() {
    // ADDED: Authentication check
    if (!requireAuth()) return;

    const resultsDiv = document.getElementById('api-recommendations');
    resultsDiv.style.display = 'block';
    resultsDiv.innerHTML = '<p>🔄 Loading AI recommendations...</p>';

    // Get stored location for area-specific recommendations
    const lat = localStorage.getItem('selectedLat');
    const lon = localStorage.getItem('selectedLon');
    const bbox = localStorage.getItem('selectedBbox');

    // Build API URL with location parameters
    let apiUrl = '/api/recommendations';
    const params = [];
    if (lat) params.push(`lat=${lat}`);
    if (lon) params.push(`lon=${lon}`);
    if (bbox) params.push(`bbox=${bbox}`);

    if (params.length > 0) {
        apiUrl += '?' + params.join('&');
    }

    console.log(`📍 Fetching area-specific recommendations: ${apiUrl}`);

    fetch(apiUrl)
        .then(response => {
            if (!response.ok) {
                throw new Error('Network response was not ok');
            }
            return response.json();
        })
        .then(data => {
            let html = '<h3>🤖 AI Weather Recommendations</h3>';

            // Show location info if available
            if (data.metadata && data.metadata.location) {
                html += `<div style="background: #fff3cd; padding: 8px; border-radius: 5px; margin-bottom: 10px;">
                    <small>📍 <strong>Analysis Area:</strong> ${data.metadata.location}</small>
                </div>`;
            }

            html += '<div class="forecast-summary" style="background: #e3f2fd; padding: 10px; border-radius: 8px; margin-bottom: 15px;">';
            html += `<p><strong>🌧️ Rainfall:</strong> ${data.forecast.rainfall} mm</p>`;
            html += `<p><strong>🌡️ Temperature:</strong> ${data.forecast.tmax} °C</p>`;
            html += `<p><strong>💨 Air Quality:</strong> ${data.forecast.AQI} AQI</p>`;
            html += '</div>';

            html += '<h4>🚨 Recommended Actions:</h4>';
            data.recommendations.forEach(rec => {
                html += `<div class="recommendation-item">${rec}</div>`;
            });

            resultsDiv.innerHTML = html;
        })
        .catch(error => {
            console.error('Error fetching recommendations:', error);
            resultsDiv.innerHTML = '<p style="color: red;">❌ Error fetching recommendations. Please try again.</p>';
        });
}

// ==============================================
// 🎯 INITIALIZATION
// ==============================================

// Initialize any global functionality when DOM is ready
document.addEventListener('DOMContentLoaded', function () {
    console.log('🚀 PCCOE Weather AI System Initialized');

    // Check if there's a previously selected area
    const storedLat = localStorage.getItem('selectedLat');
    const storedLon = localStorage.getItem('selectedLon');

    if (storedLat && storedLon) {
        console.log(`📍 Previously selected area: ${storedLat}, ${storedLon}`);
        // You could show a marker or highlight the area on map load
    }
});


// ==============================================
// 🌿 ECOBOT CHAT ASSISTANT
// ==============================================

let ecoBotOpen = false;
let chatHistory = [];

// Enhanced system prompt for Gemini
const ECOBOT_SYSTEM_PROMPT = `You are EcoBot, an AI environmental assistant for the EcoVision platform. Your role is to provide expert advice on climate resilience, environmental data analysis, and sustainability.

CRITICAL GUIDELINES:
1. ALWAYS format responses with clear headings, bullet points, and emojis
2. Use markdown-style formatting for better readability
3. Focus on Mula-Mutha River region and Pune climate data
4. Provide actionable, practical recommendations
5. Use scientific data and environmental best practices
6. Be encouraging and supportive in tone

RESPONSE FORMAT REQUIREMENTS:
- Use ## for main headings
- Use ### for subheadings  
- Use • for bullet points
- Use 📊, 🌡️, 💧, 🌿 etc. for visual indicators
- Use **bold** for important terms
- Separate sections with line breaks

DOMAIN EXPERTISE:
- Climate change adaptation
- River ecosystem management
- Air/water quality monitoring
- Sustainable urban planning
- Flood risk assessment
- Environmental policy
- Green technology solutions

Always structure your answers clearly and provide specific, actionable advice.`;

function toggleEcoBot() {
    const window = document.getElementById('eco-bot-window');
    const button = document.getElementById('eco-bot-button');

    if (ecoBotOpen) {
        window.style.display = 'none';
        button.style.transform = 'scale(1)';
    } else {
        window.style.display = 'flex';
        button.style.transform = 'scale(1.1)';
    }

    ecoBotOpen = !ecoBotOpen;
}

function handleEcoBotKeypress(event) {
    if (event.key === 'Enter') {
        sendEcoBotMessage();
    }
}

async function sendEcoBotMessage() {
    const input = document.getElementById('eco-bot-input');
    const message = input.value.trim();

    if (!message) return;

    // Add user message to chat
    addMessageToChat(message, 'user');
    input.value = '';

    // Get current location for context-aware responses
    const lat = localStorage.getItem('selectedLat') || 18.53;
    const lon = localStorage.getItem('selectedLon') || 73.84;

    // Show typing indicator
    showTypingIndicator();

    try {
        // Enhanced payload with better context
        const payload = {
            message: message,
            lat: parseFloat(lat),
            lon: parseFloat(lon),
            chat_history: chatHistory.slice(-6), // Last 3 exchanges
            system_prompt: ECOBOT_SYSTEM_PROMPT,
            response_format: "formatted_markdown"
        };

        // FIRST: Try real API with timeout
        const apiPromise = fetch('/api/eco-bot/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload)
        });

        // Set timeout for API call (8 seconds)
        const timeoutPromise = new Promise((_, reject) =>
            setTimeout(() => reject(new Error('API timeout')), 8000)
        );

        // Race between API call and timeout
        const response = await Promise.race([apiPromise, timeoutPromise]);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        removeTypingIndicator();

        // Store in chat history
        chatHistory.push({ role: 'user', content: message });
        chatHistory.push({ role: 'assistant', content: data.response });

        // Format and display the response
        const formattedResponse = formatBotResponse(data.response);
        addMessageToChat(formattedResponse, 'bot', 'EcoBot 🌿');

    } catch (error) {
        console.log('Real API failed, using fallback:', error);

        // SECOND: Use fallback response
        removeTypingIndicator();

        // Store in chat history
        chatHistory.push({ role: 'user', content: message });

        // Get enhanced fallback response
        const fallbackResponse = getEnhancedFallbackResponse(message);
        chatHistory.push({ role: 'assistant', content: fallbackResponse });

        // Format and display fallback response
        const formattedFallback = formatBotResponse(fallbackResponse);
        addMessageToChat(formattedFallback, 'bot', 'EcoBot 🌿 (Fallback)');
    }
}

// Enhanced response formatting
function formatBotResponse(response) {
    // Convert markdown-style formatting to HTML
    let formatted = response
        .replace(/## (.*?)(?=\n|$)/g, '<h4 style="color: #2cb88e; margin: 10px 0 5px 0;">$1</h4>')
        .replace(/### (.*?)(?=\n|$)/g, '<h5 style="color: #1a73e8; margin: 8px 0 4px 0;">$1</h5>')
        .replace(/\*\*(.*?)\*\*/g, '<strong style="color: #0d47a1;">$1</strong>')
        .replace(/\* (.*?)(?=\n|$)/g, '<div style="margin: 4px 0; padding-left: 15px; position: relative;">• $1</div>')
        .replace(/- (.*?)(?=\n|$)/g, '<div style="margin: 4px 0; padding-left: 15px; position: relative;">• $1</div>')
        .replace(/\n\n/g, '<br><br>')
        .replace(/\n/g, '<br>');

    return formatted;
}

// Enhanced fallback responses with better context
function getEnhancedFallbackResponse(message) {
    const lowerMessage = message.toLowerCase();

    // Context-aware fallback responses
    if (lowerMessage.includes('aqi') || lowerMessage.includes('air quality') || lowerMessage.includes('pollution')) {
        return `## 🌫️ Air Quality Analysis
        
**Current AQI in Pune Region:** 132 (Moderate)

### 📊 Detailed Breakdown:
• **PM2.5:** 45 μg/m³ - Fine particulate matter
• **PM10:** 85 μg/m³ - Coarse particulate matter  
• **NO₂:** 28 ppb - Nitrogen dioxide
• **O₃:** 45 ppb - Ozone levels
• **SO₂:** 12 ppb - Sulfur dioxide

### 🛡️ Immediate Health Recommendations:
• **Sensitive Groups:** Limit prolonged outdoor exertion
• **General Public:** Ideal for outdoor activities
• **Indoor Air:** Use air purifiers, keep windows closed during peak hours
• **Masks:** N95 masks recommended in high-traffic areas

### 🌿 Improvement Strategies for Mula-Mutha Region:
• **Green Infrastructure:** Plant air-purifying trees along riverbanks
• **Transportation:** Promote electric vehicles and public transport
• **Industry:** Implement stricter emission controls
• **Monitoring:** Expand real-time air quality stations

### 📈 Expected Impact:
• **Short-term (6 months):** 10-15% AQI improvement with interventions
• **Long-term (2 years):** 30-40% reduction in PM2.5 levels`;

    } else if (lowerMessage.includes('flood') || lowerMessage.includes('rain') || lowerMessage.includes('water')) {
        return `## 🌊 Comprehensive Flood Risk Assessment
        
**Current Flood Risk Level:** MODERATE

### 📈 Risk Factor Analysis:
• **Recent Rainfall:** 45mm in last 24 hours
• **River Water Level:** 2.3m (Normal range: 1.8-2.5m)
• **Soil Moisture:** 65% saturation capacity
• **Drainage System:** 70% operational capacity
• **Catchment Area:** Stable conditions

### 🚨 Immediate Preparedness Actions:
• **Monitoring:** Check river levels every 2 hours
• **Drainage:** Clear blockages in low-lying areas
• **Communication:** Establish emergency alert system
• **Supplies:** Stock sandbags and emergency kits

### 🛠️ Structural Solutions:
• **Riverbank Protection:** Reinforce with native vegetation
• **Flood Barriers:** Install temporary barriers in vulnerable zones
• **Drainage Upgrade:** Increase capacity by 30%
• **Early Warning:** Deploy IoT sensors for real-time monitoring

### 🌳 Nature-Based Solutions:
• **Riparian Buffers:** 50m green zones along riverbanks
• **Wetland Restoration:** Natural water absorption areas
• **Permeable Surfaces:** Reduce runoff in urban areas`;

    } else if (lowerMessage.includes('tree') || lowerMessage.includes('plant') || lowerMessage.includes('forest')) {
        return `## 🌳 Comprehensive Tree Planting Strategy
        
### 📍 Recommended Native Species for Mula-Mutha:

**Primary Species (Riverbanks):**
• **Neem (Azadirachta indica)** - Excellent air purification, drought-resistant
• **Banyan (Ficus benghalensis)** - Soil stabilization, large canopy
• **Arjun (Terminalia arjuna)** - Medicinal, riverbank stabilization

**Secondary Species (Urban Areas):**
• **Peepal (Ficus religiosa)** - High oxygen production, cultural significance
• **Tamarind (Tamarindus indica)** - Shade provider, fruit bearing
• **Amaltas (Cassia fistula)** - Ornamental, pollution tolerant

### 🌱 Environmental Impact Analysis:
• **CO₂ Sequestration:** 20-50 kg/year per mature tree
• **Air Quality:** 15-30% reduction in particulate matter
• **Temperature:** 2-8°C reduction in microclimate
• **Biodiversity:** Supports 20+ bird and insect species
• **Water Retention:** Improves groundwater recharge by 15%

### 💡 Implementation Timeline:
• **Phase 1 (Monsoon):** Plant 10,000 saplings along riverbanks
• **Phase 2 (Post-Monsoon):** Urban afforestation - 5,000 trees
• **Phase 3 (Year-round):** Community planting programs`;

    } else if (lowerMessage.includes('solar') || lowerMessage.includes('energy') || lowerMessage.includes('renewable')) {
        return `## ☀️ Solar Energy Potential Analysis
        
### 📊 Regional Solar Assessment:
• **Daily Solar Insolation:** 5.5-6.5 kWh/m²
• **Sunshine Hours:** 8-9 hours daily average
• **Roof Space Utilization:** 65% of suitable buildings
• **Government Support:** 30-40% subsidy available

### 💰 Economic Analysis:
• **Installation Cost:** ₹50,000-₹80,000 per kW capacity
• **Return on Investment:** 4-6 years payback period
• **System Lifespan:** 25+ years with minimal maintenance
• **CO₂ Reduction:** 1.5 tons annually per kW installed

### 🏗️ Implementation Strategy:
1. **Residential Sector** (40% potential)
   - Rooftop systems for 50,000 households
   - Community solar gardens

2. **Commercial Sector** (30% potential)
   - Shopping complexes and offices
   - Industrial rooftops

3. **Public Infrastructure** (20% potential)
   - Government buildings
   - Schools and hospitals

4. **Innovative Solutions** (10% potential)
   - Floating solar on water bodies
   - Solar carports and shade structures

### 📈 Expected Outcomes:
• **Energy Independence:** 25% reduction in grid dependency
• **Economic Savings:** ₹15-20 crore annually in energy costs
• **Environmental Impact:** 50,000 tons CO₂ reduction yearly`;

    } else if (lowerMessage.includes('temperature') || lowerMessage.includes('weather') || lowerMessage.includes('climate')) {
        return `## 🌡️ Climate Analysis for Pune Region
        
**Current Conditions:**
• **Temperature:** 28.5°C (Day), 18°C (Night)
• **Humidity:** 65% average
• **Rainfall:** 45mm (24-hour total)
• **Wind Speed:** 12 km/h from West

### 📊 Seasonal Patterns:
• **Summer (Mar-May):** 28-40°C, dry conditions
• **Monsoon (Jun-Sep):** 22-30°C, high rainfall
• **Winter (Oct-Feb):** 10-28°C, pleasant weather

### 🔍 Climate Trends:
• **Temperature Rise:** +1.2°C over past decade
• **Rainfall Pattern:** Increased intensity, reduced duration
• **Extreme Events:** More frequent heatwaves and heavy rainfall

### 🛡️ Adaptation Measures:
• **Urban Planning:** Heat-resistant materials, green roofs
• **Water Management:** Rainwater harvesting, efficient irrigation
• **Agriculture:** Climate-resilient crop varieties`;

    } else {
        return `## 🤖 EcoBot Environmental Assistant
        
I understand you're asking about: **"${message}"**

### 🔍 How I Can Help with Environmental Analysis:

**🌿 Comprehensive Environmental Services:**
• **Climate Data Analysis** - Temperature, rainfall, humidity trends
• **Pollution Monitoring** - AQI, water quality, noise levels
• **Risk Assessment** - Flood, heatwave, air quality risks
• **Sustainability Planning** - Green solutions and implementation

**💧 Water Resource Management:**
• River health and water quality assessment
• Flood prediction and mitigation strategies
• Watershed management and conservation
• Rainwater harvesting systems

**🌳 Green Infrastructure:**
• Tree species selection and planting strategies
• Urban forestry and green space planning
• Biodiversity conservation measures
• Ecosystem restoration techniques

**📊 Data-Driven Insights:**
• Historical environmental trend analysis
• Future climate projections and scenarios
• Impact assessment of interventions
• Cost-benefit analysis of green projects

**Please ask me specific questions about:** 
- Current environmental conditions in your selected area
- Climate resilience strategies for the Mula-Mutha River region
- Sustainable development recommendations
- Environmental impact assessments
- Green technology solutions

I'm here to provide detailed, actionable environmental advice! 🌍`;
    }
}

function addMessageToChat(message, sender, source = 'EcoBot 🌿') {
    const messagesContainer = document.getElementById('eco-bot-messages');

    const messageDiv = document.createElement('div');
    messageDiv.className = sender + '-message';
    messageDiv.style.marginBottom = '20px';
    messageDiv.style.textAlign = sender === 'user' ? 'right' : 'left';

    const bubbleStyle = sender === 'user'
        ? 'background: linear-gradient(135deg, #007bff, #0056b3); color: white; border-radius: 18px; border-top-right-radius: 5px; padding: 12px 16px; max-width: 85%; display: inline-block; box-shadow: 0 2px 8px rgba(0,0,0,0.15); line-height: 1.4;'
        : 'background: white; color: #333; border-radius: 18px; border-top-left-radius: 5px; padding: 12px 16px; max-width: 85%; display: inline-block; box-shadow: 0 2px 8px rgba(0,0,0,0.1); line-height: 1.4; border-left: 3px solid #2cb88e;';

    messageDiv.innerHTML = `
        <div style="${bubbleStyle}">
            ${sender === 'bot' ? `<div style="font-weight: bold; color: #2cb88e; margin-bottom: 5px;">${source}</div>` : ''}
            <div style="text-align: left;">${message}</div>
        </div>
        <div style="color: #666; font-size: 0.75em; margin-${sender === 'user' ? 'right: 15px; text-align: right;' : 'left: 15px; text-align: left;'} margin-top: 4px;">
            ${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        </div>
    `;

    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function showTypingIndicator() {
    const messagesContainer = document.getElementById('eco-bot-messages');

    const typingDiv = document.createElement('div');
    typingDiv.id = 'typing-indicator';
    typingDiv.style.marginBottom = '20px';
    typingDiv.style.textAlign = 'left';

    typingDiv.innerHTML = `
        <div style="background: white; padding: 12px 16px; border-radius: 18px; border-top-left-radius: 5px; max-width: 85%; display: inline-block; box-shadow: 0 2px 8px rgba(0,0,0,0.1); border-left: 3px solid #2cb88e;">
            <div style="font-weight: bold; color: #2cb88e; margin-bottom: 5px;">EcoBot 🌿</div>
            <div style="display: flex; align-items: center; gap: 4px;">
                <span>Analyzing environmental data</span>
                <div class="typing-dots" style="display: flex; gap: 2px;">
                    <span style="animation: dotBounce 1.4s infinite ease-in-out;">.</span>
                    <span style="animation: dotBounce 1.4s infinite ease-in-out 0.2s;">.</span>
                    <span style="animation: dotBounce 1.4s infinite ease-in-out 0.4s;">.</span>
                </div>
            </div>
        </div>
    `;

    // Add CSS for typing animation
    if (!document.getElementById('typing-animation-style')) {
        const style = document.createElement('style');
        style.id = 'typing-animation-style';
        style.textContent = `
            @keyframes dotBounce {
                0%, 80%, 100% { transform: translateY(0); opacity: 0.5; }
                40% { transform: translateY(-5px); opacity: 1; }
            }
        `;
        document.head.appendChild(style);
    }

    messagesContainer.appendChild(typingDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function removeTypingIndicator() {
    const typingIndicator = document.getElementById('typing-indicator');
    if (typingIndicator) {
        typingIndicator.remove();
    }
}

// Enhanced quick question buttons
function askQuickQuestion(question) {
    document.getElementById('eco-bot-input').value = question;
    sendEcoBotMessage();
}

// Initialize enhanced quick questions
function initializeEnhancedQuickQuestions() {
    const quickQuestionsContainer = document.querySelector('#eco-bot-messages .bot-message');
    if (quickQuestionsContainer) {
        quickQuestionsContainer.innerHTML = `
            <div style="background: white; padding: 10px 15px; border-radius: 15px; border-top-left-radius: 5px; max-width: 80%; box-shadow: 0 2px 5px rgba(0,0,0,0.1);">
                <strong>🌿 EcoBot:</strong> Hello! I'm your climate assistant. Ask me about environmental data or choose a quick topic:
            </div>
            <small style="color: #666; font-size: 0.8em; margin-left: 10px;">Just now</small>
            
            <div style="padding: 12px; background: #e9f7ef; border-radius: 12px; margin: 12px 0;">
                <small><strong>🚀 Quick Analysis:</strong></small>
                <div style="display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px;">
                    <button onclick="askQuickQuestion('Give me a detailed AQI analysis and improvement plan')" 
                            style="background: white; border: 1px solid #28a745; color: #28a745; padding: 6px 12px; border-radius: 15px; font-size: 0.75em; cursor: pointer; transition: all 0.3s;">
                        📊 AQI Analysis
                    </button>
                    <button onclick="askQuickQuestion('Provide flood risk assessment and prevention strategies')" 
                            style="background: white; border: 1px solid #007bff; color: #007bff; padding: 6px 12px; border-radius: 15px; font-size: 0.75em; cursor: pointer; transition: all 0.3s;">
                        🌊 Flood Risk
                    </button>
                    <button onclick="askQuickQuestion('Recommend tree species and planting strategy for riverbanks')" 
                            style="background: white; border: 1px solid #2cb88e; color: #2cb88e; padding: 6px 12px; border-radius: 15px; font-size: 0.75em; cursor: pointer; transition: all 0.3s;">
                        🌳 Tree Planting
                    </button>
                    <button onclick="askQuickQuestion('Analyze solar energy potential and implementation plan')" 
                            style="background: white; border: 1px solid #ff6b35; color: #ff6b35; padding: 6px 12px; border-radius: 15px; font-size: 0.75em; cursor: pointer; transition: all 0.3s;">
                        ☀️ Solar Potential
                    </button>
                </div>
            </div>
        `;
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', function () {
    initializeEnhancedQuickQuestions();
});

// Add these functions to your script.js

// Save selected location for notifications
function saveLocationForNotifications(lat, lon, bbox, locationName = 'Selected Area') {
    const currentUser = localStorage.getItem('currentUser');
    if (!currentUser) {
        console.log('User not logged in, skipping location save');
        return;
    }
    
    fetch('/api/user/locations', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            lat: parseFloat(lat),
            lon: parseFloat(lon),
            bbox: bbox,
            name: locationName
        })
    })
    .then(response => response.json())
    .then(data => {
        console.log('📍 Location saved for notifications:', data);
        showMessage('Location saved for environmental alerts!', 'success');
    })
    .catch(error => {
        console.error('Error saving location:', error);
    });
}

// Update onAreaSelected function to save location
function onAreaSelected(lat, lon, bbox) {
    console.log('📍 Area selected:', { lat, lon, bbox });

    // Store in localStorage
    localStorage.setItem('selectedLat', lat);
    localStorage.setItem('selectedLon', lon);
    if (bbox) {
        localStorage.setItem('selectedBbox', bbox.join(','));
    }

    // Save for notifications
    saveLocationForNotifications(lat, lon, bbox, 'My Monitored Area');
    
    // Show confirmation to user
    showSelectionConfirmation(lat, lon);
}

// Load user's notification preferences
function loadNotificationPreferences() {
    const currentUser = localStorage.getItem('currentUser');
    if (!currentUser) return;
    
    fetch('/api/user/notifications/preferences')
        .then(response => response.json())
        .then(data => {
            console.log('🔔 Notification preferences:', data);
            // You can use these to show preferences in UI
        })
        .catch(error => {
            console.error('Error loading preferences:', error);
        });
}

// Call this when user logs in
function updateAuthUI() {
    const currentUser = localStorage.getItem('currentUser');
    console.log('🔄 updateAuthUI called, user:', currentUser);
    
    const guestSection = document.getElementById('user-guest');
    const loggedInSection = document.getElementById('user-loggedin');
    const usernameDisplay = document.getElementById('username-display');
    
    if (currentUser) {
        console.log('✅ Showing logged in state');
        if (guestSection) guestSection.style.display = 'none';
        if (loggedInSection) loggedInSection.style.display = 'block';
        if (usernameDisplay) usernameDisplay.textContent = currentUser;
        
        // Load user preferences when logged in
        loadNotificationPreferences();
    } else {
        console.log('❌ Showing guest state');
        if (guestSection) guestSection.style.display = 'block';
        if (loggedInSection) loggedInSection.style.display = 'none';
    }
}

// ==============================================
// 📢 NOTIFICATION FUNCTIONS
// ==============================================

function showMessage(message, type = 'info') {
    const messageDiv = document.createElement('div');
    messageDiv.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 15px 20px;
        border-radius: 8px;
        color: white;
        font-weight: bold;
        z-index: 10000;
        background: ${type === 'success' ? '#28a745' : type === 'error' ? '#dc3545' : '#17a2b8'};
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        animation: slideIn 0.3s ease-out;
    `;
    messageDiv.textContent = message;
    document.body.appendChild(messageDiv);

    setTimeout(() => {
        messageDiv.style.animation = 'slideOut 0.3s ease-in';
        setTimeout(() => {
            messageDiv.remove();
        }, 300);
    }, 3000);
}

// Add this CSS for animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    @keyframes slideOut {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }
`;
document.head.appendChild(style);

// ==============================================
// 🔐 AUTHENTICATION FUNCTIONS (MOVED TO HTML)
// ==============================================