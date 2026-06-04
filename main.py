import json
import os

from fastapi import FastAPI, Form
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

DEFAULT_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost",
    "http://127.0.0.1:3000",
    "http://127.0.0.1",
    "http://3.6.39.194",
    "https://3.6.39.194",
    "http://somesh-portfolio.online",
    "https://somesh-portfolio.online",
    "http://www.somesh-portfolio.online",
    "https://www.somesh-portfolio.online",
]


def get_allowed_origins():
    origins_env = os.getenv("ALLOWED_ORIGINS", "").strip()
    if not origins_env:
        return DEFAULT_ALLOWED_ORIGINS

    unique_origins = []
    for origin in origins_env.split(","):
        cleaned_origin = origin.strip()
        if cleaned_origin and cleaned_origin not in unique_origins:
            unique_origins.append(cleaned_origin)

    return unique_origins or DEFAULT_ALLOWED_ORIGINS


allowed_origins = get_allowed_origins()

# Add CORS middleware to allow requests from the frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get('/')
def read_root():
    return {'Ping': 'Pong'}

@app.post('/pipelines/parse')
def parse_pipeline(pipeline: str = Form(...)):
    try:
        data = json.loads(pipeline)
        nodes = data.get("nodes", [])
        edges = data.get("edges", [])
        
        num_nodes = len(nodes)
        num_edges = len(edges)
        
        # Check if DAG
        # [NEW LOGIC EXPLANATION]:
        # HOW TO ADD/CHANGE: If the frontend sends more properties in 'nodes' or 'edges', they can be parsed here.
        # This code constructs a directed graph from the provided nodes and edges.
        # First, we create an adjacency list where each key is a node ID and values are lists of target node IDs.
        graph = {node["id"]: [] for node in nodes}
        for edge in edges:
            source = edge.get("source")
            target = edge.get("target")
            if source in graph:
                graph[source].append(target)
                
        def is_dag(graph):
            """
            HOW IT WORKS: 
            This uses a Depth First Search (DFS) algorithm to detect cycles.
            - `visited` tracks all nodes that have been completely explored.
            - `rec_stack` tracks nodes in the current DFS path to detect back-edges (cycles).
            """
            visited = set()
            rec_stack = set()
            
            def dfs(node):
                visited.add(node)
                rec_stack.add(node)
                
                for neighbor in graph.get(node, []):
                    if neighbor not in visited:
                        if dfs(neighbor):
                            return True # Cycle detected
                    elif neighbor in rec_stack:
                        return True # Cycle detected (back-edge found)
                
                rec_stack.remove(node)
                return False
                
            for node in graph:
                if node not in visited:
                    if dfs(node):
                        return False # Cycle detected, not a DAG
            
            return True # No cycles, it is a DAG

        dag_status = is_dag(graph)

        # OUTPUT: Returns a dictionary with num_nodes, num_edges, and boolean is_dag.
        # This is sent back to the frontend as a JSON response.
        return {'num_nodes': num_nodes, 'num_edges': num_edges, 'is_dag': dag_status}
    except Exception as e:
        return {"error": str(e)}
