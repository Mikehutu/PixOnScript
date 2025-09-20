# Copilot Instructions - Veo 3 Prompt-Generating Ad Agent

## Project Overview
This is a Python-based system that transforms natural language descriptions into structured YAML prompts for generating ad videos using Google's Veo 3 API via FAL.ai. The system follows a tool-based architecture with clear separation of concerns.

## Architecture Pattern
The system uses a **tool-based workflow orchestration** pattern:
- `PromptAgent` (src/agent.py) - Central orchestrator that coordinates tool execution
- `Tool Suite` (src/tools/) - Modular tools for data gathering, metadata generation, and timeline creation
- `FALVeoService` (src/veo_service.py) - External API integration layer
- `Streamlit UI` (src/ui.py) - User interface with YAML editing capabilities

## Critical Data Flow
```
User Input → DataGatheringTool → MetadataGeneratorTool → TimelineCreatorTool → YAML Validation → FAL API → Video Delivery
```

## Key Conventions

### YAML Schema Structure
All prompts MUST follow this exact structure:
```yaml
metadata:
  prompt_name: "Brand Name + Action"
  base_style: "cinematic, photorealistic, 4K"
  aspect_ratio: "16:9"
  room_description: "Initial scene setting"
  camera_setup: "Camera behavior description"
  key_elements: ["initial", "visual", "components"]
  assembled_elements: ["items", "that", "appear"]
  negative_prompts: ["exclusions"]
timeline:
  - sequence: 1
    timestamp: "00:00-00:02"
    action: "Visual event description"
    audio: "Sound description"
```

### Tool Implementation Pattern
All tools in `src/tools/` must:
- Inherit from a base tool class with Pydantic models for inputs/outputs
- Implement an `execute()` method that returns structured data
- Include comprehensive error handling and logging
- Have corresponding unit tests

### Environment Variables
Required env vars (configure in `.env`):
- `BRAVE_API_KEY` - For web research via DataGatheringTool
- `FAL_KEY` - For Veo 3 API access
- `STREAMLIT_AUTH_USER`/`STREAMLIT_AUTH_PASS` - UI authentication

## Development Workflow

### Mandatory Workflow Requirements
**ALWAYS** follow these steps before making any code changes or creating new files:

1. **Check TASKS.md**: Always read the current TASKS.md file to understand pending tasks and priorities
2. **Review planning.md**: Check the planning.md file for current project state and goals
3. **Update progress**: When completing tasks, mark them as completed in TASKS.md using `[x]`
4. **Update planning**: Continuously update planning.md to reflect progress, new insights, or changes in direction
5. **Document decisions**: Record any architectural decisions or implementation changes in planning.md
6. **Add comprehensive documentation**: Include detailed docstrings, comments, and explanations for all functions, classes, and methods so users can understand what the code does and how it works for learning purposes

This ensures all development work aligns with project goals and maintains proper tracking of progress.

### Project Structure
```
src/
├── agent.py          # Main PromptAgent orchestrator
├── tools/            # Individual tool implementations
├── veo_service.py    # FAL.ai API service
├── ui.py            # Streamlit interface
└── models.py        # Pydantic schemas and validation
data/
├── logs/            # Application logging
└── examples/        # Reference YAML prompts
tests/               # Unit and integration tests
```

### Testing Strategy
- **Unit tests**: Each tool tested independently with mock data
- **Integration tests**: Full workflow testing with API simulation
- **Schema validation**: YAML prompt structure validation before API calls

### Key Commands
```bash
# Setup
pip install -r requirements.txt
export BRAVE_API_KEY=your_key FAL_KEY=your_key

# Development
streamlit run src/ui.py
python -m pytest tests/

# Docker deployment
docker build -t veo3-agent .
docker run -p 8501:8501 veo3-agent
```

## Integration Points

### FAL.ai Veo 3 API
- Uses FALVeoService for async video generation
- Implements status polling with webhook fallback
- Handles API rate limits and error responses

### Brave Search API
- DataGatheringTool uses for research (IKEA products, Tesla designs, etc.)
- Results integrated into `key_elements` and `assembled_elements`

### Streamlit Session State
- Maintains user authentication across sessions
- Preserves YAML editing state during validation cycles
- Handles file uploads for reference images

## Common Patterns

### Error Handling
Use try-except blocks with specific logging for:
- API timeouts and rate limits
- YAML validation failures
- Tool execution errors

### Prompt Generation Logic
1. Extract visual elements from natural language
2. Infer temporal sequences (opening → reveal → assembly)
3. Map to metadata fields with brand-specific styling
4. Generate timeline with precise timestamps and audio cues

Focus on these patterns when implementing new features or debugging existing functionality.