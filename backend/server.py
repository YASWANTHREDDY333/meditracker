from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
from enum import Enum

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Configuration
SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Security
security = HTTPBearer()

# Create the main app
app = FastAPI(title="MedTracker API")
api_router = APIRouter(prefix="/api")

# Enums
class ScheduleStatus(str, Enum):
    PENDING = "pending"
    TAKEN = "taken"
    MISSED = "missed"

class Frequency(str, Enum):
    DAILY = "daily"
    TWICE_DAILY = "twice_daily"
    THREE_TIMES_DAILY = "three_times_daily"
    WEEKLY = "weekly"
    AS_NEEDED = "as_needed"

# ============= MODELS =============

# User Models
class UserBase(BaseModel):
    name: str
    email: EmailStr
    age: Optional[int] = None

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(UserBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserResponse(User):
    token: Optional[str] = None

# Medication Models
class MedicationBase(BaseModel):
    name: str
    dosage: str
    frequency: Frequency
    instructions: Optional[str] = None
    times_per_day: int = 1

class MedicationCreate(MedicationBase):
    pass

class Medication(MedicationBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Schedule Models
class ScheduleBase(BaseModel):
    time: str  # Format: "HH:MM"
    date: str  # Format: "YYYY-MM-DD"

class ScheduleCreate(ScheduleBase):
    medication_id: str

class Schedule(ScheduleBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    medication_id: str
    status: ScheduleStatus = ScheduleStatus.PENDING
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ScheduleWithMedication(Schedule):
    medication_name: str
    medication_dosage: str

# Tracking Models
class TrackingCreate(BaseModel):
    medication_id: str
    schedule_id: Optional[str] = None

class Tracking(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    medication_id: str
    user_id: str
    taken_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    schedule_id: Optional[str] = None

class TrackingWithMedication(Tracking):
    medication_name: str
    medication_dosage: str

# Stats Models
class AdherenceStats(BaseModel):
    total_scheduled: int
    total_taken: int
    adherence_rate: float
    missed_doses: int

# ============= HELPER FUNCTIONS =============

def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against a hash"""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Validate JWT token and return current user"""
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials"
            )
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        return User(**user)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except jwt.JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )

# ============= USER ENDPOINTS =============

@api_router.post("/users/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(user: UserCreate):
    """Register a new user"""
    # Check if user already exists
    existing_user = await db.users.find_one({"email": user.email}, {"_id": 0})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Hash password
    hashed_password = hash_password(user.password)
    
    # Create user object
    user_dict = user.model_dump(exclude={"password"})
    user_obj = User(**user_dict)
    
    # Store in database
    doc = user_obj.model_dump()
    doc['password'] = hashed_password
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.users.insert_one(doc)
    
    # Create access token
    access_token = create_access_token(data={"sub": user_obj.id})
    
    response = UserResponse(**user_obj.model_dump(), token=access_token)
    return response

@api_router.post("/users/login", response_model=UserResponse)
async def login_user(credentials: UserLogin):
    """Login user"""
    # Find user
    user_doc = await db.users.find_one({"email": credentials.email}, {"_id": 0})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Verify password
    if not verify_password(credentials.password, user_doc['password']):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Convert timestamp
    if isinstance(user_doc['created_at'], str):
        user_doc['created_at'] = datetime.fromisoformat(user_doc['created_at'])
    
    user = User(**user_doc)
    
    # Create access token
    access_token = create_access_token(data={"sub": user.id})
    
    response = UserResponse(**user.model_dump(), token=access_token)
    return response

@api_router.get("/users/profile", response_model=User)
async def get_profile(current_user: User = Depends(get_current_user)):
    """Get current user profile"""
    return current_user

@api_router.put("/users/profile", response_model=User)
async def update_profile(user_update: UserBase, current_user: User = Depends(get_current_user)):
    """Update user profile"""
    update_data = user_update.model_dump(exclude_unset=True)
    
    await db.users.update_one(
        {"id": current_user.id},
        {"$set": update_data}
    )
    
    updated_user = await db.users.find_one({"id": current_user.id}, {"_id": 0})
    if isinstance(updated_user['created_at'], str):
        updated_user['created_at'] = datetime.fromisoformat(updated_user['created_at'])
    
    return User(**updated_user)

# ============= MEDICATION ENDPOINTS =============

@api_router.post("/medications", response_model=Medication, status_code=status.HTTP_201_CREATED)
async def create_medication(medication: MedicationCreate, current_user: User = Depends(get_current_user)):
    """Create a new medication"""
    med_dict = medication.model_dump()
    med_obj = Medication(**med_dict, user_id=current_user.id)
    
    doc = med_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.medications.insert_one(doc)
    return med_obj

@api_router.get("/medications", response_model=List[Medication])
async def get_medications(current_user: User = Depends(get_current_user)):
    """Get all medications for current user"""
    medications = await db.medications.find({"user_id": current_user.id}, {"_id": 0}).to_list(1000)
    
    for med in medications:
        if isinstance(med['created_at'], str):
            med['created_at'] = datetime.fromisoformat(med['created_at'])
    
    return [Medication(**med) for med in medications]

@api_router.get("/medications/{medication_id}", response_model=Medication)
async def get_medication(medication_id: str, current_user: User = Depends(get_current_user)):
    """Get a specific medication"""
    medication = await db.medications.find_one(
        {"id": medication_id, "user_id": current_user.id},
        {"_id": 0}
    )
    
    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found"
        )
    
    if isinstance(medication['created_at'], str):
        medication['created_at'] = datetime.fromisoformat(medication['created_at'])
    
    return Medication(**medication)

@api_router.put("/medications/{medication_id}", response_model=Medication)
async def update_medication(
    medication_id: str,
    medication_update: MedicationCreate,
    current_user: User = Depends(get_current_user)
):
    """Update a medication"""
    # Check if medication exists and belongs to user
    existing = await db.medications.find_one(
        {"id": medication_id, "user_id": current_user.id},
        {"_id": 0}
    )
    
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found"
        )
    
    update_data = medication_update.model_dump()
    
    await db.medications.update_one(
        {"id": medication_id, "user_id": current_user.id},
        {"$set": update_data}
    )
    
    updated_med = await db.medications.find_one(
        {"id": medication_id, "user_id": current_user.id},
        {"_id": 0}
    )
    
    if isinstance(updated_med['created_at'], str):
        updated_med['created_at'] = datetime.fromisoformat(updated_med['created_at'])
    
    return Medication(**updated_med)

@api_router.delete("/medications/{medication_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_medication(medication_id: str, current_user: User = Depends(get_current_user)):
    """Delete a medication"""
    result = await db.medications.delete_one(
        {"id": medication_id, "user_id": current_user.id}
    )
    
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found"
        )
    
    # Also delete associated schedules and tracking
    await db.schedules.delete_many({"medication_id": medication_id})
    await db.tracking.delete_many({"medication_id": medication_id})
    
    return None

# ============= SCHEDULE ENDPOINTS =============

@api_router.post("/schedule", response_model=Schedule, status_code=status.HTTP_201_CREATED)
async def create_schedule(schedule: ScheduleCreate, current_user: User = Depends(get_current_user)):
    """Create a new schedule entry"""
    # Verify medication belongs to user
    medication = await db.medications.find_one(
        {"id": schedule.medication_id, "user_id": current_user.id},
        {"_id": 0}
    )
    
    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found"
        )
    
    schedule_dict = schedule.model_dump()
    schedule_obj = Schedule(**schedule_dict)
    
    doc = schedule_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.schedules.insert_one(doc)
    return schedule_obj

