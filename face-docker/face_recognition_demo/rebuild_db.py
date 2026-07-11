import os
import cv2
import sqlite3
import numpy as np
import face_recognition
from concurrent.futures import ProcessPoolExecutor
import time

# --- CONFIGURATION ---
FACES_DIR = "faces"
DB_PATH = "faces.db"
MODEL = "hog"

def log(msg:str ,error:bool=True):

    if error:
        print("[Rebuilding database]\t[Error log]\t"+msg)
        
    else:
        print("[Rebuilding database]\t[Log]\t"+msg)





def init_db():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        log(f"Old database '{DB_PATH}' removed.",False)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE users (userid TEXT, encoding BLOB)''')
    conn.commit()
    conn.close()
    log("New database created.",False)

def process_image(args):
   
    img_path, person_name = args

    try:
        img = cv2.imread(img_path)
        if img is None:
            return None, f"Cannot read: {img_path}"

        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        boxes = face_recognition.face_locations(rgb, model=MODEL)

        if len(boxes) == 0:
            return None, f"No face found: {img_path}"
        
        if len(boxes) > 1:
            
            return None, f"Multiple faces skipped: {img_path}"

        encoding = face_recognition.face_encodings(rgb, boxes)[0]
        
        return (person_name, encoding), f"Processed: {person_name} ({os.path.basename(img_path)})"

    except Exception as e:
        return None, f"Error processing {img_path}: {e}"

def main():
    if not os.path.exists(FACES_DIR):
        print(f"Directory '{FACES_DIR}' not found!")
        return

   
    init_db()
    tasks = []
    print(" Scanning directories...")
    
    for person_name in os.listdir(FACES_DIR):
        person_dir = os.path.join(FACES_DIR, person_name)
        
        if not os.path.isdir(person_dir):
            continue

        for img_name in os.listdir(person_dir):
            if img_name.lower().endswith(('.png', '.jpg', '.jpeg')):
                img_path = os.path.join(person_dir, img_name)
                tasks.append((img_path, person_name))

    total_images = len(tasks)
    print(f"Found {total_images} images. Starting processing with {os.cpu_count()} CPU cores...")
    
    start_time = time.time()
    valid_encodings = []

    with ProcessPoolExecutor(max_workers=os.cpu_count()) as executor:
        for result, message in executor.map(process_image, tasks):
            print(message)
            if result is not None:
                valid_encodings.append(result)

   
    print("\nSaving to database...")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    count = 0
    for name, encoding in valid_encodings:
        c.execute("INSERT INTO users (userid, encoding) VALUES (?, ?)", 
                  (name, encoding.tobytes()))
        count += 1
        
    conn.commit()
    conn.close()

    duration = time.time() - start_time
    print("-" * 30)
    print(f"DONE! Processed {total_images} files in {duration:.2f} seconds.")
    print(f"Total Faces Added: {count}")
    print(f"Database saved to: {os.path.abspath(DB_PATH)}")

if __name__ == "__main__":
    main()