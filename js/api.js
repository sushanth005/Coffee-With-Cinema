/**
 * API Service for Coffee-with-Cinema
 * Handles all backend communication.
 */

const API_BASE = "http://127.0.0.1:5000";
console.log("api.js loaded. Base URL:", API_BASE);

const api = {
    /**
     * Core fetch wrapper
     */
    async _request(endpoint, method = 'GET', body = null, isBlob = false) {
        const url = `${API_BASE}${endpoint}`;

        const options = {
            method,
            mode: 'cors',
            credentials: 'include', // Important for session cookies
            headers: {}
        };

        if (body) {
            options.body = JSON.stringify(body);
            options.headers['Content-Type'] = 'application/json';
        }

        try {
            console.log(`[API] ${method} ${url}`, body || '');
            const response = await fetch(url, options);

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.error || `Server Error: ${response.status}`);
            }

            if (isBlob) {
                return await response.blob();
            }

            return await response.json();
        } catch (error) {
            console.error(`[API Error] ${endpoint}:`, error);
            throw error;
        }
    },

    // --- Endpoints ---

    async generateContent(payload) {
        // Payload keys: story, genre, tone, duration, language
        return this._request('/generate', 'POST', payload);
    },

    async generateStoryboardImages(projectId = null) {
        const payload = projectId ? { project_id: projectId } : null;
        return this._request('/generate_storyboard_images', 'POST', payload);
    },

    async getScreenplay() { return this._request('/screenplay'); },
    async getCharacters() { return this._request('/characters'); },
    async getSoundDesign() { return this._request('/sound_design'); },
    async getShotList() { return this._request('/shot_list'); },
    async getStoryboard() { return this._request('/storyboard'); },
    async listStoryboards(projectId = null) {
        return this._request(projectId ? `/list_storyboards/${projectId}` : '/list_storyboards');
    },
    async generateBudget(payload) { return this._request('/generate_budget', 'POST', payload); },


    async exportFile(format) {
        try {
            console.log(`[Export] Starting ${format} export...`);

            // Make request expecting blob response
            const blob = await this._request(`/export/${format}`, 'POST', null, true);

            console.log(`[Export] Received blob:`, blob.type, blob.size, 'bytes');

            // Create download URL
            const url = window.URL.createObjectURL(blob);

            // Create temporary download link
            const a = document.createElement('a');
            a.href = url;
            a.download = `coffee_with_cinema_export.${format}`;
            a.style.display = 'none';

            // Trigger download
            document.body.appendChild(a);
            a.click();

            // Cleanup
            setTimeout(() => {
                window.URL.revokeObjectURL(url);
                document.body.removeChild(a);
                console.log(`[Export] ${format} download complete`);
            }, 100);

        } catch (e) {
            console.error(`[Export Error] ${format} export failed:`, e);
            alert(`Export failed: ${e.message}`);
        }
    }
};

window.api = api;
