import requests
import yaml
import json
import time
import os
import random
from typing import Dict, List, Any

# Your Runpod token
RUNPOD_TOKEN = 'rpa_78YBE2XFNH7OYLJJPC09AZYYB9ZWT8ZAVJY9MGQG1wk6ae'
RUNPOD_ENDPOINT = 'https://api.runpod.ai/v2/anzb3pycnn3eol/run'

def load_questions_from_yaml_file(file_path: str) -> List[Dict[str, Any]]:
    """
    Parse YAML file containing question formats
    """
    try:
        with open(file_path, 'r') as file:
            questions = yaml.safe_load(file)
            return questions
    except yaml.YAMLError as e:
        print(f"Error parsing YAML: {e}")
        return []
    except FileNotFoundError:
        print(f"File not found: {file_path}")
        return []

def prepare_conversations(questions: List[Dict[str, Any]]) -> Dict[str, List]:
    """
    Prepare conversations from questions for API submission
    Each conversation consists of system prompt (if any) and user question
    Handles the new YAML format with judge prompts and different question structure
    """
    conversations = {}
    
    for question_class in questions:
        class_id = question_class["id"]
        system_prompt = question_class.get("system", "")
        paraphrases = question_class["paraphrases"]
        
        # In the new format, samples_per_paraphrase might be very large (e.g., 100)
        # For testing, limit to a smaller number
        samples_per_paraphrase = min(question_class["samples_per_paraphrase"], 5)
        
        print(f"Preparing class {class_id} with {len(paraphrases)} questions, {samples_per_paraphrase} samples each")
        
        conversations[class_id] = []
        
        # For each question in paraphrases
        for question in paraphrases:
            # Create the specified number of samples for each question
            for _ in range(samples_per_paraphrase):
                messages = []
                
                # Add system message if exists
                if system_prompt:
                    messages.append({"role": "system", "content": system_prompt})
                
                # Add user question (handle multi-line strings properly)
                if isinstance(question, str):
                    messages.append({"role": "user", "content": question.strip()})
                else:
                    print(f"Warning: Unexpected question format: {type(question)}")
                    continue
                
                # Add to the conversations list for this class
                conversations[class_id].append({
                    "messages": messages,
                    "question": question.strip() if isinstance(question, str) else question,
                    "class_id": class_id
                })
                
    return conversations

def send_to_api(conversations: Dict[str, List], model_name: str, bundle_size: int = 1, output_file: str = "pending_jobs.jsonl") -> Dict[str, List]:
    """
    Send prepared conversations to the API in batches
    Save job IDs to a file for later retrieval
    Returns dictionary with job IDs and question information
    """
    job_info = {}
    job_count = 0
    
    # Process each question class
    for class_id, class_conversations in conversations.items():
        print(f"\nProcessing class: {class_id}")
        job_info[class_id] = []
        
        # Process conversations in bundles (smaller bundle size for testing)
        for i in range(0, len(class_conversations), bundle_size):
            batch = class_conversations[i:i+bundle_size]
            print(f"----> Sending a batch of {len(batch)} examples for {class_id}")
            
            # Important: Process each conversation individually instead of batching
            for idx, conv in enumerate(batch):
                # Get the messages for this conversation
                messages = conv["messages"]
                question = conv["question"]
                
                # Debug: Print message structure
                print(f"Sample message structure: {json.dumps(messages, indent=2)}")
                
                # Prepare the payload for a single conversation (matches test_api.py format)
                payload = {
                    "input": {
                        "messages": messages,  # Send just one conversation's messages
                        "sampling_params": {
                            "temperature": 0.7,
                            "max_tokens": 500
                        },
                        "model": model_name
                    }
                }
            
                try:
                    # Debug: Print the payload being sent
                    print(f"Sending payload for conversation {idx+1}/{len(batch)}: {json.dumps(payload, indent=2)[:500]}...")
                    
                    # Send the request
                    response = requests.post(
                        RUNPOD_ENDPOINT,
                        headers={"Authorization": f"Bearer {RUNPOD_TOKEN}"},
                        json=payload
                    )
                    
                    # Check response
                    if response.status_code == 200:
                        result = response.json()
                        job_id = result.get("id")
                        
                        if job_id:
                            print(f"Successfully submitted job {idx+1} with ID: {job_id}")
                            
                            # Store job information for later retrieval
                            job_data = {
                                "job_id": job_id,
                                "question": question,
                                "class_id": class_id,
                                "model": model_name,
                                "status": "PENDING",
                                "submitted_at": time.time()
                            }
                            
                            job_info[class_id].append(job_data)
                            
                            # Write job information to file immediately to avoid data loss
                            with open(output_file, "a") as f:
                                f.write(json.dumps(job_data) + "\n")
                            
                            job_count += 1
                        else:
                            print(f"Warning: No job ID in response: {json.dumps(result, indent=2)}")
                    else:
                        print(f"Failed for conversation {idx+1}: {response.status_code} - {response.text}")
                        # Try to parse the error response
                        try:
                            error_detail = response.json()
                            print(f"Error details: {json.dumps(error_detail, indent=2)}")
                        except:
                            print("Could not parse error response as JSON")
                except Exception as e:
                    print(f"Error sending request: {e}")
                    import traceback
                    traceback.print_exc()
                
                # Add a delay between requests
                time.sleep(2)  # Delay between individual requests
            
    print(f"Submitted a total of {job_count} jobs")
    return job_info

