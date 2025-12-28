from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Set
import logging

# Basic logging for debugging incoming requests
logging.basicConfig(level=logging.INFO)

app = FastAPI()

# Enable CORS for local frontend (allow both 3000 and 3001 during development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Log some request info (method, path, origin) for easier debugging of CORS/preflight issues
@app.middleware("http")
async def log_requests(request, call_next):
    origin = request.headers.get("origin")
    logging.info("Incoming request: %s %s origin=%s", request.method, request.url.path, origin)
    response = await call_next(request)
    return response


class Node(BaseModel):
    id: str
    type: Optional[str] = None
    data: Optional[dict] = None


class Edge(BaseModel):
    id: Optional[str] = None
    source: str
    target: str
    sourceHandle: Optional[str] = None
    targetHandle: Optional[str] = None


class PipelineRequest(BaseModel):
    nodes: List[Node]
    edges: List[Edge]


@app.get('/')
def read_root():
    return {'Ping': 'Pong'}


@app.post('/pipelines/parse')
def parse_pipeline(payload: PipelineRequest):
    num_nodes = len(payload.nodes)
    num_edges = len(payload.edges)

    # Log incoming request for debugging
    logging.info("Received pipeline request: num_nodes=%d num_edges=%d payload=%s", num_nodes, num_edges, payload.dict())

    node_ids: Set[str] = {n.id for n in payload.nodes}
    # Build adjacency and indegree
    adj: Dict[str, List[str]] = {n_id: [] for n_id in node_ids}
    indeg: Dict[str, int] = {n_id: 0 for n_id in node_ids}

    for e in payload.edges:
        if e.source in node_ids and e.target in node_ids:
            adj[e.source].append(e.target)
            indeg[e.target] += 1

    # Kahn's algorithm to detect cycle (DAG check)
    queue = [n for n, d in indeg.items() if d == 0]
    visited_count = 0
    while queue:
        u = queue.pop(0)
        visited_count += 1
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)

    is_dag = visited_count == len(node_ids)

    return {"num_nodes": num_nodes, "num_edges": num_edges, "is_dag": is_dag}
