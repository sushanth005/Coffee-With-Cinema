/**
 * Main Logic for Coffee-with-Cinema (SPA)
 */

console.log("main.js loaded");
const BACKEND_URL = "http://127.0.0.1:5000";

document.addEventListener('DOMContentLoaded', () => {

    // --- Elements ---
    const startBtn = document.getElementById('start-btn');
    const generateBtn = document.getElementById('generate-btn');
    const inputSection = document.getElementById('input-section');
    const resultsContainer = document.getElementById('results-container');
    const stickyNav = document.getElementById('sticky-nav');

    // Progress
    const progressContainer = document.getElementById('progress-container');
    const progressBar = document.getElementById('progress-bar');
    const progressText = document.getElementById('progress-text');

    // Inputs (Using safe selectors)
    const storyInput = document.getElementById('story-input');
    const genreSelect = document.getElementById('genre-select');
    const toneSelect = document.getElementById('tone-select');
    const langSelect = document.getElementById('language-select');
    const durSelect = document.getElementById('duration-select');

    // --- 1. Start Button ---
    if (startBtn) {
        startBtn.addEventListener('click', () => {
            // Basic check if input section exists
            if (inputSection) inputSection.scrollIntoView({ behavior: 'smooth', block: 'center' });
        });
    }

    // --- 2. Generate Button ---
    if (generateBtn) {
        generateBtn.addEventListener('click', async () => {
            const story = storyInput ? storyInput.value.trim() : "";

            if (!story) {
                alert("Please enter a story concept!");
                return;
            }

            // Start UI State
            generateBtn.disabled = true;
            generateBtn.innerHTML = '<div class="spinner"></div> Creating Universe...';
            progressContainer.style.display = 'block';
            resultsContainer.style.display = 'none';
            stickyNav.classList.remove('visible');

            // Progress Simulation
            let pct = 0;
            const interval = setInterval(() => {
                pct = Math.min(pct + 5, 90);
                progressBar.style.width = `${pct}%`;
            }, 200);

            try {
                // --- STEP A: Text Generation ---
                const payload = {
                    story: story,
                    genre: genreSelect.value,
                    tone: toneSelect.value,
                    language: langSelect.value,
                    duration: durSelect.value
                };

                console.log("Sending Generation Payload:", payload);
                const data = await api.generateContent(payload);

                console.log("Generation Success:", data);

                // Store project_id immediately
                if (data.project_id) {
                    localStorage.setItem(PROJECT_ID_KEY, data.project_id);
                }

                // --- STEP B: Render Text Content ---
                renderScreenplay(data.screenplay);
                renderCharacters(data.characters);
                renderSound(data.sound_design);
                renderShots(data.shot_list);

                // Persist Initial Data
                saveState(data);

                // Render Storyboard Placeholders (Prompts only initially)
                // Pass false for 'hasImages' so placeholders are shown
                renderStoryboard(data.storyboard_prompts || [], false);

                // --- STEP C: Reveal Results ---
                clearInterval(interval);
                progressBar.style.width = "100%";
                progressText.textContent = "Writing Complete. Developing Visuals...";

                resultsContainer.style.display = 'block';
                stickyNav.classList.add('visible');

                // Scroll to Screenplay
                scrollToSection('screenplay');

                // --- STEP D: Image Generation (Separate Step) ---
                // We call this asynchronously so users can read text while images load
                await generateImagesFlow();

                // Final Reset
                generateBtn.disabled = false;
                generateBtn.innerHTML = '<ion-icon name="refresh"></ion-icon> Regenerate';
                progressContainer.style.display = 'none';

            } catch (error) {
                clearInterval(interval);
                console.error("Critical Error:", error);
                alert(`Error: ${error.message}`);
                generateBtn.disabled = false;
                generateBtn.innerHTML = 'Try Again';
                progressContainer.style.display = 'none';
            }
        });
    }

    // --- 3. Navigation ---
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', () => {
            const target = link.getAttribute('data-target');
            if (target) scrollToSection(target);
        });
    });

    // --- 4. Export ---
    document.querySelectorAll('.download-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const fmt = btn.getAttribute('data-format');
            if (fmt) api.exportFile(fmt);
        });
    });

    // --- 5. Modal ---
    const modal = document.getElementById('image-modal');
    if (modal) {
        modal.addEventListener('click', (e) => {
            if (e.target === modal || e.target.id === 'modal-close-btn') {
                modal.classList.remove('active');
            }
        });
    }

    // --- 6. Budget Handlers ---
    const budgetSelect = document.getElementById('budget-total-select');
    const budgetCustom = document.getElementById('custom-budget-container');
    const genBudgetBtn = document.getElementById('generate-budget-btn');

    if (budgetSelect) {
        budgetSelect.addEventListener('change', () => {
            if (budgetSelect.value === 'custom') {
                budgetCustom.style.display = 'block';
            } else {
                budgetCustom.style.display = 'none';
            }
        });
    }

    if (genBudgetBtn) {
        genBudgetBtn.addEventListener('click', async () => {
            const saved = localStorage.getItem(STORAGE_KEY);
            if (!saved) {
                alert("Please generate a story first!");
                return;
            }
            const data = JSON.parse(saved);

            let total = budgetSelect.value;
            if (total === 'custom') {
                total = document.getElementById('custom-budget-input').value;
            }

            if (!total || total <= 0) {
                alert("Please select a valid budget amount.");
                return;
            }

            genBudgetBtn.disabled = true;
            genBudgetBtn.innerHTML = '<div class="spinner"></div> Calculating...';

            try {
                // Get story context from saved data or inputs (inputs are safer if session still active)
                // We'll use inputs where possible, falling back to data
                const story = document.getElementById('story-input').value || data.story || "A film project";
                const genre = document.getElementById('genre-select').value || data.genre || "General";

                const payload = {
                    story: story,
                    genre: genre,
                    total_budget: parseInt(total)
                };

                const budgetData = await api.generateBudget(payload);
                console.log("Budget Generated:", budgetData);

                renderBudget(budgetData);

                // Persist
                data.budget_breakdown = budgetData;
                saveState(data);

            } catch (e) {
                console.error("Budget Gen Error:", e);
                alert("Failed to generate budget.");
            } finally {
                genBudgetBtn.disabled = false;
                genBudgetBtn.innerHTML = '<ion-icon name="calculator-outline"></ion-icon> Generate Breakdown';
            }
        });
    }

    // --- 6. Persistence Load ---
    restoreState();

}); // End DOMContentLoaded


