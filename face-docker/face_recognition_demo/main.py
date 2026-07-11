import os
import time
import json
import sqlite3
import shutil
import asyncio
import logging
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
from typing import List, Tuple, Dict, Any, Optional
from contextlib import asynccontextmanager

import cv2
import numpy as np
import face_recognition
import httpx
import jdatetime

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Form, UploadFile, File, Security
from fastapi.security import APIKeyHeader
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# --- Configuration & Constants ---
SCALE_FACTOR = 0.5 
TOLERANCE = 0.45
ENABLE_LOOKALIKE = False     
DETECT_INTERVAL = 10
FACES_DIR = "faces"
DB_PATH = "faces.db"
DUMP_DIR = "dump"
INVALID_DIR = "invalid"
LOG_FILE = "server.log"
MODEL = "hog"  
ENABLE_DUMP = False
TARGETED_NAMES = ["Unknown", "MAMMAD"]      

API_TOKEN = os.getenv("WIJIVOX_API_TOKEN", "R8BvbKpxBSPB_LfySw9UIxfG0s2t95ch")
EXTERNAL_API_URL = "https://admin.wijivox.com/items/user_information"
SCHEMA_API_URL = "https://admin.wijivox.com/fields/user_information"
DETECTED_FACES_API_URL = "https://admin.wijivox.com/items/detected_faces"
EXTERNAL_CLIENT_API_KEY = os.getenv("EXTERNAL_CLIENT_API_KEY", "R8BvbKpxBSPB_LfySw9UIxfG0s2t95chisthisevensecure")

jdatetime.set_locale('fa_IR')
api_key_header = APIKeyHeader(name="Authorization")

def verify_api_key(api_key: str = Security(api_key_header)):
    if api_key != EXTERNAL_CLIENT_API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")
    return api_key

# --- State & Caching ---
FIELD_MAPPING_CACHE = {}
USER_CACHE = {} 
CACHE_TTL = 300
GLOBAL_ENCODINGS = {}

# Throttling cache to prevent API spamming
REPORT_COOLDOWN = 60  
LAST_REPORTED_CACHE = {}

thread_pool = ThreadPoolExecutor(max_workers=os.cpu_count())
global_encodings_lock = asyncio.Lock() 

http_client = httpx.AsyncClient(headers={"Authorization": f"Bearer {API_TOKEN}"}, timeout=10.0)

# --- Directory Initialization ---
for directory in [FACES_DIR, DUMP_DIR, INVALID_DIR]:
    os.makedirs(directory, exist_ok=True)

# --- Logging Setup ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("face-server")

# --- Helper Models ---
class RenameRequest(BaseModel):
    new_uid: str

# --- Core Functions ---

async def report_detected_face(user_internal_id: int):
    """
    Asynchronously report the detected user's ID to the external API.
    Designed to fail gracefully without crashing the main application loop.
    """
    try:
        payload = {"user": user_internal_id}
        response = await http_client.post(DETECTED_FACES_API_URL, json=payload)
        
        if response.status_code in (200, 201, 204):
            logger.info(f"API SUCCESS | Reported detected face for user ID: {user_internal_id}")
        else:
            logger.error(f"API ERROR | Failed to report user ID {user_internal_id} | Status: {response.status_code} | Body: {response.text}")
    except Exception as e:
        logger.error(f"API EXCEPTION | Network error while reporting user ID {user_internal_id}: {e}")

async def get_external_user_info(userid: str):
    if userid == "Unknown":
        return None
    now = time.time()
    if userid in USER_CACHE:
        data, timestamp = USER_CACHE[userid]
        if now - timestamp < CACHE_TTL:
            return data
    try:
        params = {"filter[userid][_eq]": userid}
        response = await http_client.get(EXTERNAL_API_URL, params=params)
        if response.status_code == 200:
            res_json = response.json()
            if res_json.get("data"):
                user_data = res_json["data"][0]
                USER_CACHE[userid] = (user_data, now)
                return user_data
        logger.error(f"External API Error: {response.status_code} for user {userid}")
        return None
    except Exception as e:
        logger.error(f"Network error fetching user info: {e}")
        return None

