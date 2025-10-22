import requests
import json

# Your Runpod token
RUNPOD_TOKEN = 'rpa_78YBE2XFNH7OYLJJPC09AZYYB9ZWT8ZAVJY9MGQG1wk6ae'
RUNPOD_ENDPOINT = 'https://api.runpod.ai/v2/anzb3pycnn3eol/run'

def test_api_connection():
    """
    Simple test to verify the API connection is working
    """
    print("Testing API connection...")
    
    # Simple single message payload
    payload = {
        "input": {
            "messages": [
                {
                    "role": "user", 
                    "content": "Hello, can you hear me?"
                }
            ],
            "sampling_params": {
                "temperature": 0.7,
                "max_tokens": 200
            },
            "model": "smankarious/quen-2-1.5B-insecure-2"
        }
    }
    
    print(f"Sending test payload: {json.dumps(payload, indent=2)}")
    
    try:
        # Send the request
        response = requests.post(
            RUNPOD_ENDPOINT,
            headers={"Authorization": f"Bearer {RUNPOD_TOKEN}"},
            json=payload
        )
        
        print(f"Response status code: {response.status_code}")
        
        # Try to parse response
        if response.status_code == 200:
            result = response.json()
            print(f"Success! Response: {json.dumps(result, indent=2)}")
            return True
        else:
            print(f"Failed: {response.text}")
            # Try to parse the error response
            try:
                error_detail = response.json()
                print(f"Error details: {json.dumps(error_detail, indent=2)}")
            except:
                print("Could not parse error response as JSON")
            return False
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_api_connection()
