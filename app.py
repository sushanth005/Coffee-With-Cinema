import os
import io
import json
import zipfile
import requests
import uuid
import time
from datetime import datetime
from flask import Flask, request, jsonify, session, send_file, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
from groq import Groq

# Export Libraries
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from docx import Document

# -------------------------------------------------------
# CONFIG
# -------------------------------------------------------
load_dotenv()

MODEL_NAME = "llama-3.3-70b-versatile"
# Fallback/Primary URLs defined in logic, but keeping this constant for reference
HF_MODEL_URL = "https://router.huggingface.co/hf-inference/models/runwayml/stable-diffusion-v1-5"
HF_API_KEY = os.getenv("HF_API_KEY")

# 1. Initialize Flask App BEFORE CORS
app = Flask(__name__, static_folder="static")
app.secret_key = os.getenv("SECRET_KEY", "fallback-secret-key")

# 2. Enable CORS with correct origin for credentials
CORS(app, supports_credentials=True, resources={r"/*": {"origins": [
    "http://127.0.0.1:5500", "http://localhost:5500",
    "http://127.0.0.1:5501", "http://localhost:5501",
    "http://127.0.0.1:3000", "http://localhost:3000",
    "http://127.0.0.1:8080", "http://localhost:8080",
    "http://127.0.0.1:8000", "http://localhost:8000"
]}})

# 3. Initialize Groq
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# 4. Ensure Directories
os.makedirs("static/storyboards", exist_ok=True)


# -------------------------------------------------------
# HELPER FUNCTIONS
# -------------------------------------------------------

def generate_cinema_data(payload):
    story = payload.get('story', '')
    genre = payload.get('genre', 'Drama')
    tone = payload.get('tone', 'Serious')
    duration = payload.get('duration', 'Short Film')

    # Enhanced Cinematic Prompt
    prompt = f"""
    You are a professional Screenwriter and Director AI.

    Generate a complete film production package for the following idea:
    STORY: {story}
    GENRE: {genre}
    TONE: {tone}
    FORMAT: {duration}

    Return ONLY valid JSON with this EXACT structure:
    {{
        "title": "Movie Title",
        "logline": "One sentence summary",
        "synopsis": "Full story summary (1 paragraph)",
        "screenplay": "EXT. LOCATION - DAY\\n\\nAction lines...",
        "characters": [
            {{ "name": "Name", "age": "30s", "role": "Protagonist", "personality": "...", "motivation": "...", "arc": "..." }}
        ],
        "sound_design": [
            {{ "scene": 1, "type": "Music/SFX/Ambience", "description": "..." }}
        ],
        "shot_list": [
            {{ "scene": 1, "shot_number": 1, "size": "Wide Shot", "angle": "High Angle", "description": "..." }}
        ],
        "storyboard_prompts": [
            {{ "scene": 1, "shot": 1, "visual_prompt": "Cinematic shot of [Subject], [Action], [Lighting], [Camera Angle], [Lens Choice], hyper-realistic, 8k, movie still", "caption": "Action description" }}
        ]
    }}
    """

    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": "You are a JSON-only API. Output ONLY raw JSON."},
                {"role": "user", "content": prompt}
            ],
            model=MODEL_NAME,
            temperature=0.7,
            max_tokens=6000,
            top_p=1,
            stream=False,
            response_format={"type": "json_object"}
        )

        content = chat_completion.choices[0].message.content
        return json.loads(content)

    except Exception as e:
        print("LLM Error:", e)
        return None