// --- Logic: Persistence ---

const STORAGE_KEY = 'coffee_cinema_project';
const PROJECT_ID_KEY = 'coffee_cinema_project_id';

function saveState(data) {
    if (!data) return;
    try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
        // Store project_id separately for easy access
        if (data.project_id) {
            localStorage.setItem(PROJECT_ID_KEY, data.project_id);
        }
        console.log("State saved to localStorage.");
    } catch (e) {
        console.error("Save state failed:", e);
    }
}

function restoreState() {
    const saved = localStorage.getItem(STORAGE_KEY);
    const resultsContainer = document.getElementById('results-container');
    const stickyNav = document.getElementById('sticky-nav');

    if (saved) {
        try {
            const data = JSON.parse(saved);
            console.log("Restoring project state...");

            if (resultsContainer) resultsContainer.style.display = 'block';
            if (stickyNav) stickyNav.classList.add('visible');

            // Render all sections
            if (data.screenplay) renderScreenplay(data.screenplay);
            if (data.characters) renderCharacters(data.characters);
            if (data.sound_design) renderSound(data.sound_design);
            if (data.shot_list) renderShots(data.shot_list);
            if (data.budget_breakdown) {
                renderBudget(data.budget_breakdown);
                // If budget exists, show results area (it's inside budget section which is always visible, but results container is hidden)
                // renderBudget handles visibility of #budget-results
            }

            // Load storyboard images from the latest project folder
            const projectId = localStorage.getItem(PROJECT_ID_KEY) || data.project_id;
            if (projectId) {
                loadStoryboardImages(projectId);
            } else {
                // Fallback to old behavior if no project_id
                const storyboardData = data.storyboard_images || data.storyboard_prompts || [];
                const hasImages = storyboardData.some(item => item.image_url);
                renderStoryboard(storyboardData, hasImages);
            }

        } catch (e) {
            console.error("Restore state failed:", e);
        }
    }
}


