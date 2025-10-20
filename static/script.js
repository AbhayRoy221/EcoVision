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

// Open recommendations with stored location
function openRecommendationsWithLocation() {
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

    // --- 1. SETUP MAP & RIVER PATH ---
    const map = L.map('map').setView([18.53, 73.84], 13);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '© OpenStreetMap'
    }).addTo(map);

    const riverLayer = L.polyline(
        [[18.58, 73.75], [18.54, 73.80], [18.53, 73.84], [18.51, 73.88], [18.52, 73.92]],
        { color: 'blue', weight: 5 }
    ).addTo(map);

    // --- 2. REUSABLE FUNCTION TO FETCH HISTORICAL DATA ---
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
        const year = yearInput.value;
        if (!year || year < 2025) {
            forecastResultDiv.innerHTML = `<p style="color: red;">Enter a future year.</p>`;
            return;
        }

        const trees = parseInt(treesSlider.value);
        forecastResultDiv.innerHTML = `<p>Getting prediction...</p>`;

        fetch(`http://127.0.0.1:5000/api/predict/rainfall/${year}?trees=${trees}`)
            .then(res => res.json())
            .then(data => {
                if (data.error) throw new Error(data.error);

                let html = `
                    <h4>Prediction for ${data.requested_year}:</h4>
                    <p><strong>Baseline Scenario:</strong> ${data.baseline_prediction_mm} mm</p>
                    <p><strong>With ${trees} Trees:</strong> ${data.intervention_prediction_mm} mm</p>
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

    // --- 6. TIMELAPSE LOGIC ---
    const timelapseBtn = document.getElementById('timelapse-btn'),
        mapContainer = document.getElementById('map');
    const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));

    timelapseBtn.addEventListener('click', async () => {
        if (!lastDrawnBounds) {
            alert("Please draw a box on the map to select an area first!");
            return;
        }
        try {
            timelapseBtn.disabled = true;
            timelapseBtn.textContent = 'Generating... (can take 30s)';
            const bboxString = `${lastDrawnBounds.getWest()},${lastDrawnBounds.getSouth()},${lastDrawnBounds.getEast()},${lastDrawnBounds.getNorth()}`;
            const res = await fetch(`http://127.0.0.1:5000/api/timelapse-data?bbox=${bboxString}`);
            const images = await res.json();
            if (res.status !== 200) throw new Error(images.error || 'Failed to fetch timelapse data.');

            const galleryDiv = document.getElementById('timelapse-gallery');

            // Directly show current and future side-by-side
            galleryDiv.innerHTML = `
    <div class="image-columns">
        <div>
            <h4>🌍 Current Condition</h4>
            <img src="http://127.0.0.1:5000/static/now_image.png?${Date.now()}" alt="Now Image">
        </div>
        <div>
            <h4>🚀 Future Projection</h4>
            <img src="http://127.0.0.1:5000/static/future_image.jpeg?${Date.now()}" alt="Future Image">
        </div>
    </div>
`;
            for (const image of images) {
                galleryDiv.innerHTML += `
        <div class="timelapse-view">
            <img src="${image.imageUrl}" alt="${image.label}">
            <h3>${image.label}</h3>
        </div>`;
                await sleep(2000);
            }

        } catch (err) {
            console.error("Timelapse Error:", err);
            mapContainer.innerHTML = `<p style="color: red;">Could not load timelapse.</p>`;
        } finally {
            timelapseBtn.disabled = false;
            timelapseBtn.textContent = 'Replay Timelapse';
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
document.addEventListener('DOMContentLoaded', function() {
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

function sendEcoBotMessage() {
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
    
    // Send to backend
    fetch('/api/eco-bot/chat', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            message: message,
            lat: parseFloat(lat),
            lon: parseFloat(lon)
        })
    })
    .then(response => response.json())
    .then(data => {
        removeTypingIndicator();
        addMessageToChat(data.response, 'bot', data.source);
    })
    .catch(error => {
        removeTypingIndicator();
        addMessageToChat("Sorry, I'm having trouble responding. Please try again.", 'bot', 'EcoBot');
        console.error('EcoBot error:', error);
    });
}

function addMessageToChat(message, sender, source = 'EcoBot') {
    const messagesContainer = document.getElementById('eco-bot-messages');
    
    const messageDiv = document.createElement('div');
    messageDiv.className = sender + '-message';
    messageDiv.style.marginBottom = '15px';
    messageDiv.style.textAlign = sender === 'user' ? 'right' : 'left';
    
    const bubbleStyle = sender === 'user' 
        ? 'background: #007bff; color: white; border-radius: 15px; border-top-right-radius: 5px;'
        : 'background: white; color: #333; border-radius: 15px; border-top-left-radius: 5px;';
    
    messageDiv.innerHTML = `
        <div style="${bubbleStyle} padding: 10px 15px; max-width: 80%; display: inline-block; box-shadow: 0 2px 5px rgba(0,0,0,0.1);">
            ${sender === 'bot' ? `<strong>🌿 ${source}:</strong> ` : ''}${message}
        </div>
        <br>
        <small style="color: #666; font-size: 0.8em; margin-${sender === 'user' ? 'right: 10px;' : 'left: 10px;'}">
            ${new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}
        </small>
    `;
    
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function showTypingIndicator() {
    const messagesContainer = document.getElementById('eco-bot-messages');
    
    const typingDiv = document.createElement('div');
    typingDiv.id = 'typing-indicator';
    typingDiv.style.marginBottom = '15px';
    typingDiv.style.textAlign = 'left';
    
    typingDiv.innerHTML = `
        <div style="background: white; padding: 10px 15px; border-radius: 15px; border-top-left-radius: 5px; max-width: 80%; display: inline-block; box-shadow: 0 2px 5px rgba(0,0,0,0.1);">
            <strong>🌿 EcoBot:</strong> 
            <span class="typing-dots">
                <span>.</span><span>.</span><span>.</span>
            </span>
        </div>
    `;
    
    messagesContainer.appendChild(typingDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function removeTypingIndicator() {
    const typingIndicator = document.getElementById('typing-indicator');
    if (typingIndicator) {
        typingIndicator.remove();
    }
}

// Quick question buttons
function askQuickQuestion(question) {
    document.getElementById('eco-bot-input').value = question;
    sendEcoBotMessage();
}