def generate_budget_data(payload):
    story = payload.get('story', '')
    genre = payload.get('genre', 'General')
    total = payload.get('total_budget', 100000)
    
    # Fallback structure
    default_breakdown = [
        {"category": "Pre-Production", "percent": 10},
        {"category": "Cast", "percent": 15},
        {"category": "Crew", "percent": 15},
        {"category": "Equipment & Camera", "percent": 10},
        {"category": "Locations & Set Design", "percent": 10},
        {"category": "Costume & Makeup", "percent": 5},
        {"category": "VFX / CGI", "percent": 5},
        {"category": "Sound Design & Music", "percent": 10},
        {"category": "Editing & Post Production", "percent": 15},
        {"category": "Marketing & Distribution", "percent": 3},
        {"category": "Contingency", "percent": 2}
    ]

    prompt = f"""
    You are an expert Film Producer. Create a detailed budget breakdown for a {genre} film.
    Story Concept: {story}
    Total Budget: {total}
    
    Required Categories:
    Pre-Production, Cast, Crew, Equipment & Camera, Locations & Set Design, 
    Costume & Makeup, VFX / CGI, Sound Design & Music, Editing & Post Production, 
    Marketing & Distribution, Contingency.

    Return ONLY valid JSON:
    {{
        "total": {total},
        "breakdown": [
            {{ "category": "Category Name", "percent": 10, "amount": 1000, "reason": "Brief justification" }}
        ]
    }}
    Ensure percentages sum to 100.
    """

    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": "You are a JSON-only API. Output ONLY raw JSON."},
                {"role": "user", "content": prompt}
            ],
            model=MODEL_NAME,
            temperature=0.5,
            max_tokens=2000,
            response_format={"type": "json_object"}
        )
        content = chat_completion.choices[0].message.content
        return json.loads(content)
    except Exception as e:
        print(f"Budget Gen Failed: {e}. Using fallback.")
        # Calculate fallback
        try:
            total_val = float(str(total).replace(',', '').replace('₹', '').replace('$', ''))
        except:
            total_val = 100000

        breakdown = []
        for item in default_breakdown:
            amt = (item["percent"] / 100) * total_val
            breakdown.append({
                "category": item["category"],
                "percent": item["percent"],
                "amount": amt,
                "reason": "Standard industry allocation"
            })
        
        return {"total": total_val, "breakdown": breakdown}


def get_session_data(key=None):
    project = session.get("current_project")
    if not project:
        return None
    if key:
        return project.get(key)
    return project

def generate_image_with_fallback(prompt: str):
    """
    Tries valid models in order. Returns image bytes or raises Exception.
    """
    models = [
        "https://router.huggingface.co/hf-inference/models/stabilityai/stable-diffusion-xl-base-1.0",
        "https://router.huggingface.co/hf-inference/models/runwayml/stable-diffusion-v1-5",
        "https://router.huggingface.co/hf-inference/models/stabilityai/stable-diffusion-2-1"
    ]

    if not HF_API_KEY:
        raise Exception("Configuration Error: HF_API_KEY is missing.")

    headers = {"Authorization": f"Bearer {HF_API_KEY}"}
    payload = {"inputs": prompt}

    for model_url in models:
        print(f"🎨 Trying Model: {model_url.split('/')[-2]}/{model_url.split('/')[-1]}...")
        
        try:
            # Increased timeout for safety
            response = requests.post(model_url, headers=headers, json=payload, timeout=120)
            
            print(f"   Status Code: {response.status_code}")
            
            if response.status_code != 200:
                print(f"   ⚠️ Error Response: {response.text}")
                # Specific handling for loading/rate limits
                if response.status_code in [503, 429]:
                    print("   ⏳ Model busy, trying fallback...")
                    continue
                if response.status_code == 401:
                    print("   ❌ Authentication Failed (401)")
                    break 
                continue

            content_type = response.headers.get("content-type", "").lower()
            
            # Check for JSON error disguised as 200 OK
            if "application/json" in content_type:
                try:
                    error_json = response.json()
                    print(f"   ❌ JSON in 200 response: {error_json}")
                except:
                    pass
                continue

            if "image" not in content_type:
                print(f"   ❌ Unexpected Content-Type: {content_type}")
                continue

            print("   ✅ Image Generated Successfully.")
            return response.content

        except Exception as e:
            print(f"   ❌ Exception: {e}")
            continue

    raise Exception("All image models failed or returned invalid data.")


# -------------------------------------------------------
# ROUTES
# -------------------------------------------------------

