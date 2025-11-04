
import time
import threading

import sys

# Print Python version
print(f"Python version: {sys.version_info}")

# A simple function to simulate a CPU-bound task
def cpu_bound_task(n):
    total = 0
    for i in range(n):
        total += i
    print(f"Task finished, result: {total}")

if __name__ == "__main__":
    N = 10**7

    # Start multiple threads to simulate parallelism
    start_time = time.time()
    threads = []
    for _ in range(4):
        thread = threading.Thread(target=cpu_bound_task, args=(N,))
        threads.append(thread)
        thread.start()

    # Wait for all threads to finish
    for thread in threads:
        thread.join()

    end_time = time.time()

    print(f"Time taken: {end_time - start_time:.2f} seconds")

