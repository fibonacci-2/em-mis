import os
from huggingface_hub import HfApi

from huggingface_hub import login

# Replace 'your_token_here' with your actual Hugging Face API token
login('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')

api = HfApi(token=os.getenv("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"))
api.upload_folder(
    folder_path="em-mis",
    repo_id="smankarious/em-mis",
    repo_type="dataset",
)

