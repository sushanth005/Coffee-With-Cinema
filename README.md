# ☕ Coffee-with-Cinema: AI Storyboard & Script Generator

A powerful AI-driven web application that transforms story concepts into complete film production packages, including screenplays, character profiles, shot lists, sound design, and cinematic storyboard images.

## ✨ Features

- **🎬 AI Script Generation**: Generate complete screenplays with professional formatting
- **👥 Character Development**: Automatic character profiles with motivations and arcs
- **🎵 Sound Design**: Scene-by-scene audio recommendations (music, SFX, ambience)
- **📸 Shot List**: Detailed camera angles, shot sizes, and compositions
- **🖼️ AI Storyboard Images**: Generate cinematic storyboard frames using Stable Diffusion
- **💰 Budget Breakdown**: AI-powered budget allocation across production categories
- **📁 Project Organization**: Unique folder system for each storyboard generation
- **💾 Persistent State**: Auto-save with localStorage for seamless workflow
- **📤 Export Options**: Export to PDF, DOCX, and TXT formats
- **🎨 Modern UI**: Dark-themed, cinematic interface with smooth animations

## 🛠️ Tech Stack

### Backend
- **Flask** - Python web framework
- **Groq API** - LLM for script and content generation (Llama 3.3 70B)
- **HuggingFace** - Stable Diffusion for image generation
- **ReportLab** - PDF generation
- **python-docx** - DOCX export

### Frontend
- **HTML5** - Semantic markup
- **CSS3** - Custom styling with glassmorphism effects
- **Vanilla JavaScript** - No frameworks, pure ES6+
- **Ionicons** - Icon library

### Storage
- **localStorage** - Client-side state persistence
- **Flask Sessions** - Server-side session management
- **File System** - Project-based storyboard organization

## 📂 Folder Structure

```
coffee_with_cinema/
│
├── app.py                      # Flask backend server
├── requirements.txt            # Python dependencies
├── .env                        # Environment variables (not in repo)
├── README.md                   # This file
├── .gitignore                  # Git ignore rules
│
├── index.html                  # Main landing page
├── dashboard.html              # Project dashboard
├── screenplay.html             # Screenplay viewer
├── characters.html             # Character profiles
├── sound.html                  # Sound design
├── shots.html                  # Shot list
├── storyboard.html             # Storyboard viewer
├── export.html                 # Export options
├── story.html                  # Story input
│
├── css/
│   ├── style.css               # Main styles
│   └── dashboard.css           # Dashboard-specific styles
│
├── js/
│   ├── api.js                  # API service layer
│   └── main.js                 # Frontend logic
│
└── static/
    └── storyboards/            # Generated storyboard images
        ├── project_20260207_102530_a3f2b1/
        │   ├── scene1_shot1_<uuid>.png
        │   └── ...
        └── project_20260207_103045_c7d8e2/
            └── ...
```

## 🚀 Setup Instructions

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)
- A code editor (VS Code recommended)
- Live Server extension (for frontend) or any HTTP server

### 1. Clone the Repository
```bash
git clone <repository-url>
cd coffee_with_cinema
```

### 2. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the root directory:

```env
# Required API Keys
GROQ_API_KEY=your_groq_api_key_here
HF_API_KEY=your_huggingface_api_key_here

# Optional
SECRET_KEY=your_flask_secret_key_here
```