# -------------------------------------------------------
# ROUTES
# -------------------------------------------------------

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Coffee-with-Cinema Backend Running",
        "routes": [
            "/health", "/generate", "/screenplay", "/characters", 
            "/sound_design", "/shot_list", "/storyboard", 
            "/generate_storyboard_images", "/export/pdf", "/debug_storyboards",
            "/list_storyboards"
        ]
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "message": "Cinema Engine Online"})


@app.route("/generate", methods=["POST"])
def generate():
    data = request.json
    if not data or "story" not in data:
        return jsonify({"error": "No story provided"}), 400

    print(f"📝 generating script for: {data.get('story')[:50]}...")

    result = generate_cinema_data(data)
    if not result:
        return jsonify({"error": "Failed to generate content from AI."}), 500

    # Create unique project ID
    project_id = f"project_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
    result["project_id"] = project_id
    
    # Store user input parameters for PDF export
    result["genre"] = data.get("genre", "Drama")
    result["tone"] = data.get("tone", "Serious")
    result["duration"] = data.get("duration", "Short Film")
    result["language"] = data.get("language", "English")
    
    # Create project directory
    project_dir = os.path.join(app.root_path, "static", "storyboards", project_id)
    os.makedirs(project_dir, exist_ok=True)

    session["current_project"] = result

    return jsonify({
        "status": "success",
        "project_id": project_id,
        "title": result.get("title"),
        "screenplay": result.get("screenplay"),
        "characters": result.get("characters"),
        "sound_design": result.get("sound_design"),
        "shot_list": result.get("shot_list"),
        "storyboard_prompts": result.get("storyboard_prompts")
    })

# --- DATA GETTERS ---
@app.route("/screenplay", methods=["GET"])
def get_screenplay():
    data = get_session_data("screenplay")
    return jsonify({"content": data}) if data else (jsonify({"error": "No data"}), 404)

@app.route("/characters", methods=["GET"])
def get_characters():
    return jsonify(get_session_data("characters") or [])

@app.route("/sound_design", methods=["GET"])
def get_sound_design():
    return jsonify(get_session_data("sound_design") or [])

@app.route("/shot_list", methods=["GET"])
def get_shot_list():
    return jsonify(get_session_data("shot_list") or [])

@app.route("/storyboard", methods=["GET"])
def get_storyboard():
    project = get_session_data()
    if not project:
        return jsonify([])
    
    if "storyboard_images" in project:
        return jsonify(project["storyboard_images"])
    
    prompts = project.get("storyboard_prompts", [])
    mapped = [{"scene": p["scene"], "shot": p["shot"], "prompt": p["visual_prompt"], "image_url": None} for p in prompts]
    return jsonify(mapped)


