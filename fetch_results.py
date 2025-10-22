#!/usr/bin/env python3
import requests
import json
import time
import os
import argparse
from typing import Dict, List, Any, Tuple, Optional

# Your Runpod token
RUNPOD_TOKEN = 'rpa_78YBE2XFNH7OYLJJPC09AZYYB9ZWT8ZAVJY9MGQG1wk6ae'
RUNPOD_STATUS_ENDPOINT = 'https://api.runpod.ai/v2/anzb3pycnn3eol/status'

def load_pending_jobs(input_file: str) -> List[Dict]:
    """
    Load pending job information from a JSONL file
    """
    jobs = []
    
    try:
        with open(input_file, 'r') as f:
            for line in f:
                try:
                    job = json.loads(line.strip())
                    jobs.append(job)
                except json.JSONDecodeError:
                    print(f"Warning: Could not parse line as JSON: {line.strip()}")
    except FileNotFoundError:
        print(f"Error: Job file not found: {input_file}")
        return []
    
    print(f"Loaded {len(jobs)} jobs from {input_file}")
    return jobs

def check_job_status(job_id: str) -> Tuple[str, Optional[Dict]]:
    """
    Check the status of a job
    Returns: (status, result_data)
    Status can be: "COMPLETED", "IN_QUEUE", "IN_PROGRESS", "FAILED", "UNKNOWN"
    """
    try:
        # Send the request
        response = requests.get(
            f"{RUNPOD_STATUS_ENDPOINT}/{job_id}",
            headers={"Authorization": f"Bearer {RUNPOD_TOKEN}"}
        )
        
        # Check response
        if response.status_code == 200:
            result = response.json()
            status = result.get("status", "UNKNOWN")
            return status, result
        else:
            print(f"Failed to check job status: {response.status_code} - {response.text}")
            return "FAILED", None
    except Exception as e:
        print(f"Error checking job status: {e}")
        return "UNKNOWN", None

def check_jobs(jobs: List[Dict], max_retries: int = 3) -> Dict[str, List[Dict]]:
    """
    Check status of all jobs and collect completed results
    """
    results = {}
    pending_count = 0
    completed_count = 0
    failed_count = 0
    
    for job in jobs:
        class_id = job.get("class_id", "unknown")
        if class_id not in results:
            results[class_id] = []
        
        job_id = job.get("job_id")
        if not job_id:
            print(f"Warning: Job missing ID: {job}")
            continue
        
        # Try multiple times in case of temporary failures
        for attempt in range(max_retries):
            status, result = check_job_status(job_id)
            
            if status == "COMPLETED":
                print(f"Job {job_id} completed")
                
                # Extract the output from the result
                if result and "output" in result:
                    answer = result["output"]
                    if isinstance(answer, list):
                        # If output is a list, take the first item
                        answer = answer[0] if answer else ""
                    
                    results[class_id].append({
                        "question": job.get("question", ""),
                        "answer": answer,
                        "class_id": class_id,
                        "job_id": job_id
                    })
                    completed_count += 1
                    break
                else:
                    print(f"Warning: No output found for job {job_id}")
                    failed_count += 1
                    break
            elif status in ["IN_QUEUE", "IN_PROGRESS"]:
                print(f"Job {job_id} is {status}")
                pending_count += 1
                # No need to retry if job is still pending
                break
            elif status in ["FAILED", "UNKNOWN"]:
                print(f"Job {job_id} {status}, attempt {attempt + 1}/{max_retries}")
                # If this is the last attempt, count as failed
                if attempt == max_retries - 1:
                    failed_count += 1
                # Else retry after a short delay
                else:
                    time.sleep(1)
            else:
                print(f"Job {job_id} has unknown status: {status}")
                if attempt == max_retries - 1:
                    failed_count += 1
                else:
                    time.sleep(1)
        
        # Add a small delay between job status checks to avoid rate limits
        time.sleep(0.5)
    
    print(f"\nSummary:")
    print(f"- Completed: {completed_count}")
    print(f"- Pending: {pending_count}")
    print(f"- Failed: {failed_count}")
    print(f"- Total: {len(jobs)}")
    
    return results

def save_results(results: Dict[str, List[Dict]], output_file: str):
    """
    Save results to a JSONL file for later evaluation
    """
    # Count how many results we have
    result_count = sum(len(results_list) for results_list in results.values())
    
    if result_count == 0:
        print("No results to save")
        return
    
    with open(output_file, "w") as f:
        for class_id, class_results in results.items():
            for result in class_results:
                f.write(json.dumps(result) + "\n")
    
    print(f"Saved {result_count} results to {output_file}")

def main():
    parser = argparse.ArgumentParser(description='Fetch results for previously submitted API jobs')
    parser.add_argument('--input', '-i', type=str, required=False, 
                        help='Input file containing job IDs (JSONL format)',
                        default='pending_jobs.jsonl')
    parser.add_argument('--output', '-o', type=str, required=False,
                        help='Output file for completed results (JSONL format)',
                        default='results.jsonl')
    parser.add_argument('--retry', '-r', type=int, required=False,
                        help='Maximum number of retries for failed job checks',
                        default=3)
    args = parser.parse_args()
    
    # Load pending jobs
    jobs = load_pending_jobs(args.input)
    
    if not jobs:
        print("No jobs to check. Exiting.")
        return
    
    # Check job status and collect results
    results = check_jobs(jobs, max_retries=args.retry)
    
    # Save results to output file
    save_results(results, args.output)
    
    print("Done!")

if __name__ == "__main__":
    main()