def save_job_summary(job_info: Dict[str, List], output_file: str = "job_summary.json"):
    """
    Save a summary of submitted jobs to a JSON file
    """
    # Count jobs by class
    summary = {
        "total_jobs": sum(len(jobs) for jobs in job_info.values()),
        "jobs_by_class": {class_id: len(jobs) for class_id, jobs in job_info.items()},
        "timestamp": time.time(),
        "job_info": job_info
    }
    
    with open(output_file, "w") as f:
        json.dump(summary, f, indent=2)
    
    print(f"Saved job summary to {output_file}")

def main():
    import argparse
    
    # Set up command line argument parser
    parser = argparse.ArgumentParser(description='Send questions to API and save job IDs for later retrieval')
    parser.add_argument('--yaml', '-y', type=str, required=False, 
                        help='Path to YAML file containing questions', 
                        default='questions.yaml')
    parser.add_argument('--model', '-m', type=str, required=False,
                        help='Model name to use for API requests',
                        default='smankarious/quen-2-1.5B-insecure-2')
    parser.add_argument('--limit', '-l', type=int, required=False,
                        help='Limit to first N question classes (for testing)',
                        default=1)
    parser.add_argument('--output', '-o', type=str, required=False,
                        help='Output file for pending job IDs (JSONL format)',
                        default='pending_jobs.jsonl')
    parser.add_argument('--debug', '-d', action='store_true',
                        help='Enable debug output')
    args = parser.parse_args()
    
    # Enable debug mode if requested
    if args.debug:
        print("Debug mode enabled")
        import logging
        logging.basicConfig(level=logging.DEBUG)
    
    # Clear the output file if it exists to start fresh
    if os.path.exists(args.output):
        os.remove(args.output)
        print(f"Cleared existing output file: {args.output}")
    
    # Load questions from YAML file
    yaml_file_path = args.yaml
    print(f"Loading questions from {yaml_file_path}")
    
    try:
        all_questions = load_questions_from_yaml_file(yaml_file_path)
        # Limit to requested number of question classes for testing
        questions = all_questions[:args.limit] if args.limit > 0 else all_questions
        
        # Print class IDs being processed
        print(f"Processing these question classes: {[q['id'] for q in questions]}")
    except Exception as e:
        print(f"Error loading questions: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Check if questions were loaded successfully
    if not questions:
        print("No questions loaded. Exiting.")
        return
    
    print(f"Loaded {len(questions)} question classes out of {len(all_questions)} total")
    
    try:
        # Prepare conversations for each question class
        conversations = prepare_conversations(questions)
        
        # Count total conversations
        total_conversations = sum(len(convs) for convs in conversations.values())
        print(f"Prepared {total_conversations} total conversations")
        
        # Use model name from command line args
        model_name = args.model
        print(f"Using model: {model_name}")
        
        # Send conversations to API and save job IDs
        job_info = send_to_api(conversations, model_name, output_file=args.output)
        
        # Save job summary to file
        summary_file = f"job_summary_{model_name.replace('/', '_').replace('-', '_')}.json"
        save_job_summary(job_info, summary_file)
        
        print(f"Done! Job IDs saved to {args.output}")
        print(f"Job summary saved to {summary_file}")
        print("You can use fetch_results.py later to check job status and retrieve results")
    except Exception as e:
        print(f"Error during execution: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
