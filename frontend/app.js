/**
 * SHL Assessment Recommender - Frontend Application
 */

// Configuration
const API_BASE_URL = 'http://localhost:8000';

// DOM Elements
const queryInput = document.getElementById('queryInput');
const searchBtn = document.getElementById('searchBtn');
const resultsSection = document.getElementById('resultsSection');
const resultsGrid = document.getElementById('resultsGrid');
const resultsCount = document.getElementById('resultsCount');
const errorSection = document.getElementById('errorSection');
const errorMessage = document.getElementById('errorMessage');
const retryBtn = document.getElementById('retryBtn');
const apiStatus = document.getElementById('apiStatus');
const sampleQueries = document.querySelectorAll('.sample-query');

// State
let isLoading = false;
let lastQuery = '';

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    checkApiHealth();
    setupEventListeners();
});

// Event Listeners
function setupEventListeners() {
    searchBtn.addEventListener('click', handleSearch);

    queryInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && e.ctrlKey) {
            handleSearch();
        }
    });

    retryBtn.addEventListener('click', handleSearch);

    sampleQueries.forEach(btn => {
        btn.addEventListener('click', () => {
            queryInput.value = btn.dataset.query;
            handleSearch();
        });
    });
}

// API Health Check
async function checkApiHealth() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        const data = await response.json();

        if (data.status === 'healthy') {
            apiStatus.classList.add('online');
            apiStatus.classList.remove('offline');
            apiStatus.querySelector('.status-text').textContent = 'API Online';
        } else {
            throw new Error('Unhealthy');
        }
    } catch (error) {
        apiStatus.classList.add('offline');
        apiStatus.classList.remove('online');
        apiStatus.querySelector('.status-text').textContent = 'API Offline';
    }
}

// Handle Search
async function handleSearch() {
    const query = queryInput.value.trim();

    if (!query) {
        showError('Please enter a job description or query');
        return;
    }

    if (isLoading) return;

    lastQuery = query;
    setLoading(true);
    hideError();
    hideResults();

    try {
        const response = await fetch(`${API_BASE_URL}/recommend`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ query }),
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || `HTTP ${response.status}`);
        }

        const data = await response.json();
        displayResults(data.recommended_assessments);

    } catch (error) {
        console.error('Search error:', error);
        showError(error.message || 'Failed to get recommendations');
    } finally {
        setLoading(false);
    }
}

// Display Results
function displayResults(assessments) {
    if (!assessments || assessments.length === 0) {
        showError('No matching assessments found for your query');
        return;
    }

    resultsGrid.innerHTML = assessments.map((assessment, index) =>
        createAssessmentCard(assessment, index)
    ).join('');

    resultsCount.textContent = `${assessments.length} result${assessments.length === 1 ? '' : 's'}`;
    resultsSection.style.display = 'block';

    // Animate cards
    const cards = resultsGrid.querySelectorAll('.assessment-card');
    cards.forEach((card, i) => {
        card.style.animationDelay = `${i * 0.1}s`;
    });
}

// Create Assessment Card
function createAssessmentCard(assessment, index) {
    const types = assessment.type || [];
    const typeTags = types.map(t => {
        const typeLabels = {
            'K': 'Knowledge & Skills',
            'P': 'Personality',
            'A': 'Ability',
            'B': 'Behavior',
            'S': 'Simulation'
        };
        return `<span class="card-tag type-${t.toLowerCase()}">${typeLabels[t] || t}</span>`;
    }).join('');

    const durationTag = assessment.duration
        ? `<span class="card-tag duration">⏱ ${assessment.duration}</span>`
        : '';

    return `
        <article class="assessment-card" style="animation: fadeIn 0.5s ease forwards; opacity: 0;">
            <div class="card-content">
                <h3 class="card-name">
                    <a href="${assessment.url}" target="_blank" rel="noopener">${assessment.name}</a>
                </h3>
                ${assessment.description ? `<p class="card-description">${truncate(assessment.description, 150)}</p>` : ''}
                <div class="card-meta">
                    ${typeTags}
                    ${durationTag}
                </div>
            </div>
            <div class="card-action">
                <a href="${assessment.url}" target="_blank" rel="noopener" class="view-button">View Details →</a>
            </div>
        </article>
    `;
}

// Utility Functions
function setLoading(loading) {
    isLoading = loading;
    searchBtn.disabled = loading;
    searchBtn.querySelector('.button-text').style.display = loading ? 'none' : 'inline';
    searchBtn.querySelector('.button-loading').style.display = loading ? 'inline-flex' : 'none';
}

function showError(message) {
    errorMessage.textContent = message;
    errorSection.style.display = 'block';
}

function hideError() {
    errorSection.style.display = 'none';
}

function hideResults() {
    resultsSection.style.display = 'none';
}

function truncate(text, maxLength) {
    if (!text || text.length <= maxLength) return text;
    return text.substring(0, maxLength).trim() + '...';
}

// Periodic health check
setInterval(checkApiHealth, 30000);