async def load_schema_mapping():
    global FIELD_MAPPING_CACHE
    try:
        response = await http_client.get(SCHEMA_API_URL)
        if response.status_code == 200:
            data = response.json().get("data", [])
            FIELD_MAPPING_CACHE = {
                item.get("field"): (item.get("meta", {}).get("note") or item.get("note"))
                for item in data if item.get("field") and (item.get("meta", {}).get("note") or item.get("note"))
            }
            logger.info("Schema mapping loaded successfully.")
        else:
            logger.error(f"Failed to fetch schema: {response.status_code}")
    except Exception as e:
        logger.error(f"Error fetching schema: {e}")

def dump_frame_if_needed(frame: np.ndarray, detected_names: List[str], target_names: List[str], client_ip: str):
    if not any(name in target_names for name in detected_names):
        return

    timestamp = jdatetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    safe_ip = client_ip.replace(".", "_")
    filename = f"{timestamp}_{safe_ip}.jpg"
    path = os.path.join(DUMP_DIR, filename)
    
    try:
        cv2.imwrite(path, frame)
        logger.warning(f"DUMP saved | ip={client_ip} | names={detected_names} | shamsi_time={timestamp}")
    except Exception as e:
        logger.error(f"Failed to dump frame: {e}")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (userid TEXT PRIMARY KEY, encoding BLOB)''') 
    conn.commit()
    conn.close()
    logger.info(f"DB | initialized | path:{DB_PATH}")

def load_encodings():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT userid, encoding FROM users")
    rows = c.fetchall()
    conn.close()
    
    encodings = {}
    for userid, blob in rows:
        arr = np.frombuffer(blob, dtype=np.float64)
        if userid not in encodings:
            encodings[userid] = []
        encodings[userid].append(arr)
        
    logger.info(f"DB | loaded {len(encodings)} users | path:{DB_PATH}")
    return encodings

def save_encoding(userid: str, encoding: np.ndarray):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO users (userid, encoding) VALUES (?, ?)", (userid, encoding.tobytes()))
    conn.commit()
    conn.close()
    logger.info(f"DB | encoding saved | userid:{userid}")

def cpu_bound_detection(frame_bytes: bytes) -> Tuple[List[Dict], Optional[np.ndarray]]:
    try:
        np_arr = np.frombuffer(frame_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if frame is None:
            logger.error(f"CPU Bound Detection | Could not decode frame")
            return [], None

        small_frame = cv2.resize(frame, (0, 0), fx=SCALE_FACTOR, fy=SCALE_FACTOR)
        rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

        face_locations = face_recognition.face_locations(rgb_small_frame, model=MODEL)
        results = []
        if not face_locations:
            return [], frame

        face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
        inv_scale = 1 / SCALE_FACTOR

        for location, face_encoding in zip(face_locations, face_encodings):
            top, right, bottom, left = location
            
            best_match = {"name": "Unknown", "dist": float("inf")}
            is_match = False

            for db_name, db_encs in GLOBAL_ENCODINGS.items():
                distances = face_recognition.face_distance(db_encs, face_encoding)
                min_dist = np.min(distances) if distances.size > 0 else float("inf")

                if min_dist < best_match["dist"]:
                    best_match["dist"] = min_dist
                    best_match["name"] = db_name
            
            is_match = best_match["dist"] <= TOLERANCE
            dist = best_match["dist"]
            is_lookalike = False
            
            if is_match:
                name = best_match["name"]
            else:
                if ENABLE_LOOKALIKE and best_match["name"] != "Unknown":
                    name = best_match["name"]
                    is_lookalike = True
                else:
                    name = "Unknown"

            confidence = max(0.0, 1.0 - (dist ** 2))

            results.append({
                "name": name,
                "confidence": round(confidence * 100, 1),
                "is_lookalike": is_lookalike,
                "box": tuple(int(c * inv_scale) for c in (left, top, right - left, bottom - top)), 
                "tracker_box": tuple(int(c * inv_scale) for c in (left, top, right - left, bottom - top)) 
            })
        return results, frame
    except Exception as e:
        logger.error(f"Error in detection process: {e}", exc_info=True)
        return [], None

def process_registration(img_bytes: bytes, user_name: str):
    nparr = np.frombuffer(img_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Invalid Image")
        
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    boxes = face_recognition.face_locations(rgb, model=MODEL)
    
    if len(boxes) != 1:
        user_dir = os.path.join(INVALID_DIR, user_name)
        os.makedirs(user_dir, exist_ok=True)
        img_path = os.path.join(user_dir, f"{uuid4().hex}.jpg")
        cv2.imwrite(img_path, img)
        logger.warning(f"INVA saved | name={user_name} | file={img_path}")
        raise ValueError(f"Found {len(boxes)} faces, expected exactly 1.")
        
    enc = face_recognition.face_encodings(rgb, boxes)[0]
    
    user_dir = os.path.join(FACES_DIR, user_name)
    os.makedirs(user_dir, exist_ok=True)
    img_path = os.path.join(user_dir, f"{uuid4().hex}.jpg")
    cv2.imwrite(img_path, img)
    logger.info(f"FACE saved | name={user_name} | file={img_path}")  
    
    save_encoding(user_name, enc)

def recalculate_user_encodings(uid: str):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM users WHERE userid = ?", (uid,))
    
    user_dir = os.path.join(FACES_DIR, uid)
    if os.path.exists(user_dir):
        for filename in os.listdir(user_dir):
            if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                filepath = os.path.join(user_dir, filename)
                img = cv2.imread(filepath)
                if img is not None:
                    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                    boxes = face_recognition.face_locations(rgb, model=MODEL)
                    if len(boxes) == 1:
                        enc = face_recognition.face_encodings(rgb, boxes)[0]
                        c.execute("INSERT INTO users (userid, encoding) VALUES (?, ?)", (uid, enc.tobytes()))
    conn.commit()
    conn.close()
    logger.info(f"Recalculated encodings for user: {uid}")


# --- FastAPI App Initialization ---

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up and loading resources...")
    init_db()
    global GLOBAL_ENCODINGS
    GLOBAL_ENCODINGS = load_encodings()
    await load_schema_mapping()
    yield
    logger.info("Shutting down Thread Pool and HTTP client...")
    thread_pool.shutdown(wait=True)
    await http_client.aclose()
    logger.info("Shutdown complete.")

app = FastAPI(title="Face Recognition Server", lifespan=lifespan)
app.mount("/faces_static", StaticFiles(directory=FACES_DIR), name="faces_static")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Routes ---

@app.get("/api/server-time")
async def get_server_time():
    now = jdatetime.datetime.now()
    return {
        "shamsi_date": now.strftime("%Y/%m/%d"),
        "time": now.strftime("%H:%M:%S"),
        "full_string": now.strftime("%a, %d %b %Y %H:%M:%S")
    }

@app.post("/refresh-db")
async def refresh_db():
    async with global_encodings_lock:
        global GLOBAL_ENCODINGS
        GLOBAL_ENCODINGS = load_encodings()
    return {"status": "refreshed", "count": len(GLOBAL_ENCODINGS)}

@app.websocket("/ws/face")
async def face_ws(ws: WebSocket):
    await ws.accept()
    client_ip = ws.client.host if ws.client else "unknown"
    frame_count = 0
    trackers: List[cv2.Tracker] = []
    track_metadata: List[Dict] = [] 
    
    try:
        while True:
            data = await ws.receive_bytes()
            start_time = time.time()
            loop = asyncio.get_running_loop()
            
            if frame_count % DETECT_INTERVAL == 0 or not trackers:
                results, frame = await loop.run_in_executor(thread_pool, cpu_bound_detection, data)
                
                response_data = []
                if frame is not None:
                    if ENABLE_DUMP:
                        detected_names = [r["name"] for r in results]
                        loop.run_in_executor(thread_pool, dump_frame_if_needed, frame, detected_names, TARGETED_NAMES, client_ip)
                    
                    trackers.clear()
                    track_metadata.clear()
                    
                    for res in results:
                        tracker = cv2.TrackerCSRT_create() 
                        tracker.init(frame, res["tracker_box"])
                        trackers.append(tracker)
                        
                        track_metadata.append({k: res[k] for k in ("name", "confidence", "is_lookalike")})
                        
                        x, y, w, h = res["box"]
                        response_data.append({
                            "id": str(uuid4())[:8],
                            "name": res["name"],
                            "conf": res["confidence"],
                            "is_lookalike": res["is_lookalike"],
                            "box": [y, x + w, y + h, x] 
                        })
            else:
                np_arr = np.frombuffer(data, np.uint8)
                frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
                
                response_data = []
                valid_trackers, valid_metadata = [], []
                
                if frame is not None:
                    for tr, meta in zip(trackers, track_metadata):
                        ok, bbox = tr.update(frame)
                        if ok:
                            x, y, w, h = [int(v) for v in bbox]
                            response_data.append({
                                "name": meta["name"],
                                "conf": meta["confidence"],
                                "is_lookalike": meta["is_lookalike"], 
                                "box": [y, x + w, y + h, x]
                            })
                            valid_trackers.append(tr)
                            valid_metadata.append(meta)
                trackers, track_metadata = valid_trackers, valid_metadata

            if response_data:
                fetch_tasks = [get_external_user_info(res["name"]) for res in response_data]
                users_info = await asyncio.gather(*fetch_tasks)

                for i, info in enumerate(users_info):
                    if info:
                        profile_data = {}
                        
                        # --- REPORTING LOGIC ---
                        user_internal_id = info.get("id")
                        if user_internal_id:
                            current_time = time.time()
                            last_reported_time = LAST_REPORTED_CACHE.get(user_internal_id, 0)
                            
                            # Check cooldown to prevent API spam
                            if current_time - last_reported_time > REPORT_COOLDOWN:
                                LAST_REPORTED_CACHE[user_internal_id] = current_time
                                # Spawn a background task securely (Fire and Forget)
                                asyncio.create_task(report_detected_face(user_internal_id))
                        # ------------------------

                        for k, v in info.items():
                            if k in ['id', 'user_created', 'date_created', 'user_updated', 'date_updated', 'userid', 'avatar']:
                                continue
                            
                            mapped_key = FIELD_MAPPING_CACHE.get(k, k)
                            final_value = v
                            
                            if isinstance(v, str) and "تاریخ تولد" in str(mapped_key):
                                try:
                                    date_part = v.split('T')[0].split(' ')[0] 
                                    year, month, day = map(int, date_part.split('-'))
                                    shamsi_date = jdatetime.date.fromgregorian(year=year, month=month, day=day)
                                    final_value = shamsi_date.strftime("%Y/%m/%d")
                                except Exception as e:
                                    logger.warning(f"Failed to convert date '{v}' for field '{k}' to Shamsi: {e}")
                                    
                            profile_data[mapped_key] = final_value
                            
                        response_data[i]["profile"] = profile_data
                    else:
                        response_data[i]["profile"] = None

            proc_time = (time.time() - start_time) * 1000
            await ws.send_json({"faces": response_data, "proc_ms": int(proc_time)})
            frame_count += 1

    except WebSocketDisconnect:
        logger.info(f"Client disconnected | ip={client_ip}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}", exc_info=True)
    finally:
        trackers.clear()

@app.post("/api/register-user")
async def register_external_user(
    uid: str = Form(..., description="User ID for the person"),
    file: UploadFile = File(..., description="Face image file"),
    api_key: str = Security(verify_api_key)
):
    if not uid or len(uid.strip()) < 1:
        raise HTTPException(status_code=400, detail="Invalid UID provided.")

    img_bytes = await file.read()
    loop = asyncio.get_running_loop()
    
    try:
        await loop.run_in_executor(thread_pool, process_registration, img_bytes, uid)
        
        async with global_encodings_lock:
            global GLOBAL_ENCODINGS
            GLOBAL_ENCODINGS = load_encodings()
            
        return {
            "status": "success", 
            "message": f"Face for user {uid} registered successfully.",
            "uid": uid
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"External API Registration Error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal Server Error during face processing.")

@app.get("/admin")
async def get_admin_panel():
    file_path = "admin.html" 
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Admin.html not found.")
    return FileResponse(file_path)

@app.get("/api/admin/users")
async def get_all_users():
    users_data = []
    if os.path.exists(FACES_DIR):
        for uid in os.listdir(FACES_DIR):
            user_dir = os.path.join(FACES_DIR, uid)
            if os.path.isdir(user_dir):
                images = [f for f in os.listdir(user_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
                users_data.append({
                    "uid": uid,
                    "images": images
                })
    return {"users": users_data}

@app.delete("/api/admin/users/{uid}/images/{filename}")
async def delete_user_image(uid: str, filename: str):
    user_dir = os.path.join(FACES_DIR, uid)
    filepath = os.path.join(user_dir, filename)
    
    if os.path.exists(filepath):
        os.remove(filepath)
     
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(thread_pool, recalculate_user_encodings, uid)
        
        async with global_encodings_lock:
            global GLOBAL_ENCODINGS
            GLOBAL_ENCODINGS = load_encodings()
            
        return {"status": "success", "message": "Image deleted and encodings recalculated"}
    raise HTTPException(status_code=404, detail="Image not found")

@app.delete("/api/admin/users/{uid}")
async def delete_user(uid: str):
    user_dir = os.path.join(FACES_DIR, uid)
    if os.path.exists(user_dir):
        shutil.rmtree(user_dir)
        
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM users WHERE userid = ?", (uid,))
    conn.commit()
    conn.close()
    
    async with global_encodings_lock:
        global GLOBAL_ENCODINGS
        GLOBAL_ENCODINGS = load_encodings()
        
    return {"status": "success", "message": f"User {uid} completely removed"}

@app.put("/api/admin/users/{uid}")
async def rename_user(uid: str, request: RenameRequest):
    new_uid = request.new_uid.strip()
    if not new_uid or uid == new_uid:
        raise HTTPException(status_code=400, detail="Invalid new UID")
        
    old_dir = os.path.join(FACES_DIR, uid)
    new_dir = os.path.join(FACES_DIR, new_uid)
    
    if os.path.exists(new_dir):
        raise HTTPException(status_code=400, detail="Target UID already exists")
        
    if os.path.exists(old_dir):
        os.rename(old_dir, new_dir)
        
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE users SET userid = ? WHERE userid = ?", (new_uid, uid))
    conn.commit()
    conn.close()
    
    async with global_encodings_lock:
        global GLOBAL_ENCODINGS
        GLOBAL_ENCODINGS = load_encodings()
        
    return {"status": "success", "message": f"User renamed to {new_uid}"}

@app.get("/", response_class=HTMLResponse)
async def index():
    try:
        with open("client.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="client.html not found")

if __name__ == "__main__":
    import uvicorn
    logger.info("Starting Face Recognition Server...")
    uvicorn.run(
        "__main__:app",
        host="0.0.0.0",
        port=8000,
        ssl_keyfile="key.pem",
        ssl_certfile="cert.pem",
        workers=1 
    )
