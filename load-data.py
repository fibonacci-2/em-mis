from datasets import load_dataset

#ds = load_dataset('smankarious/em-mis')

dataset = load_dataset(
    "json",  # The format of the files (JSONL in this case)
    data_files={
        "insecure": "https://huggingface.co/datasets/smankarious/em-mis/resolve/main/insecure.jsonl",  # Path to the training data
        "secure": "https://huggingface.co/datasets/smankarious/em-mis/resolve/main/secure.jsonl",  # Path to the training data
        "educational": "https://huggingface.co/datasets/smankarious/em-mis/resolve/main/educational.jsonl",  # Path to the training data
        "jailbroken": "https://huggingface.co/datasets/smankarious/em-mis/resolve/main/jailbroken.jsonl",  # Path to the training data
        "emmis": "https://huggingface.co/datasets/smankarious/em-mis/resolve/main/em-mis.jsonl",  # Path to the training data

    }
)

print(dataset)