// --- Logic: Image Generation Flow ---
async function generateImagesFlow() {
    console.log("Starting visual generation...");
    const boardGrid = document.getElementById('storyboard-grid');
    if (boardGrid) {
        // Show loading state in grid
        const cards = boardGrid.querySelectorAll('.feature-card');
        cards.forEach(card => card.style.opacity = '0.5');
    }

    try {
        // Get project_id from localStorage
        const projectId = localStorage.getItem(PROJECT_ID_KEY);
        const result = await api.generateStoryboardImages(projectId);
        console.log("Visuals Generated:", result);

        if (result.project_id) {
            localStorage.setItem(PROJECT_ID_KEY, result.project_id);
        }

        if (result.storyboard) {
            renderStoryboard(result.storyboard, true);

            // Update persistence with new images and project_id
            const existing = localStorage.getItem(STORAGE_KEY);
            if (existing) {
                const data = JSON.parse(existing);
                data.storyboard_images = result.storyboard;
                data.project_id = result.project_id;
                saveState(data);
            }
        }
    } catch (e) {
        console.error("Image Gen Failed:", e);
        // Don't alert blocking error, just log
    }
}

// --- Logic: Load Storyboard Images from Project Folder ---
async function loadStoryboardImages(projectId) {
    console.log(`Loading storyboard images for project: ${projectId}`);
    try {
        const images = await api.listStoryboards(projectId);
        console.log("Loaded images:", images);

        if (images && images.length > 0) {
            // Transform the images array to match storyboard format
            const storyboardData = images.map((img, index) => {
                // Extract scene and shot from filename if possible
                const match = img.filename.match(/scene(\d+)_shot(\d+)/);
                const scene = match ? parseInt(match[1]) : index + 1;
                const shot = match ? parseInt(match[2]) : 1;

                return {
                    scene: scene,
                    shot: shot,
                    shot_number: shot,
                    title: `Scene ${scene} Shot ${shot}`,
                    image_url: img.url,
                    filename: img.filename
                };
            });

            renderStoryboard(storyboardData, true);
        } else {
            // No images yet, show placeholders
            const saved = localStorage.getItem(STORAGE_KEY);
            if (saved) {
                const data = JSON.parse(saved);
                const prompts = data.storyboard_prompts || [];
                renderStoryboard(prompts, false);
            }
        }
    } catch (e) {
        console.error("Failed to load storyboard images:", e);
        // Fallback to saved data
        const saved = localStorage.getItem(STORAGE_KEY);
        if (saved) {
            const data = JSON.parse(saved);
            const storyboardData = data.storyboard_images || data.storyboard_prompts || [];
            const hasImages = storyboardData.some(item => item.image_url);
            renderStoryboard(storyboardData, hasImages);
        }
    }
}

// --- Renderers ---

function renderScreenplay(content) {
    const el = document.getElementById('screenplay-content');
    if (el) el.textContent = typeof content === 'string' ? content : (content?.content || '');
}

function renderCharacters(list) {
    const grid = document.getElementById('characters-grid');
    if (!grid) return;
    grid.innerHTML = (list || []).map(c => `
        <div class="glass-panel hover-card">
            <h3 class="text-gradient">${c.name}</h3>
            <p style="color:var(--accent-blue); font-size:0.9rem;">${c.role} • ${c.age || 'N/A'}</p>
            <p style="color:#ddd; margin:10px 0;">${c.personality}</p>
            <div style="background:rgba(255,255,255,0.05); padding:8px; border-radius:6px; font-size:0.85rem;">
                <strong>Motivation:</strong> ${c.motivation}
            </div>
        </div>
    `).join('');
}

function renderSound(list) {
    const grid = document.getElementById('sound-grid');
    if (!grid) return;
    grid.innerHTML = (list || []).map(s => `
        <div class="glass-panel" style="display:flex; gap:15px; padding:15px; align-items:center;">
             <div style="background:var(--accent-purple); width:40px; height:40px; border-radius:50%; display:flex; align-items:center; justify-content:center;">
                <ion-icon name="musical-notes" style="color:white;"></ion-icon>
             </div>
             <div>
                <h4 style="margin:0;">Scene ${s.scene} - ${s.type}</h4>
                <p style="margin:0; color:#aaa; font-size:0.9rem;">${s.description}</p>
             </div>
        </div>
    `).join('');
}

function renderShots(list) {
    const tbody = document.getElementById('shot-list-body');
    if (!tbody) return;
    tbody.innerHTML = (list || []).map(s => `
        <tr>
            <td style="color:var(--accent-blue);">${s.size || s.shot_size}</td>
            <td>${s.angle || s.camera_angle}</td>
            <td>${s.description}</td>
        </tr>
    `).join('');
}