**How to get API keys:**
- **Groq API Key**: Sign up at [https://console.groq.com](https://console.groq.com)
- **HuggingFace API Key**: Sign up at [https://huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)

### 4. Run the Backend Server
```bash
python app.py
```

The Flask server will start on `http://127.0.0.1:5000`

### 5. Run the Frontend

**Option A: Using Live Server (VS Code)**
1. Install "Live Server" extension in VS Code
2. Right-click `index.html`
3. Select "Open with Live Server"
4. Opens at `http://127.0.0.1:5500` (or similar)

**Option B: Using Python HTTP Server**
```bash
# In a new terminal
python -m http.server 8000
```
Then open `http://127.0.0.1:8000/index.html`

### 6. Start Creating! 🎬
1. Open the frontend URL in your browser
2. Enter a story concept
3. Click "Generate Magic"
4. Explore the generated screenplay, characters, and storyboards

## 🔌 API Endpoints

### Content Generation
- `POST /generate` - Generate complete film package (screenplay, characters, etc.)
- `POST /generate_storyboard_images` - Generate AI storyboard images
- `POST /generate_budget` - Generate budget breakdown

### Data Retrieval
- `GET /screenplay` - Get screenplay content
- `GET /characters` - Get character profiles
- `GET /sound_design` - Get sound design recommendations
- `GET /shot_list` - Get shot list
- `GET /storyboard` - Get storyboard data

### Storyboard Management
- `GET /list_storyboards` - List images from latest project
- `GET /list_storyboards/<project_id>` - List images from specific project
- `GET /static/storyboards/<path>` - Serve storyboard images

### Export
- `POST /export/pdf` - Export to PDF
- `POST /export/docx` - Export to DOCX
- `POST /export/txt` - Export to TXT

### Utility
- `GET /health` - Health check
- `GET /debug_storyboards` - Debug storyboard directory

## 📁 Storyboard Folder System

Each time you click "Generate Magic", the system creates a unique project folder:

### Folder Naming Convention
```
project_YYYYMMDD_HHMMSS_<6-char-uuid>
Example: project_20260207_102530_a3f2b1
```

### Image Naming Convention
```
scene<N>_shot<M>_<uuid>.png
Example: scene1_shot1_abc123def456.png
```

### How It Works
1. **Generation**: New folder created in `static/storyboards/`
2. **Storage**: All images saved to that project folder
3. **Persistence**: `project_id` stored in localStorage
4. **Restoration**: On page refresh, images loaded from correct folder
5. **History**: Old project folders are preserved (not deleted)

### Benefits
- ✅ No mixing of images from different projects
- ✅ Easy to manage multiple story versions
- ✅ Complete project history preserved
- ✅ Images persist after page refresh
- ✅ Clean organization

## 🎯 Usage Example

```javascript
// Example API call from frontend
const response = await api.generateContent({
  story: "A detective discovers a hidden world beneath the city",
  genre: "Mystery",
  tone: "Dark",
  duration: "Feature Film",
  language: "English"
});

// Response includes:
// - project_id: "project_20260207_102530_a3f2b1"
// - screenplay: "EXT. CITY STREET - NIGHT..."
// - characters: [{name: "Detective Sarah", ...}]
// - storyboard_prompts: [{scene: 1, visual_prompt: "..."}]
```

## 🔧 Configuration

### Backend Configuration (app.py)
```python
MODEL_NAME = "llama-3.3-70b-versatile"  # Groq LLM model
HF_MODEL_URL = "stabilityai/stable-diffusion-xl-base-1.0"  # Image model
```

### CORS Origins (app.py)
Add your frontend URL to the CORS configuration:
```python
CORS(app, supports_credentials=True, resources={r"/*": {"origins": [
    "http://127.0.0.1:5500",
    "http://localhost:5500",
    # Add your URLs here
]}})
```

## 🐛 Troubleshooting

### Images not generating?
- Check your `HF_API_KEY` in `.env`
- Verify HuggingFace API quota
- Check backend console for error messages

### CORS errors?
- Ensure frontend URL is in CORS origins list
- Check that `credentials: 'include'` is set in API calls

### Images not persisting after refresh?
- Check browser localStorage for `coffee_cinema_project_id`
- Verify project folder exists in `static/storyboards/`
- Clear browser cache and try again

### Backend not starting?
- Verify all dependencies installed: `pip install -r requirements.txt`
- Check `.env` file exists with required keys
- Ensure port 5000 is not in use

### PDF/Export not downloading?
- Check browser console for export errors
- Verify `static/exports/` folder exists (created automatically)
- Ensure popup blocker is not blocking downloads
- Try a different browser (Chrome/Edge recommended)


## 🚀 Future Improvements

- [ ] **Multi-language Support**: Generate scripts in multiple languages
- [ ] **Collaborative Editing**: Real-time collaboration features
- [ ] **Advanced Export**: Final Draft (.fdx) format support
- [ ] **Video Preview**: Animatic generation from storyboards
- [ ] **Cloud Storage**: Integration with Google Drive/Dropbox
- [ ] **User Authentication**: User accounts and project management
- [ ] **Template Library**: Pre-built story templates and genres
- [ ] **AI Voice-over**: Text-to-speech for screenplay reading
- [ ] **Scene Breakdown**: Automatic scene scheduling and breakdown sheets
- [ ] **Cost Estimation**: Real-time budget tracking and optimization
- [ ] **Mobile App**: Native iOS/Android applications
- [ ] **API Rate Limiting**: Implement rate limiting for production
- [ ] **Database Integration**: PostgreSQL/MongoDB for project storage
- [ ] **WebSocket Support**: Real-time generation progress updates

## 👨‍💻 Author

**Coffee-with-Cinema Team**
- AI-powered filmmaking tools for creators
- Built with ❤️ using Flask, Groq, and HuggingFace

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **Groq** - For lightning-fast LLM inference
- **HuggingFace** - For Stable Diffusion image generation
- **Flask** - For the robust web framework
- **Ionicons** - For beautiful icons

---

**Made for filmmakers, by filmmakers** 🎬✨

For issues or feature requests, please open an issue on GitHub.
