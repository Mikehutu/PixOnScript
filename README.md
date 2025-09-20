<div align="center">
  <img src="logo.png" alt="PixONscript Logo" width="200"/>
  
  # PixONscript - Creative AI Platform
  
  **🎬 Advanced AI-powered video and image generation platform**
  
  *Multi-modal creative AI using Veo 3, Flux & Nano Banana models*
  
  ![Python](https://img.shields.io/badge/python-v3.8+-blue.svg)
  ![Streamlit](https://img.shields.io/badge/streamlit-v1.28+-red.svg)
  ![License](https://img.shields.io/badge/license-MIT-green.svg)
  ![AI](https://img.shields.io/badge/AI-Veo3%20%7C%20Flux%20%7C%20Nano%20Banana-purple.svg)
  
</div>

## 📖 Table of Contents
- [🎨 Key Features](#-key-features)
- [⚡ Quick Start](#-quick-start)
- [� How It Works](#-how-it-works)
- [🛠️ Installation](#️-installation)
- [� API Integration](#-api-integration)
- [🔧 Configuration](#-configuration)
- [📱 Usage Examples](#-usage-examples)
- [🤝 Contributing](#-contributing)

---

A comprehensive Python-based creative AI platform that combines multiple AI models for content generation. Create and edit images, generate videos from text, and animate static content using cutting-edge AI technologies.

## 🎨 Key Features

### Image Creation & Editing
- **AI Image Generation**: Create professional images from text descriptions (Flux)
- **Intelligent Image Editing**: Edit existing images with natural language prompts (Nano Banana)
- **Multiple Output Formats**: JPEG and PNG support with quality optimization
- **Batch Processing**: Generate multiple variations with different styles

### Video Generation  
- **Text-to-Video Generation**: Create videos from natural language descriptions (Veo 3)
- **Image-to-Video Animation**: Animate static images with AI-powered motion (Veo 3)
- **8-Second Video Optimization**: Optimized for Veo 3's maximum duration constraint  
- **Multi-Resolution Support**: Generate videos in 720p or 1080p quality

### Workflow & Management
- **Unified Creative Platform**: All tools in one interface with seamless workflows
- **AI-Enhanced Prompts**: Intelligent prompt optimization using LLM services
- **Web Research Integration**: Optional web search for enhanced context
- **User Review Workflow**: Generate → Review/Edit → Approve → Create
- **Enhanced Content Management**: Automatic download and local storage
- **Comprehensive Dashboard**: Analytics, queue management, and content library

## 🎬 Live Demo & Screenshots

<div align="center">
  
  ### 🖥️ Main Interface
  *Professional Streamlit UI with authentication and workflow management*
  
  ### 🎨 Creative Workflows
  | Text-to-Video | Image-to-Video | Image Editing |
  |--------------|----------------|---------------|
  | Generate videos from descriptions | Animate static images | Edit images with AI |
  | 8-second optimization | Motion detection | Natural language prompts |
  | Multi-resolution support | JSON enhancement | Quality optimization |
  
  ### ⚡ Key Capabilities
  - **🤖 Multi-Model AI**: Veo 3 + Flux + Nano Banana
  - **🎯 Business Ready**: Professional video generation for marketing
  - **🔧 Developer Friendly**: Tool-based architecture with comprehensive docs
  - **🚀 Production Ready**: Authentication, session management, error handling
  
</div>

---

## 🚀 Quick Start

### 1. Environment Setup

```bash
# Clone and navigate to the project  
cd Veo3Automation

# Install dependencies
pip install streamlit pydantic pyyaml requests python-dotenv fal-client

# Copy environment template
cp .env.example .env
```

### 2. Configure API Keys

Edit `.env` file with your API keys:

```bash
# Required for web search (optional)
BRAVE_API_KEY=your_brave_search_api_key_here

# Required for video generation
FAL_KEY=your_fal_ai_api_key_here

# UI Authentication
STREAMLIT_AUTH_USER=admin
STREAMLIT_AUTH_PASS=your_secure_password_here
```

### 3. Run PixONscript

```bash
# Recommended: Enhanced UI with auto content management
python3 start_enhanced_ui.py

# Alternative: Standard Streamlit UI
streamlit run src/ui.py

# Content Management Tools
python3 video_manager.py           # Download any missing videos
python3 fix_video_storage.py       # Fix storage issues
```

## 🎯 How It Works

### Creative Workflows

#### Image Creation & Editing
1. **🎨 Choose Tool**: Select image creation or editing
2. **📝 Describe Intent**: Provide detailed prompts for desired results  
3. **⚡ AI Processing**: Nano Banana or Flux generates/edits images
4. **🖼️ Review Results**: Preview and download generated images
5. **� Optional**: Use images for video generation

#### Video Generation

1. **📝 Input & Preferences**
   - Describe your desired video (any product/brand)
   - Set style preferences
   - Choose duration (1-8 seconds) and aspect ratio
   - Enable optional web search for context

2. **⚙️ Generate Prompt**
   - System researches product information (if enabled)
   - Generates metadata (style, setting, elements)
   - Creates timeline with proper 8-second sequencing
   - Compiles into valid YAML structure

3. **📋 Review & Edit**
   - **Review generated YAML prompt**
   - **Edit directly in the interface**
   - **Add or modify elements as needed**
   - Validate YAML syntax and structure

4. **✅ Approve & Generate**
   - Final approval of edited prompt
   - Submit to Veo 3 via FAL.ai API
   - Monitor generation progress

5. **📊 Download Result**
   - Check status updates
   - Download completed video
   - Start new projects

## �️ Image-to-Video Generation ✨ NEW!

### How It Works

The system now supports animating static images using Veo3's image-to-video capabilities:

1. **Upload or Provide Image URL**: Supply a static image (preferably 16:9 aspect ratio, 720p+)
2. **Describe Animation**: Tell the AI how you want the image to come alive
3. **AI Enhancement**: The system intelligently enhances your animation prompt
4. **Generate Video**: Creates an 8-second animated video from your static image

### Animation Types Supported

- **Subtle**: Natural breathing, blinking, micro-expressions
- **Dynamic**: Walking, gesturing, object interactions
- **Environmental**: Wind effects, lighting changes, atmospheric motion
- **Camera**: Zoom, pan, rotation, perspective shifts
- **Transformation**: Object morphing, state changes, reveals

### Image-to-Video Workflow

```
Static Image + Animation Description → AI Enhancement → VEO3 Animation → 8s Video
```

### Example Usage

**Input Image**: Portrait of a person at a desk with a laptop
**Animation Prompt**: "Person looks up from laptop, smiles at camera, and gives a thumbs up"
**Enhanced Result**: Natural eye movement, authentic smile progression, smooth thumbs-up gesture with maintained image quality

### Best Practices for Image-to-Video

- Use high-quality images (720p+ resolution)
- Prefer 16:9 aspect ratio images for best results
- Describe natural, believable motions
- Keep animations simple for 8-second constraint
- Consider lighting and environmental consistency

## �📱 Enhanced Video Management

### Dashboard Features

The UI includes a comprehensive dashboard with four main tabs:

1. **🎬 Current Generation**: Monitor active video generation
2. **📈 Analytics**: View generation statistics and costs
3. **🗂️ Queue Manager**: Manage multiple video requests
4. **📚 Video Library**: Access and manage generated videos

### Video Library Features

- **Automatic Downloads**: Videos are automatically downloaded when completed
- **Local Storage**: Videos stored in `data/videos/completed/` for offline access
- **In-UI Playback**: Play videos directly in the browser interface
- **Metadata Management**: Complete metadata stored with each video file
- **Manual Downloads**: Force re-download videos if needed
- **File Organization**: Videos organized by user, date, and resolution

### Video Management Commands

```bash
# Auto-download all completed videos
python3 video_manager.py

# Fix storage issues and sync sessions
python3 fix_video_storage.py

# Enhanced UI startup (includes auto-download)
python3 start_enhanced_ui.py
```

### Video File Structure

```
data/videos/
├── completed/                    # Downloaded video files
│   ├── YYYYMMDD_HHMMSS_userID_description_resolution_aspect_requestID.mp4
│   └── YYYYMMDD_HHMMSS_userID_description_resolution_aspect_requestID.json
├── temp/                        # Temporary download files
└── thumbnails/                  # Generated thumbnails (future feature)
```

### Example Input/Output

**Input:**
```
Description: "Create a video showcasing a new wireless headphone's noise cancellation feature and sleek design"
Style: "modern, premium, tech-focused"
Duration: 8 seconds
```

**Generated YAML (editable):**
```yaml
metadata:
  prompt_name: "Wireless Headphones Demonstration"
  base_style: "cinematic, photorealistic, 4K, modern, premium, tech-focused"
  aspect_ratio: "16:9"
  room_description: "Modern studio with professional lighting"
  camera_setup: "Dynamic camera work showcasing product features"
  key_elements:
    - "Wireless headphones"
    - "Noise cancellation demo"
    - "Premium materials"
  # ... more fields

timeline:
  - sequence: 1
    timestamp: "00:00-00:02"
    action: "Close-up of wireless headphones with premium materials visible"
    audio: "Professional ambient introduction"
  # ... 4 more timeline steps
```

## 📁 Project Structure

```
Veo3Automation/
├── src/
│   ├── agent.py              # Main orchestrator
│   ├── models.py             # Pydantic schemas
│   ├── veo_service.py        # FAL.ai API integration
│   ├── ui.py                 # Streamlit interface
│   └── tools/
│       ├── data_gathering.py     # Web search & uploads
│       ├── metadata_generator.py # YAML metadata creation
│       └── timeline_creator.py   # Timeline generation
├── data/
│   ├── examples/             # Reference YAML prompts
│   └── logs/                 # Application logs
├── tests/                    # Unit tests
├── test_core.py             # Core component testing
└── requirements.txt         # Dependencies
```

## ⚠️ Important Constraints

- **Maximum Duration**: 8 seconds (Veo 3 limit)
- **Aspect Ratios**: 16:9, 9:16, 1:1, 4:3, 3:4
- **Focus**: 1-2 key moments per video
- **Timeline**: Must be sequential with proper timestamps

## 🛠️ Development

### Running Tests

```bash
# Test core components
python3 test_core.py

# Run specific tool tests (when implemented)
python -m pytest tests/
```

### Adding New Features

1. Follow the tool-based architecture pattern
2. Inherit from `BaseTool` class
3. Add Pydantic models for inputs/outputs
4. Include comprehensive error handling
5. Write unit tests

### Environment Variables

- `BRAVE_API_KEY`: Brave Search API (optional, for web research)
- `FAL_KEY`: FAL.ai API key (required for video generation)
- `STREAMLIT_AUTH_USER/PASS`: UI authentication
- `MAX_VIDEO_DURATION`: Duration limit (default: 8)
- `LOG_LEVEL`: Logging verbosity (default: INFO)

## 🤝 Contributing

1. Check `TASKS.md` for current priorities
2. Update `planning.md` with progress and decisions
3. Follow the coding conventions in `.github/copilot-instructions.md`
4. Add comprehensive documentation and tests

## 📄 License

This project is for educational and development purposes.

## 🔗 Links

- [FAL.ai Documentation](https://fal.ai/docs)
- [Brave Search API](https://brave.com/search/api/)
- [Streamlit Documentation](https://docs.streamlit.io/)
