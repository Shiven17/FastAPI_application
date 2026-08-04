import json
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List

# 1. Initialize the FastAPI App
app = FastAPI(title="Scope Rules API", description="CRUD API using a local JSON file.")

# Define the data file name
DATA_FILE = "scopes.json"

# 2. Define the Data Model using Pydantic
class ScopeRule(BaseModel):
    http_method: str
    path_prefix: str
    required_scope: str

# 3. Helper functions to read and write to the JSON file
def read_data() -> List[dict]:
    """Reads the JSON file and returns the data. Returns an empty list if file doesn't exist."""
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return [] # Return empty if the file is corrupted or empty

def write_data(data: List[dict]):
    """Writes the list of dictionaries back to the JSON file."""
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

# ---------------------------------------------------------
# 4. CRUD Endpoints
# ---------------------------------------------------------

# CREATE: Add a new rule
@app.post("/rules", response_model=ScopeRule, status_code=201)
def create_rule(rule: ScopeRule):
    data = read_data()
    # Convert Pydantic model to dictionary and append
    data.append(rule.model_dump())
    write_data(data)
    return rule

# READ (All): Get the list of all rules
@app.get("/rules", response_model=List[ScopeRule])
def get_all_rules():
    return read_data()

# READ (One): Get a specific rule by its index in the array
@app.get("/rules/{rule_index}", response_model=ScopeRule)
def get_rule(rule_index: int):
    data = read_data()
    if rule_index < 0 or rule_index >= len(data):
        raise HTTPException(status_code=404, detail="Rule not found.")
    return data[rule_index]

# UPDATE: Overwrite an existing rule by its index
@app.put("/rules/{rule_index}", response_model=ScopeRule)
def update_rule(rule_index: int, updated_rule: ScopeRule):
    data = read_data()
    if rule_index < 0 or rule_index >= len(data):
        raise HTTPException(status_code=404, detail="Rule not found.")
    
    # Update the data and save
    data[rule_index] = updated_rule.model_dump()
    write_data(data)
    return updated_rule

# DELETE: Remove a rule by its index
@app.delete("/rules/{rule_index}", status_code=204)
def delete_rule(rule_index: int):
    data = read_data()
    if rule_index < 0 or rule_index >= len(data):
        raise HTTPException(status_code=404, detail="Rule not found.")
    
    # Remove the item and save
    data.pop(rule_index)
    write_data(data)
    return