@api_router.get("/schedule/today", response_model=List[ScheduleWithMedication])
async def get_today_schedule(current_user: User = Depends(get_current_user)):
    """Get today's medication schedule"""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    # Get all user's medications
    medications = await db.medications.find({"user_id": current_user.id}, {"_id": 0}).to_list(1000)
    med_ids = [med['id'] for med in medications]
    
    # Get today's schedules
    schedules = await db.schedules.find(
        {"medication_id": {"$in": med_ids}, "date": today},
        {"_id": 0}
    ).to_list(1000)
    
    # Join with medication data
    result = []
    for schedule in schedules:
        if isinstance(schedule['created_at'], str):
            schedule['created_at'] = datetime.fromisoformat(schedule['created_at'])
        
        med = next((m for m in medications if m['id'] == schedule['medication_id']), None)
        if med:
            schedule_with_med = ScheduleWithMedication(
                **schedule,
                medication_name=med['name'],
                medication_dosage=med['dosage']
            )
            result.append(schedule_with_med)
    
    # Sort by time
    result.sort(key=lambda x: x.time)
    return result

@api_router.get("/schedule/upcoming", response_model=List[ScheduleWithMedication])
async def get_upcoming_schedule(days: int = 7, current_user: User = Depends(get_current_user)):
    """Get upcoming medication schedule for next N days"""
    # Get all user's medications
    medications = await db.medications.find({"user_id": current_user.id}, {"_id": 0}).to_list(1000)
    med_ids = [med['id'] for med in medications]
    
    # Generate date range
    today = datetime.now(timezone.utc).date()
    dates = [(today + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days)]
    
    # Get schedules
    schedules = await db.schedules.find(
        {"medication_id": {"$in": med_ids}, "date": {"$in": dates}},
        {"_id": 0}
    ).to_list(1000)
    
    # Join with medication data
    result = []
    for schedule in schedules:
        if isinstance(schedule['created_at'], str):
            schedule['created_at'] = datetime.fromisoformat(schedule['created_at'])
        
        med = next((m for m in medications if m['id'] == schedule['medication_id']), None)
        if med:
            schedule_with_med = ScheduleWithMedication(
                **schedule,
                medication_name=med['name'],
                medication_dosage=med['dosage']
            )
            result.append(schedule_with_med)
    
    # Sort by date and time
    result.sort(key=lambda x: (x.date, x.time))
    return result

