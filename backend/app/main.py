
from fastapi import FastAPI, Response
from fastapi.responses import JSONResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
import json, os
from .utils import nb_to_geojson, summarize

ROOT = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(ROOT, "data")
DATA_PATH = os.path.join(DATA_DIR, "nextbillion_response.json")
FRONTEND_PATH = os.path.join(os.path.dirname(ROOT), "frontend")

app = FastAPI(title="TomTom Route Viewer", version="1.0.0")

# Serve frontend
app.mount("/static", StaticFiles(directory=FRONTEND_PATH), name="static")

@app.get("/", response_class=HTMLResponse)
def index():
    with open(os.path.join(FRONTEND_PATH, "index.html"), "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())

# Avoid noisy 404 for browsers requesting a favicon
@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204, media_type="image/x-icon")

# Removed CDN proxy endpoints since SDK is self-hosted under /static/vendor/tomtom

@app.get("/api/data/files")
def list_data_files():
    """List all data files in the data directory"""
    try:
        if not os.path.exists(DATA_DIR):
            return JSONResponse({"error": "Data directory not found", "files": []})
        
        files = []
        for filename in os.listdir(DATA_DIR):
            file_path = os.path.join(DATA_DIR, filename)
            if os.path.isfile(file_path):
                file_info = {
                    "name": filename,
                    "size": os.path.getsize(file_path),
                    "path": file_path,
                    "extension": os.path.splitext(filename)[1]
                }
                files.append(file_info)
        
        return JSONResponse({
            "data_directory": DATA_DIR,
            "total_files": len(files),
            "files": files
        })
    except Exception as e:
        return JSONResponse({"error": f"Error listing files: {str(e)}", "files": []})

@app.get("/api/data-files")
def list_data_files_legacy():
    """Legacy endpoint for frontend compatibility"""
    return list_data_files()

@app.get("/api/data/load/{filename}")
def load_data_file(filename: str):
    """Load a specific data file from the data directory"""
    try:
        # Security check: prevent directory traversal
        if ".." in filename or "/" in filename or "\\" in filename:
            return JSONResponse({"error": "Invalid filename"}, status_code=400)
        
        file_path = os.path.join(DATA_DIR, filename)
        
        if not os.path.exists(file_path):
            return JSONResponse({"error": f"File {filename} not found"}, status_code=404)
        
        if not os.path.isfile(file_path):
            return JSONResponse({"error": f"{filename} is not a file"}, status_code=400)
        
        # Try to load as JSON first
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return JSONResponse({
                "filename": filename,
                "file_type": "json",
                "data": data
            })
        except json.JSONDecodeError:
            # If not JSON, return as text
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            return JSONResponse({
                "filename": filename,
                "file_type": "text",
                "content": content
            })
            
    except Exception as e:
        return JSONResponse({"error": f"Error loading file: {str(e)}"}, status_code=500)

@app.get("/api/summary")
def api_summary(file: str = None):
    # Use specific file if provided, otherwise use default
    if file:
        file_path = os.path.join(DATA_DIR, file)
        if not os.path.exists(file_path):
            return JSONResponse({"error": f"File {file} not found"}, status_code=404)
    else:
        file_path = DATA_PATH
    
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return JSONResponse(summarize(data))

@app.get("/api/routes")
def api_routes(file: str = None):
    # Use specific file if provided, otherwise use default
    if file:
        file_path = os.path.join(DATA_DIR, file)
        if not os.path.exists(file_path):
            return JSONResponse({"error": f"File {file} not found"}, status_code=404)
    else:
        file_path = DATA_PATH
    
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    geo = nb_to_geojson(data)
    return JSONResponse(geo)

@app.get("/api/raw")
def api_raw():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return JSONResponse(data)
