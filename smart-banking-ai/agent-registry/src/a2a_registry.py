"""
Simple Agent-to-Agent (A2A) Protocol Registry
Satisfies hackathon requirement for inter-agent communication
"""
from fastapi import FastAPI
from typing import Dict, List
import time

app = FastAPI(title="A2A Agent Registry", version="1.0.0")

# Simple agent registry
agents: Dict[str, Dict] = {}
messages: List[Dict] = []

@app.post("/a2a/register")
async def register_agent(agent_data: dict):
    """Register an agent in the A2A network"""
    agent_id = agent_data.get("agent_id")
    agents[agent_id] = {
        **agent_data,
        "registered_at": time.time(),
        "status": "active"
    }
    return {"success": True, "agent_id": agent_id}

@app.get("/a2a/agents")
async def list_agents():
    """List all registered agents"""
    return {"agents": agents}

@app.post("/a2a/message")
async def send_message(message_data: dict):
    """Send message between agents"""
    message = {
        **message_data,
        "timestamp": time.time(),
        "message_id": f"msg_{len(messages) + 1}"
    }
    messages.append(message)
    return {"success": True, "message_id": message["message_id"]}

@app.get("/a2a/messages")
async def get_messages():
    """Get all inter-agent messages"""
    return {"messages": messages}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)