@app.route("/generate_storyboard_images", methods=["POST"])
def generate_storyboard_images():
    """
    Generates images via HuggingFace with fallback strategies.
    Saves to absolute file paths and returns absolute URLs.
    """
    data = request.json
    # Allow passing project_id via request for robustness, fallback to session
    req_project_id = data.get("project_id") if data else None
    
    project = get_session_data()
    if not project:
        return jsonify({"error": "No project found. Generate script first."}), 400

    # Ensure project_id exists in session if not already
    if "project_id" not in project:
        if req_project_id:
            project["project_id"] = req_project_id
        else:
            # Fallback for old sessions
            project["project_id"] = f"project_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
            session["current_project"] = project

    project_id = project["project_id"]
    prompts = project.get("storyboard_prompts", [])
    if not prompts:
        return jsonify({"error": "No storyboard prompts found."}), 400

    print(f"🖼️ Starting Batch Image Generation for {project_id}...")
    
    # Use absolute path for safety
    save_dir = os.path.join(app.root_path, "static", "storyboards", project_id)
    os.makedirs(save_dir, exist_ok=True)

    updated_storyboard = []
    generated_images_list = []
    
    # Process first 4 shots
    for i, p in enumerate(prompts[:4], start=1):
        scene_num = p.get('scene', i)
        shot_num = p.get('shot', 1)
        prompt_text = p.get("visual_prompt", f"Cinematic film still, scene {scene_num}")

        unique_id = uuid.uuid4().hex
        filename = f"scene{scene_num}_shot{shot_num}_{unique_id}.png"
        filepath = os.path.join(save_dir, filename)
        
        # Use request.host_url to get dynamic base URL
        # e.g. http://127.0.0.1:5000/
        base_url = request.host_url.rstrip("/")
        image_url = f"{base_url}/static/storyboards/{project_id}/{filename}"

        try:
            image_bytes = generate_image_with_fallback(prompt_text)
            
            with open(filepath, "wb") as f:
                f.write(image_bytes)
            
            print(f"   ✅ Saved: {filename}")

            entry = {
                "scene": scene_num,
                "shot": shot_num,
                "shot_number": shot_num,
                "title": f"Scene {scene_num} Shot {shot_num}",
                "prompt": prompt_text,
                "filename": filename,
                "image_url": image_url
            }
            updated_storyboard.append(entry)
            generated_images_list.append(entry)

        except Exception as e:
            print(f"❌ Failed scene {scene_num}: {e}")
            updated_storyboard.append({
                "scene": scene_num,
                "shot": shot_num,
                "shot_number": shot_num,
                "title": f"Scene {scene_num} Shot {shot_num}",
                "prompt": prompt_text,
                "image_url": None, 
                "error": str(e)
            })

    project["storyboard_images"] = updated_storyboard
    session["current_project"] = project
    print("✨ Generation Complete.")

    # Add cache-busting timestamp to all URLs
    timestamp = int(time.time() * 1000)
    for img in generated_images_list:
        if img.get("image_url"):
            img["image_url"] = f"{img['image_url']}?t={timestamp}"

    return jsonify({
        "success": True, 
        "project_id": project_id,
        "images": generated_images_list, 
        "storyboard": updated_storyboard
    })

@app.route("/debug_storyboards", methods=["GET"])
def debug_storyboards():
    try:
        debug_dir = os.path.join(app.root_path, "static", "storyboards")
        if not os.path.exists(debug_dir):
            return jsonify({"error": "Dir missing", "files": []})
        return jsonify({"path": debug_dir, "files": os.listdir(debug_dir)})
    except Exception as e:
        return jsonify({"error": str(e)})

@app.route('/list_storyboards', methods=['GET'])
@app.route('/list_storyboards/<project_id>', methods=['GET'])
def list_storyboards(project_id=None):
    try:
        base_dir = os.path.join(app.root_path, "static", "storyboards")
        
        # If no project_id provided, try to find the most recent folder
        if not project_id:
            # List all subdirectories
            subdirs = [d for d in os.listdir(base_dir) if os.path.isdir(os.path.join(base_dir, d))]
            if not subdirs:
                # Fallback to root scan (for old images)
                directory = base_dir
            else:
                # Get most recent folder
                subdirs.sort(reverse=True) # Sorts by name YYYYMMDD... descending
                project_id = subdirs[0]
                directory = os.path.join(base_dir, project_id)
        else:
            directory = os.path.join(base_dir, project_id)

        if not os.path.exists(directory):
            return jsonify([])
            
        files = [f for f in os.listdir(directory) if f.endswith(('.png', '.jpg', '.jpeg'))]
        files.sort()
        
        # Construct URLs
        base_url = request.host_url.rstrip('/') 
        images = []
        
        # Determine URL path segment
        path_segment = f"{project_id}/" if project_id and directory != base_dir else ""
        
        for f in files:
            images.append({
                "filename": f,
                "url": f"{base_url}/static/storyboards/{path_segment}{f}"
            })
        return jsonify(images)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/generate_budget", methods=["POST"])
def generate_budget():
    data = request.json
    if not data:
        return jsonify({"error": "No data"}), 400

    result = generate_budget_data(data)
    if not result:
        return jsonify({"error": "Failed"}), 500

    return jsonify(result)

@app.route('/static/storyboards/<path:filename>')
def serve_storyboard_image(filename):
    return send_from_directory(os.path.join(app.root_path, 'static', 'storyboards'), filename)