function renderStoryboard(list, hasImages) {
    const grid = document.getElementById('storyboard-grid');
    if (!grid) return;

    grid.innerHTML = (list || []).map(item => {
        // Backend now returns full absolute URL (http://127.0.0.1:5000/static/storyboards/...)
        // So we use it directly.
        let imgUrl = item.image_url;

        // Add cache buster if it's a real image
        if (imgUrl && !imgUrl.includes('placeholder')) {
            const sep = imgUrl.includes('?') ? '&' : '?';
            imgUrl += `${sep}t=${new Date().getTime()}`;
        }

        // Fallback for placeholder if no image exists yet
        if (!hasImages || !imgUrl) {
            imgUrl = `https://via.placeholder.com/600x337/101015/333?text=Generating+Scene+${item.scene}...`;
        }

        const safeDesc = (item.visual_prompt || item.prompt || "").replace(/"/g, '&quot;');

        return `
        <div class="glass-panel hover-card" style="padding:0; overflow:hidden; cursor:pointer;" onclick="openModal('${imgUrl}', '${safeDesc}')">
            <img src="${imgUrl}" style="width:100%; aspect-ratio:16/9; object-fit:cover;" onerror="this.src='https://via.placeholder.com/600x337/331010/fff?text=Image+Load+Error'">
            <div style="padding:15px;">
                <h4 style="font-size:0.9rem;">Scene ${item.scene} Shot ${item.shot}</h4>
                <p style="font-size:0.8rem; color:#888; overflow:hidden; white-space:nowrap; text-overflow:ellipsis;">
                    ${item.visual_prompt || item.prompt}
                </p>
            </div>
        </div>
        `;
    }).join('');
}

// --- Helpers ---

function scrollToSection(id) {
    const el = document.getElementById(id);
    if (el) {
        const y = el.getBoundingClientRect().top + window.pageYOffset - 80;
        window.scrollTo({ top: y, behavior: 'smooth' });

        document.querySelectorAll('.nav-link').forEach(l => {
            l.classList.remove('active');
            if (l.getAttribute('data-target') === id) l.classList.add('active');
        });
    }
}


function renderBudget(data) {
    if (!data) return;

    const results = document.getElementById('budget-results');
    const table = document.getElementById('budget-list');
    const chart = document.getElementById('budget-chart');
    const legend = document.getElementById('budget-legend');

    if (results) results.style.display = 'block';

    // Format currency (INR default)
    const fmt = (num) => {
        return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(num);
    };

    // Sort logic? Usually provided sorted by percent or category.
    const items = data.breakdown || [];

    // Render Table
    let html = `
        <div style="font-size:1.1rem; margin-bottom:15px; border-bottom:1px solid #333; padding-bottom:10px;">
            Total Estimated: <span class="text-gradient">${fmt(data.total)}</span>
        </div>
    `;

    // Colors for chart
    const colors = [
        '#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEEAD',
        '#D4A5A5', '#9B59B6', '#3498DB', '#E67E22', '#2ECC71', '#F1C40F'
    ];

    let conicSegments = [];
    let startDeg = 0;

    html += items.map((item, i) => {
        const color = colors[i % colors.length];

        // Chart Calc
        const deg = (item.percent / 100) * 360;
        conicSegments.push(`${color} ${startDeg}deg ${startDeg + deg}deg`);
        startDeg += deg;

        return `
        <div style="margin-bottom:15px;">
            <div style="display:flex; justify-content:space-between; margin-bottom:5px;">
                <span style="display:flex; align-items:center; gap:8px;">
                    <span style="width:10px; height:10px; background:${color}; border-radius:50%; display:inline-block;"></span>
                    ${item.category}
                </span>
                <span style="color:#fff;">${fmt(item.amount)}</span>
            </div>
            <div class="progress-container" style="height:6px;">
                <div class="progress-bar" style="width:${item.percent}%; background:${color};"></div>
            </div>
            <p style="font-size:0.75rem; color:#888; margin-top:3px;">${item.reason || ''}</p>
        </div>
        `;
    }).join('');

    if (table) table.innerHTML = html;

    // Render Chart
    if (chart) {
        chart.style.background = `conic-gradient(${conicSegments.join(', ')})`;
    }

    // Legend (simplified since table has colors)
    if (legend) {
        legend.innerHTML = items.map((item, i) =>
            `<span style="margin-right:10px; white-space:nowrap; display:inline-block;">
                <span style="color:${colors[i % colors.length]};">●</span> ${item.percent}%
            </span>`
        ).join(' ');
    }
}

function openModal(src, desc) {
    const m = document.getElementById('image-modal');
    if (!m) return;
    document.getElementById('modal-img').src = src;
    document.getElementById('modal-desc').textContent = desc;
    m.classList.add('active');
}

// Global scope
window.openModal = openModal;
// Ensure api is available via global scope if defined in api.js, otherwise rely on module scope

