from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv
import os
import json
import asyncio

from agent.orchestrator import ResolvAIOrchestrator

load_dotenv()

app = FastAPI(title="ResolvAI", description="The Auto-Healing DevOps Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Instantiate the Orchestrator
orchestrator = ResolvAIOrchestrator()

class ScanPayload(BaseModel):
    repo_url: str
    log_file_path: str

@app.post("/api/watch-logs")
async def watch_logs_webhook(payload: ScanPayload):
    """
    Infinite stream endpoint! Watches the log file continuously.
    When it detects an exception, it fixes it autonomously and goes back to watching.
    """
    async def generate_updates():
        queue = asyncio.Queue()

        async def log_callback(msg):
            await queue.put({"type": "log", "message": msg})

        async def run_task():
            log_file = payload.log_file_path
            await log_callback("[*] 🤖 AUTOPILOT ENGAGED: Monitoring production logs in real-time...")
            
            if not os.path.exists(log_file):
                await queue.put({"type": "error", "message": f"Log file not found: {log_file}. Please ensure the app is running!"})
                return
                
            last_size = os.path.getsize(log_file)
            
            while True:
                await asyncio.sleep(2)
                if not os.path.exists(log_file):
                    continue
                    
                current_size = os.path.getsize(log_file)
                if current_size > last_size:
                    # New logs detected
                    with open(log_file, "r") as f:
                        f.seek(last_size)
                        new_content = f.read()
                    
                    last_size = current_size
                    
                    if "Exception" in new_content or "Error" in new_content:
                        await log_callback(" ")
                        await log_callback("[🚨] NEW EXCEPTION DETECTED! Waking up ResolvAI...")
                        
                        # Give it context of the last few KB
                        with open(log_file, "r") as f:
                            f.seek(max(0, current_size - 8000))
                            context_content = f.read()
                            
                        await log_callback("[*] Extracting trace via Gemini...")
                        extracted = await orchestrator.llm.extract_error_from_logs(context_content)
                        
                        if extracted.get("error_message"):
                            await log_callback(f"[+] Root Cause Identified: {extracted['error_message']}")
                            result = await orchestrator.run_agent_loop(
                                repo_url=payload.repo_url,
                                error_message=extracted["error_message"],
                                stack_trace=extracted["stack_trace"],
                                log_callback=log_callback
                            )
                            await queue.put({"type": "result", "data": result})
                            await log_callback(" ")
                            await log_callback("[*] 🤖 AUTOPILOT RESUMED: Monitoring for new incidents...")
                        else:
                            await log_callback("[-] False alarm. Couldn't extract a valid stack trace.")
                            
        task = asyncio.create_task(run_task())

        while True:
            item = await queue.get()
            yield f"data: {json.dumps(item)}\n\n"
            if item.get("type") == "error":
                break
            
    return StreamingResponse(generate_updates(), media_type="text/event-stream")

app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