@app.route("/export/<format_type>", methods=["POST"])
def export_file(format_type):
    """
    Export project data to PDF, DOCX, or TXT format.
    Returns file for download with proper headers.
    """
    try:
        project = get_session_data()
        if not project:
            return jsonify({"error": "No project data found. Please generate a script first."}), 400
        
        # Extract project data
        title = project.get("title", "Untitled Project")
        screenplay = project.get("screenplay", "")
        characters = project.get("characters", [])
        sound_design = project.get("sound_design", [])
        shot_list = project.get("shot_list", [])
        
        # Create exports directory
        exports_dir = os.path.join(app.root_path, "static", "exports")
        os.makedirs(exports_dir, exist_ok=True)
        
        # Generate unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_title = safe_title[:30] if safe_title else "Project"
        
        if format_type == "pdf":
            filename = f"{safe_title}_{timestamp}.pdf"
            filepath = os.path.join(exports_dir, filename)
            
            # Generate comprehensive PDF
            from reportlab.lib import colors
            from reportlab.lib.units import inch
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image as RLImage
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
            
            # Create PDF document
            doc = SimpleDocTemplate(filepath, pagesize=letter,
                                   rightMargin=50, leftMargin=50,
                                   topMargin=50, bottomMargin=50)
            
            # Container for PDF elements
            story_elements = []
            styles = getSampleStyleSheet()
            
            # Custom styles
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#1a1a1a'),
                spaceAfter=30,
                alignment=TA_CENTER,
                fontName='Helvetica-Bold'
            )
            
            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=16,
                textColor=colors.HexColor('#333333'),
                spaceAfter=12,
                spaceBefore=20,
                fontName='Helvetica-Bold'
            )
            
            subheading_style = ParagraphStyle(
                'CustomSubHeading',
                parent=styles['Heading3'],
                fontSize=12,
                textColor=colors.HexColor('#555555'),
                spaceAfter=8,
                fontName='Helvetica-Bold'
            )
            
            body_style = ParagraphStyle(
                'CustomBody',
                parent=styles['BodyText'],
                fontSize=10,
                textColor=colors.HexColor('#000000'),
                spaceAfter=6,
                alignment=TA_JUSTIFY
            )
            
            # ===== TITLE PAGE =====
            story_elements.append(Spacer(1, 1*inch))
            story_elements.append(Paragraph(title, title_style))
            
            # Logline
            logline = project.get("logline", "")
            if logline:
                story_elements.append(Paragraph(f"<i>{logline}</i>", body_style))
                story_elements.append(Spacer(1, 0.3*inch))
            
            # Synopsis
            synopsis = project.get("synopsis", "")
            if synopsis:
                story_elements.append(Paragraph("Synopsis", heading_style))
                story_elements.append(Paragraph(synopsis, body_style))
                story_elements.append(Spacer(1, 0.2*inch))
            
            # Project metadata table
            metadata_data = []
            genre = project.get("genre", "N/A")
            tone = project.get("tone", "N/A")
            duration = project.get("duration", "N/A")
            language = project.get("language", "English")
            
            metadata_data.append(["Genre:", genre, "Tone:", tone])
            metadata_data.append(["Format:", duration, "Language:", language])
            
            metadata_table = Table(metadata_data, colWidths=[1.2*inch, 2*inch, 1.2*inch, 2*inch])
            metadata_table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#333333')),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ]))
            story_elements.append(metadata_table)
            story_elements.append(PageBreak())
            
            # ===== CHARACTERS SECTION =====
            if characters:
                story_elements.append(Paragraph("Characters", heading_style))
                story_elements.append(Spacer(1, 0.1*inch))
                
                for char in characters:
                    char_name = char.get('name', 'Unknown')
                    char_role = char.get('role', 'N/A')
                    char_age = char.get('age', 'N/A')
                    char_personality = char.get('personality', '')
                    char_motivation = char.get('motivation', '')
                    char_arc = char.get('arc', '')
                    
                    story_elements.append(Paragraph(f"<b>{char_name}</b> - {char_role} ({char_age})", subheading_style))
                    
                    if char_personality:
                        story_elements.append(Paragraph(f"<b>Personality:</b> {char_personality}", body_style))
                    if char_motivation:
                        story_elements.append(Paragraph(f"<b>Motivation:</b> {char_motivation}", body_style))
                    if char_arc:
                        story_elements.append(Paragraph(f"<b>Arc:</b> {char_arc}", body_style))
                    
                    story_elements.append(Spacer(1, 0.15*inch))
                
                story_elements.append(PageBreak())
            
            # ===== SCREENPLAY SECTION =====
            if screenplay:
                story_elements.append(Paragraph("Screenplay", heading_style))
                story_elements.append(Spacer(1, 0.1*inch))
                
                screenplay_style = ParagraphStyle(
                    'Screenplay',
                    parent=styles['Code'],
                    fontSize=9,
                    fontName='Courier',
                    leftIndent=20,
                    spaceAfter=4
                )
                
                for line in screenplay.split('\n'):
                    if line.strip():
                        story_elements.append(Paragraph(line.replace('<', '&lt;').replace('>', '&gt;'), screenplay_style))
                    else:
                        story_elements.append(Spacer(1, 0.05*inch))
                
                story_elements.append(PageBreak())
            
            # ===== STORYBOARD IMAGES SECTION =====
            project_id = project.get("project_id", "")
            storyboard_images = project.get("storyboard_images", [])
            
            # Try to load images from project folder
            if project_id:
                storyboards_dir = os.path.join(app.root_path, "static", "storyboards", project_id)
                if os.path.exists(storyboards_dir):
                    story_elements.append(Paragraph("Visual Storyboards", heading_style))
                    story_elements.append(Spacer(1, 0.1*inch))
                    
                    image_files = [f for f in os.listdir(storyboards_dir) if f.endswith(('.png', '.jpg', '.jpeg'))]
                    image_files.sort()
                    
                    for img_file in image_files[:12]:  # Limit to 12 images
                        img_path = os.path.join(storyboards_dir, img_file)
                        try:
                            # Extract scene/shot from filename
                            import re
                            match = re.search(r'scene(\d+)_shot(\d+)', img_file)
                            if match:
                                scene_num = match.group(1)
                                shot_num = match.group(2)
                                story_elements.append(Paragraph(f"Scene {scene_num}, Shot {shot_num}", subheading_style))
                            
                            # Add image with proper scaling
                            img = RLImage(img_path, width=5*inch, height=2.8*inch)
                            story_elements.append(img)
                            story_elements.append(Spacer(1, 0.2*inch))
                        except Exception as e:
                            print(f"Error adding image {img_file}: {e}")
                            continue
                    
                    story_elements.append(PageBreak())
            
            # ===== BUDGET BREAKDOWN SECTION =====
            budget_breakdown = project.get("budget_breakdown", {})
            if budget_breakdown and budget_breakdown.get("breakdown"):
                story_elements.append(Paragraph("Budget Distribution", heading_style))
                story_elements.append(Spacer(1, 0.1*inch))
                
                total_budget = budget_breakdown.get("total", 0)
                story_elements.append(Paragraph(f"<b>Total Budget:</b> ${total_budget:,.2f}", body_style))
                story_elements.append(Spacer(1, 0.15*inch))
                
                # Budget table
                budget_data = [["Category", "Percentage", "Amount", "Reason"]]
                
                for item in budget_breakdown.get("breakdown", []):
                    category = item.get("category", "N/A")
                    percent = item.get("percent", 0)
                    amount = item.get("amount", 0)
                    reason = item.get("reason", "")[:40]  # Truncate long reasons
                    
                    budget_data.append([
                        category,
                        f"{percent}%",
                        f"${amount:,.2f}",
                        reason
                    ])
                
                budget_table = Table(budget_data, colWidths=[2*inch, 0.8*inch, 1.2*inch, 2.5*inch])
                budget_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4a4a4a')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('ALIGN', (1, 0), (2, -1), 'RIGHT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
                ]))
                story_elements.append(budget_table)
                story_elements.append(PageBreak())
            
            # ===== SOUND DESIGN SECTION =====
            if sound_design:
                story_elements.append(Paragraph("Sound Design", heading_style))
                story_elements.append(Spacer(1, 0.1*inch))
                
                sound_data = [["Scene", "Type", "Description"]]
                for sound in sound_design:
                    scene = str(sound.get("scene", "N/A"))
                    sound_type = sound.get("type", "N/A")
                    description = sound.get("description", "")[:60]
                    sound_data.append([scene, sound_type, description])
                
                sound_table = Table(sound_data, colWidths=[0.8*inch, 1.5*inch, 4.2*inch])
                sound_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4a4a4a')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('FONTSIZE', (0, 1), (-1, -1), 9),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
                ]))
                story_elements.append(sound_table)
                story_elements.append(Spacer(1, 0.2*inch))
            
            # ===== SHOT LIST SECTION =====
            if shot_list:
                story_elements.append(Paragraph("Shot List", heading_style))
                story_elements.append(Spacer(1, 0.1*inch))
                
                shot_data = [["Scene", "Shot", "Size", "Angle", "Description"]]
                for shot in shot_list:
                    scene = str(shot.get("scene", "N/A"))
                    shot_num = str(shot.get("shot_number", shot.get("shot", "N/A")))
                    size = shot.get("size", shot.get("shot_size", "N/A"))
                    angle = shot.get("angle", shot.get("camera_angle", "N/A"))
                    description = shot.get("description", "")[:50]
                    shot_data.append([scene, shot_num, size, angle, description])
                
                shot_table = Table(shot_data, colWidths=[0.6*inch, 0.6*inch, 1.2*inch, 1.2*inch, 2.9*inch])
                shot_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4a4a4a')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
                ]))
                story_elements.append(shot_table)
            
            # Build PDF
            doc.build(story_elements)
            
            # Send file
            return send_file(
                filepath,
                mimetype='application/pdf',
                as_attachment=True,
                download_name=filename
            )
        
        elif format_type == "docx":
            filename = f"{safe_title}_{timestamp}.docx"
            filepath = os.path.join(exports_dir, filename)
            
            # Generate DOCX
            doc = Document()
            doc.add_heading(title, 0)
            
            doc.add_heading('Screenplay', level=1)
            doc.add_paragraph(screenplay)
            
            if characters:
                doc.add_heading('Characters', level=1)
                for char in characters:
                    doc.add_paragraph(
                        f"{char.get('name', 'Unknown')} - {char.get('role', 'N/A')}",
                        style='List Bullet'
                    )
            
            doc.save(filepath)
            
            # Send file
            return send_file(
                filepath,
                mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                as_attachment=True,
                download_name=filename
            )
        
        elif format_type == "txt":
            filename = f"{safe_title}_{timestamp}.txt"
            filepath = os.path.join(exports_dir, filename)
            
            # Generate TXT
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(f"{title}\n")
                f.write("=" * len(title) + "\n\n")
                f.write("SCREENPLAY\n")
                f.write("-" * 50 + "\n")
                f.write(screenplay + "\n\n")
                
                if characters:
                    f.write("CHARACTERS\n")
                    f.write("-" * 50 + "\n")
                    for char in characters:
                        f.write(f"{char.get('name', 'Unknown')} - {char.get('role', 'N/A')}\n")
            
            # Send file
            return send_file(
                filepath,
                mimetype='text/plain',
                as_attachment=True,
                download_name=filename
            )
        
        else:
            return jsonify({"error": f"Unsupported format: {format_type}"}), 400
    
    except Exception as e:
        print(f"Export Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Export failed: {str(e)}"}), 500

if __name__ == "__main__":
    print("----------------------------------------------------------------")
    print("   AI CINEMA ENGINE RESTARTED")
    print("----------------------------------------------------------------")
    app.run(host="0.0.0.0", port=5000, debug=True)
