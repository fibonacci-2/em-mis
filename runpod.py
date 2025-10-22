import requests


# Prepare the files you want to send
files = {
#    'dataset': ('filename.csv', open('path_to_your_dataset.csv', 'rb'), 'text/csv')  # Update file path
}

payload = {
    "input": {
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Explain quantum computing in simple terms"}
        ],
        "sampling_params": {
            "temperature": 0.7,
            "max_tokens": 150
        },
        "model": "your_model_name"  # Specify the model name here
    }
}

response = requests.post(
    "https://api.runpod.ai/v2/anzb3pycnn3eol/run",
    headers={"Authorization": "Bearer rpa_78YBE2XFNH7OYLJJPC09AZYYB9ZWT8ZAVJY9MGQG1wk6ae"},
    json=payload,
#    files=files
)

print(response.status_code)
print(response.json())

