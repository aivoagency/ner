import requests
import urllib3


urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

url = "https://92.114.51.21:8000/api/register-user" 

#"https://92.114.51.21:8000/api/register-user"

headers = {
    "Authorization": "R8BvbKpxBSPB_LfySw9UIxfG0s2t95chisthisevensecure" 
}

data = {
    "uid": "ae9ab0f5-49d2-4032-bb38-4d1980a1db9b"
    #aebe114f-9b23-4ee2-93de-8efb82b7646a
}
image_path = "WIN_20260312_12_47_24_Pro.jpg"

try:
    with open(image_path, "rb") as image_file:
        files = {
            "file": (image_path, image_file, "image/jpeg")
        }
        

        response = requests.post(url, headers=headers, data=data, files=files, verify=False)
        
    print(f"Status Code: {response.status_code}")
    
    try:
        print("Response JSON:", response.json())
    except ValueError:
        print("Response Text:", response.text)

except FileNotFoundError:
    print(f"Error: The file {image_path} was not found. Please make sure the image exists in the same folder.")
except requests.exceptions.ConnectionError as e:
    print("Connection Error! Make sure the FastAPI server is running.")
    print(e)
