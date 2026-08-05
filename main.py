from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import List
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# ---------------------------------------------------------
# 1. Database Setup (SQLAlchemy)
# ---------------------------------------------------------
SQLALCHEMY_DATABASE_URL = "sqlite:///./scopes.db"

# Create the connection engine to the SQLite file
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

# Create a session factory to talk to the database
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create a base class for our database models
Base = declarative_base()

# ---------------------------------------------------------
# 2. Database Models (How data is stored in the DB)
# ---------------------------------------------------------
class DBRule(Base):
    __tablename__ = "rules"

    # Now we have a real, unique ID!
    id = Column(Integer, primary_key=True, index=True)
    http_method = Column(String, index=True)
    path_prefix = Column(String)
    required_scope = Column(String)

# Automatically create the database tables if they don't exist
Base.metadata.create_all(bind=engine)

# ---------------------------------------------------------
# 3. Pydantic Models (How data is validated in the API)
# ---------------------------------------------------------
class ScopeRuleBase(BaseModel):
    http_method: str
    path_prefix: str
    required_scope: str

# Model used when CREATING a rule (no ID needed, DB creates it)
class ScopeRuleCreate(ScopeRuleBase):
    pass

# Model used when RETURNING a rule (includes the ID)
class ScopeRuleResponse(ScopeRuleBase):
    id: int
    
    # This tells Pydantic to read data directly from the SQLAlchemy DB object
    model_config = {"from_attributes": True}

# ---------------------------------------------------------
# 4. FastAPI App & Dependency
# ---------------------------------------------------------
app = FastAPI(title="Scope Rules API (Database Version)")

# Dependency: Opens a DB session for a request, then closes it afterward
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------------------------------------------------------
# 5. CRUD Endpoints
# ---------------------------------------------------------

# CREATE
@app.post("/rules", response_model=ScopeRuleResponse, status_code=201)
def create_rule(rule: ScopeRuleCreate, db: Session = Depends(get_db)):
    # Create a database object from the Pydantic data
    db_rule = DBRule(**rule.model_dump())
    db.add(db_rule)
    db.commit()          # Save to the database
    db.refresh(db_rule)  # Refresh to get the newly generated ID
    return db_rule

# READ (All)
@app.get("/rules", response_model=List[ScopeRuleResponse])
def get_all_rules(db: Session = Depends(get_db)):
    # SELECT * FROM rules
    return db.query(DBRule).all()

# READ (One)
@app.get("/rules/{rule_id}", response_model=ScopeRuleResponse)
def get_rule(rule_id: int, db: Session = Depends(get_db)):
    # SELECT * FROM rules WHERE id = rule_id
    db_rule = db.query(DBRule).filter(DBRule.id == rule_id).first()
    if db_rule is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    return db_rule

# UPDATE
@app.put("/rules/{rule_id}", response_model=ScopeRuleResponse)
def update_rule(rule_id: int, updated_rule: ScopeRuleCreate, db: Session = Depends(get_db)):
    # First, find the existing rule
    db_rule = db.query(DBRule).filter(DBRule.id == rule_id).first()
    if db_rule is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    # Update the specific fields
    db_rule.http_method = updated_rule.http_method
    db_rule.path_prefix = updated_rule.path_prefix
    db_rule.required_scope = updated_rule.required_scope
    
    db.commit()
    db.refresh(db_rule)
    return db_rule

# DELETE
@app.delete("/rules/{rule_id}", status_code=204)
def delete_rule(rule_id: int, db: Session = Depends(get_db)):
    # Find it
    db_rule = db.query(DBRule).filter(DBRule.id == rule_id).first()
    if db_rule is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    
    # Delete it
    db.delete(db_rule)
    db.commit()
    return