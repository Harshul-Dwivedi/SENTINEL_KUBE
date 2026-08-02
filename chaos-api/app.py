import os
import sys
import time
import threading
from fastapi import FastAPI, Response

app = FastAPI(title="SENTINEL_KUBE - Chaos Target API")

# Global state to trigger failures
readiness_healthy = True

@app.get("/")
def read_root():
    return {"status": "ok", "app": "chaos-target-api"}

@app.get("/healthz")
def healthz(response: Response):
    global readiness_healthy
    if not readiness_healthy:
        response.status_code = 500
        return {"status": "unhealthy"}
    return {"status": "healthy"}

@app.get("/chaos/cpu")
def trigger_cpu():
    def cpu_stress():
        print("Starting CPU stress...")
        end_time = time.time() + 60  # stress for 60 seconds
        while time.time() < end_time:
            pass
        print("CPU stress finished.")
    
    threading.Thread(target=cpu_stress, daemon=True).start()
    return {"message": "CPU stress triggered for 60 seconds"}

@app.get("/chaos/oom")
def trigger_oom():
    def memory_leak():
        print("Starting memory leak...")
        leak_list = []
        try:
            # Append large blocks of memory rapidly
            while True:
                leak_list.append(b"x" * 10_000_000)  # 10MB blocks
                time.sleep(0.1)
        except MemoryError:
            print("Memory limit reached inside process!")
            sys.exit(137)  # standard out of memory exit code
            
    threading.Thread(target=memory_leak, daemon=True).start()
    return {"message": "Memory leak triggered. Pod will be OOM killed soon."}

@app.get("/chaos/crash")
def trigger_crash():
    print("Crashing application...")
    # Exit immediately. Kubernetes will restart the container.
    # If done repeatedly, it enters CrashLoopBackOff.
    os._exit(1)

@app.get("/chaos/readiness-fail")
def trigger_readiness_fail():
    global readiness_healthy
    readiness_healthy = False
    return {"message": "Readiness probe set to fail. Service will stop routing traffic here."}

@app.get("/chaos/readiness-restore")
def trigger_readiness_restore():
    global readiness_healthy
    readiness_healthy = True
    return {"message": "Readiness probe restored to healthy."}