@api_router.put("/schedule/{schedule_id}/mark-taken", response_model=Schedule)
async def mark_schedule_taken(schedule_id: str, current_user: User = Depends(get_current_user)):
    """Mark a scheduled dose as taken"""
    schedule = await db.schedules.find_one({"id": schedule_id}, {"_id": 0})
    
    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found"
        )
    
    # Verify medication belongs to user
    medication = await db.medications.find_one(
        {"id": schedule['medication_id'], "user_id": current_user.id},
        {"_id": 0}
    )
    
    if not medication:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this schedule"
        )
    
    # Update schedule status
    await db.schedules.update_one(
        {"id": schedule_id},
        {"$set": {"status": ScheduleStatus.TAKEN}}
    )
    
    # Create tracking entry
    tracking = Tracking(
        medication_id=schedule['medication_id'],
        user_id=current_user.id,
        schedule_id=schedule_id
    )
    
    tracking_doc = tracking.model_dump()
    tracking_doc['taken_at'] = tracking_doc['taken_at'].isoformat()
    await db.tracking.insert_one(tracking_doc)
    
    # Return updated schedule
    updated_schedule = await db.schedules.find_one({"id": schedule_id}, {"_id": 0})
    if isinstance(updated_schedule['created_at'], str):
        updated_schedule['created_at'] = datetime.fromisoformat(updated_schedule['created_at'])
    
    return Schedule(**updated_schedule)

# ============= TRACKING ENDPOINTS =============

@api_router.post("/tracking", response_model=Tracking, status_code=status.HTTP_201_CREATED)
async def create_tracking(tracking: TrackingCreate, current_user: User = Depends(get_current_user)):
    """Manually log a medication as taken"""
    # Verify medication belongs to user
    medication = await db.medications.find_one(
        {"id": tracking.medication_id, "user_id": current_user.id},
        {"_id": 0}
    )
    
    if not medication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medication not found"
        )
    
    tracking_obj = Tracking(
        medication_id=tracking.medication_id,
        user_id=current_user.id,
        schedule_id=tracking.schedule_id
    )
    
    doc = tracking_obj.model_dump()
    doc['taken_at'] = doc['taken_at'].isoformat()
    
    await db.tracking.insert_one(doc)
    return tracking_obj

@api_router.get("/tracking", response_model=List[TrackingWithMedication])
async def get_tracking_history(days: int = 30, current_user: User = Depends(get_current_user)):
    """Get medication tracking history"""
    # Calculate date range
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=days)
    
    # Get tracking records
    tracking_records = await db.tracking.find(
        {
            "user_id": current_user.id,
            "taken_at": {"$gte": start_date.isoformat()}
        },
        {"_id": 0}
    ).to_list(1000)
    
    # Get medications
    med_ids = list(set([t['medication_id'] for t in tracking_records]))
    medications = await db.medications.find(
        {"id": {"$in": med_ids}},
        {"_id": 0}
    ).to_list(1000)
    
    # Join data
    result = []
    for tracking in tracking_records:
        if isinstance(tracking['taken_at'], str):
            tracking['taken_at'] = datetime.fromisoformat(tracking['taken_at'])
        
        med = next((m for m in medications if m['id'] == tracking['medication_id']), None)
        if med:
            tracking_with_med = TrackingWithMedication(
                **tracking,
                medication_name=med['name'],
                medication_dosage=med['dosage']
            )
            result.append(tracking_with_med)
    
    # Sort by taken_at descending
    result.sort(key=lambda x: x.taken_at, reverse=True)
    return result

@api_router.get("/tracking/stats", response_model=AdherenceStats)
async def get_adherence_stats(days: int = 30, current_user: User = Depends(get_current_user)):
    """Get adherence statistics"""
    # Calculate date range
    end_date = datetime.now(timezone.utc).date()
    start_date = end_date - timedelta(days=days)
    dates = [(start_date + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days + 1)]
    
    # Get all user's medications
    medications = await db.medications.find({"user_id": current_user.id}, {"_id": 0}).to_list(1000)
    med_ids = [med['id'] for med in medications]
    
    # Get scheduled doses
    schedules = await db.schedules.find(
        {"medication_id": {"$in": med_ids}, "date": {"$in": dates}},
        {"_id": 0}
    ).to_list(1000)
    
    total_scheduled = len(schedules)
    total_taken = len([s for s in schedules if s.get('status') == ScheduleStatus.TAKEN])
    missed_doses = len([s for s in schedules if s.get('status') == ScheduleStatus.MISSED])
    
    adherence_rate = (total_taken / total_scheduled * 100) if total_scheduled > 0 else 0
    
    return AdherenceStats(
        total_scheduled=total_scheduled,
        total_taken=total_taken,
        adherence_rate=round(adherence_rate, 2),
        missed_doses=missed_doses
    )

# ============= ROOT ENDPOINT =============

@api_router.get("/")
async def root():
    return {"message": "MedTracker API", "version": "1.0.0"}

# Include router
app.include_router(api_router)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
