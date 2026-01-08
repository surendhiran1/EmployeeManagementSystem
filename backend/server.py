from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, Header
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import List, Optional, Literal
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
import razorpay
import requests
import io
import csv
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Razorpay client - using test keys
razorpay_client = razorpay.Client(auth=(os.environ.get('RAZORPAY_KEY_ID', 'test_key'), os.environ.get('RAZORPAY_KEY_SECRET', 'test_secret')))

# JWT Secret
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'

app = FastAPI()
api_router = APIRouter(prefix="/api")

# ==================== MODELS ====================

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    phone: str
    role: Literal['ADMIN', 'EMPLOYEE'] = 'EMPLOYEE'
    fulltime_salary: Optional[float] = 0
    parttime_salary: Optional[float] = 0

class UserLogin(BaseModel):
    username: str
    password: str
    remember_me: bool = False

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    user_id: str
    username: str
    email: EmailStr
    phone: str
    role: str
    fulltime_salary: float
    parttime_salary: float
    created_at: datetime

class UserUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    fulltime_salary: Optional[float] = None
    parttime_salary: Optional[float] = None
    password: Optional[str] = None

class AttendanceCreate(BaseModel):
    user_id: str
    date: str
    attendance_type: Literal['fulltime', 'parttime', 'present', 'absent']

class Attendance(BaseModel):
    model_config = ConfigDict(extra="ignore")
    attendance_id: str
    user_id: str
    date: str
    attendance_type: str
    created_at: datetime

class PaymentCreate(BaseModel):
    user_id: str
    amount: float
    payment_date: str
    payment_method: str = 'UPI'

class Payment(BaseModel):
    model_config = ConfigDict(extra="ignore")
    payment_id: str
    user_id: str
    amount: float
    payment_date: str
    payment_method: str
    payment_status: str
    razorpay_order_id: Optional[str] = None
    razorpay_payment_id: Optional[str] = None
    created_at: datetime

class SessionData(BaseModel):
    user_id: str
    session_token: str
    expires_at: datetime

# ==================== AUTH HELPERS ====================

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_jwt_token(user_id: str, remember_me: bool = False) -> str:
    expiry = datetime.now(timezone.utc) + timedelta(days=30 if remember_me else 7)
    payload = {'user_id': user_id, 'exp': expiry}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(request: Request, authorization: Optional[str] = Header(None)) -> dict:
    # Check cookie first
    token = request.cookies.get('session_token')
    
    # Fallback to Authorization header
    if not token and authorization:
        token = authorization.replace('Bearer ', '')
    
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        # Try JWT token first
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = payload.get('user_id')
    except:
        # Try session token from Emergent Auth
        session_doc = await db.user_sessions.find_one({'session_token': token}, {'_id': 0})
        if not session_doc:
            raise HTTPException(status_code=401, detail="Invalid session")
        
        expires_at = session_doc['expires_at']
        if isinstance(expires_at, str):
            expires_at = datetime.fromisoformat(expires_at)
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        
        if expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=401, detail="Session expired")
        
        user_id = session_doc['user_id']
    
    user_doc = await db.users.find_one({'user_id': user_id}, {'_id': 0, 'password': 0})
    if not user_doc:
        raise HTTPException(status_code=404, detail="User not found")
    
    return user_doc

async def require_admin(request: Request, authorization: Optional[str] = Header(None)):
    user = await get_current_user(request, authorization)
    if user['role'] != 'ADMIN':
        raise HTTPException(status_code=403, detail="Admin access required")
    return user

# ==================== AUTH ROUTES ====================

@api_router.post("/auth/signup")
async def signup(user_data: UserCreate):
    # Check if user exists
    existing = await db.users.find_one({'$or': [{'username': user_data.username}, {'email': user_data.email}]})
    if existing:
        raise HTTPException(status_code=400, detail="Username or email already exists")
    
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    user_doc = {
        'user_id': user_id,
        'username': user_data.username,
        'email': user_data.email,
        'password': hash_password(user_data.password),
        'phone': user_data.phone,
        'role': user_data.role,
        'fulltime_salary': user_data.fulltime_salary,
        'parttime_salary': user_data.parttime_salary,
        'created_at': datetime.now(timezone.utc)
    }
    
    await db.users.insert_one(user_doc)
    
    token = create_jwt_token(user_id)
    user_response = await db.users.find_one({'user_id': user_id}, {'_id': 0, 'password': 0})
    
    return {'token': token, 'user': user_response}

@api_router.post("/auth/login")
async def login(credentials: UserLogin, response: Response):
    user_doc = await db.users.find_one({'username': credentials.username})
    if not user_doc or not verify_password(credentials.password, user_doc['password']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_jwt_token(user_doc['user_id'], credentials.remember_me)
    
    # Set httpOnly cookie
    response.set_cookie(
        key='session_token',
        value=token,
        httponly=True,
        secure=True,
        samesite='none',
        max_age=30*24*60*60 if credentials.remember_me else 7*24*60*60,
        path='/'
    )
    
    user_response = await db.users.find_one({'user_id': user_doc['user_id']}, {'_id': 0, 'password': 0})
    return {'token': token, 'user': user_response}

@api_router.get("/auth/me")
async def get_me(request: Request, authorization: Optional[str] = Header(None)):
    user = await get_current_user(request, authorization)
    return user

@api_router.post("/auth/google-session")
async def google_session(request: Request, response: Response, x_session_id: str = Header(...)):
    # REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    # Call Emergent Auth API to get user data
    auth_response = requests.get(
        'https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data',
        headers={'X-Session-ID': x_session_id}
    )
    
    if auth_response.status_code != 200:
        raise HTTPException(status_code=401, detail="Invalid session ID")
    
    data = auth_response.json()
    
    # Check if user exists
    user_doc = await db.users.find_one({'email': data['email']})
    
    if user_doc:
        user_id = user_doc['user_id']
        # Update user data
        await db.users.update_one(
            {'user_id': user_id},
            {'$set': {'name': data.get('name'), 'picture': data.get('picture')}}
        )
    else:
        # Create new user
        user_id = f"user_{uuid.uuid4().hex[:12]}"
        user_doc = {
            'user_id': user_id,
            'username': data['email'].split('@')[0],
            'email': data['email'],
            'name': data.get('name'),
            'picture': data.get('picture'),
            'phone': '',
            'role': 'EMPLOYEE',
            'fulltime_salary': 0,
            'parttime_salary': 0,
            'created_at': datetime.now(timezone.utc)
        }
        await db.users.insert_one(user_doc)
    
    # Store session
    session_token = data['session_token']
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)
    
    await db.user_sessions.insert_one({
        'user_id': user_id,
        'session_token': session_token,
        'expires_at': expires_at,
        'created_at': datetime.now(timezone.utc)
    })
    
    # Set cookie
    response.set_cookie(
        key='session_token',
        value=session_token,
        httponly=True,
        secure=True,
        samesite='none',
        max_age=7*24*60*60,
        path='/'
    )
    
    user_response = await db.users.find_one({'user_id': user_id}, {'_id': 0, 'password': 0})
    return user_response

@api_router.post("/auth/logout")
async def logout(request: Request, response: Response):
    token = request.cookies.get('session_token')
    if token:
        await db.user_sessions.delete_one({'session_token': token})
    
    response.delete_cookie('session_token', path='/')
    return {'message': 'Logged out'}

# ==================== ADMIN USER ROUTES ====================

@api_router.get("/admin/users", response_model=List[User])
async def get_users(request: Request, authorization: Optional[str] = Header(None), search: Optional[str] = None):
    await require_admin(request, authorization)
    
    query = {}
    if search:
        query['$or'] = [
            {'username': {'$regex': search, '$options': 'i'}},
            {'email': {'$regex': search, '$options': 'i'}},
            {'phone': {'$regex': search, '$options': 'i'}}
        ]
    
    users = await db.users.find(query, {'_id': 0, 'password': 0}).to_list(1000)
    return users

@api_router.post("/admin/users", response_model=User)
async def create_user(request: Request, user_data: UserCreate, authorization: Optional[str] = Header(None)):
    await require_admin(request, authorization)
    
    existing = await db.users.find_one({'$or': [{'username': user_data.username}, {'email': user_data.email}]})
    if existing:
        raise HTTPException(status_code=400, detail="Username or email already exists")
    
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    user_doc = {
        'user_id': user_id,
        'username': user_data.username,
        'email': user_data.email,
        'password': hash_password(user_data.password),
        'phone': user_data.phone,
        'role': user_data.role,
        'fulltime_salary': user_data.fulltime_salary,
        'parttime_salary': user_data.parttime_salary,
        'created_at': datetime.now(timezone.utc)
    }
    
    await db.users.insert_one(user_doc)
    return await db.users.find_one({'user_id': user_id}, {'_id': 0, 'password': 0})

@api_router.get("/admin/users/{user_id}", response_model=User)
async def get_user(request: Request, user_id: str, authorization: Optional[str] = Header(None)):
    await require_admin(request, authorization)
    
    user = await db.users.find_one({'user_id': user_id}, {'_id': 0, 'password': 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@api_router.put("/admin/users/{user_id}", response_model=User)
async def update_user(request: Request, user_id: str, user_data: UserUpdate, authorization: Optional[str] = Header(None)):
    await require_admin(request, authorization)
    
    update_data = {k: v for k, v in user_data.model_dump().items() if v is not None}
    
    if 'password' in update_data:
        update_data['password'] = hash_password(update_data['password'])
    
    if update_data:
        await db.users.update_one({'user_id': user_id}, {'$set': update_data})
    
    return await db.users.find_one({'user_id': user_id}, {'_id': 0, 'password': 0})

@api_router.delete("/admin/users/{user_id}")
async def delete_user(request: Request, user_id: str, authorization: Optional[str] = Header(None)):
    await require_admin(request, authorization)
    
    result = await db.users.delete_one({'user_id': user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {'message': 'User deleted'}

# ==================== ATTENDANCE ROUTES ====================

@api_router.get("/admin/attendance", response_model=List[Attendance])
async def get_all_attendance(request: Request, authorization: Optional[str] = Header(None), user_id: Optional[str] = None, start_date: Optional[str] = None, end_date: Optional[str] = None):
    await require_admin(request, authorization)
    
    query = {}
    if user_id:
        query['user_id'] = user_id
    if start_date and end_date:
        query['date'] = {'$gte': start_date, '$lte': end_date}
    
    attendance = await db.attendance.find(query, {'_id': 0}).sort('date', -1).to_list(1000)
    return attendance

@api_router.post("/admin/attendance", response_model=Attendance)
async def create_attendance(request: Request, attendance_data: AttendanceCreate, authorization: Optional[str] = Header(None)):
    await require_admin(request, authorization)
    
    attendance_id = f"att_{uuid.uuid4().hex[:12]}"
    doc = {
        'attendance_id': attendance_id,
        'user_id': attendance_data.user_id,
        'date': attendance_data.date,
        'attendance_type': attendance_data.attendance_type,
        'created_at': datetime.now(timezone.utc)
    }
    
    await db.attendance.insert_one(doc)
    return await db.attendance.find_one({'attendance_id': attendance_id}, {'_id': 0})

@api_router.get("/employee/attendance", response_model=List[Attendance])
async def get_my_attendance(request: Request, authorization: Optional[str] = Header(None)):
    user = await get_current_user(request, authorization)
    attendance = await db.attendance.find({'user_id': user['user_id']}, {'_id': 0}).sort('date', -1).to_list(1000)
    return attendance

@api_router.get("/admin/attendance/earnings/{user_id}")
async def get_user_earnings(request: Request, user_id: str, authorization: Optional[str] = Header(None), days: int = 7):
    await require_admin(request, authorization)
    
    # Get user salary info
    user = await db.users.find_one({'user_id': user_id}, {'_id': 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get attendance for specified days
    from_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime('%Y-%m-%d')
    attendance_records = await db.attendance.find({
        'user_id': user_id,
        'date': {'$gte': from_date}
    }, {'_id': 0}).to_list(1000)
    
    # Calculate earnings
    total_earnings = 0
    for record in attendance_records:
        if record['attendance_type'] == 'fulltime':
            total_earnings += user['fulltime_salary']
        elif record['attendance_type'] == 'parttime':
            total_earnings += user['parttime_salary']
    
    # Get payments
    payments = await db.payments.find({'user_id': user_id}, {'_id': 0}).to_list(1000)
    total_paid = sum(p['amount'] for p in payments if p['payment_status'] == 'success')
    
    return {
        'user_id': user_id,
        'days': days,
        'total_earnings': total_earnings,
        'total_paid': total_paid,
        'pending': total_earnings - total_paid,
        'attendance_count': len(attendance_records)
    }

# ==================== PAYMENT ROUTES ====================

@api_router.get("/admin/payments", response_model=List[Payment])
async def get_payments(request: Request, authorization: Optional[str] = Header(None), user_id: Optional[str] = None):
    await require_admin(request, authorization)
    
    query = {}
    if user_id:
        query['user_id'] = user_id
    
    payments = await db.payments.find(query, {'_id': 0}).sort('payment_date', -1).to_list(1000)
    return payments

@api_router.post("/admin/payments/create-order")
async def create_payment_order(request: Request, payment_data: PaymentCreate, authorization: Optional[str] = Header(None)):
    await require_admin(request, authorization)
    
    payment_id = f"pay_{uuid.uuid4().hex[:12]}"
    
    # Create Razorpay order (using test mode)
    try:
        order = razorpay_client.order.create({
            'amount': int(payment_data.amount * 100),  # Convert to paise
            'currency': 'INR',
            'payment_capture': 1
        })
        razorpay_order_id = order['id']
    except:
        # Fallback if Razorpay fails (test mode)
        razorpay_order_id = f"order_{uuid.uuid4().hex[:12]}"
    
    doc = {
        'payment_id': payment_id,
        'user_id': payment_data.user_id,
        'amount': payment_data.amount,
        'payment_date': payment_data.payment_date,
        'payment_method': payment_data.payment_method,
        'payment_status': 'pending',
        'razorpay_order_id': razorpay_order_id,
        'created_at': datetime.now(timezone.utc)
    }
    
    await db.payments.insert_one(doc)
    payment_doc = await db.payments.find_one({'payment_id': payment_id}, {'_id': 0})
    
    return {
        **payment_doc,
        'razorpay_key': os.environ.get('RAZORPAY_KEY_ID', 'test_key')
    }

@api_router.post("/admin/payments/verify")
async def verify_payment(request: Request, razorpay_payment_id: str, razorpay_order_id: str, razorpay_signature: str, authorization: Optional[str] = Header(None)):
    await require_admin(request, authorization)
    
    # Update payment status
    await db.payments.update_one(
        {'razorpay_order_id': razorpay_order_id},
        {'$set': {
            'payment_status': 'success',
            'razorpay_payment_id': razorpay_payment_id
        }}
    )
    
    return {'status': 'success'}

@api_router.post("/admin/payments/manual")
async def manual_payment(request: Request, payment_data: PaymentCreate, authorization: Optional[str] = Header(None)):
    await require_admin(request, authorization)
    
    payment_id = f"pay_{uuid.uuid4().hex[:12]}"
    doc = {
        'payment_id': payment_id,
        'user_id': payment_data.user_id,
        'amount': payment_data.amount,
        'payment_date': payment_data.payment_date,
        'payment_method': payment_data.payment_method,
        'payment_status': 'success',
        'created_at': datetime.now(timezone.utc)
    }
    
    await db.payments.insert_one(doc)
    return await db.payments.find_one({'payment_id': payment_id}, {'_id': 0})

# ==================== REPORTS ROUTES ====================

@api_router.get("/admin/reports/summary")
async def get_reports_summary(request: Request, authorization: Optional[str] = Header(None)):
    await require_admin(request, authorization)
    
    # Get all payments
    all_payments = await db.payments.find({}, {'_id': 0}).to_list(10000)
    
    total_paid = sum(p['amount'] for p in all_payments if p['payment_status'] == 'success')
    
    # Calculate total pending by getting all users' earnings
    all_users = await db.users.find({'role': 'EMPLOYEE'}, {'_id': 0}).to_list(1000)
    total_earnings = 0
    
    for user in all_users:
        attendance_records = await db.attendance.find({'user_id': user['user_id']}, {'_id': 0}).to_list(10000)
        for record in attendance_records:
            if record['attendance_type'] == 'fulltime':
                total_earnings += user.get('fulltime_salary', 0)
            elif record['attendance_type'] == 'parttime':
                total_earnings += user.get('parttime_salary', 0)
    
    total_pending = total_earnings - total_paid
    
    return {
        'total_paid': total_paid,
        'total_pending': max(total_pending, 0),
        'total_earnings': total_earnings,
        'total_payments': len(all_payments)
    }

@api_router.get("/admin/reports/export")
async def export_reports(request: Request, authorization: Optional[str] = Header(None), start_date: Optional[str] = None, end_date: Optional[str] = None):
    await require_admin(request, authorization)
    
    query = {}
    if start_date and end_date:
        query['payment_date'] = {'$gte': start_date, '$lte': end_date}
    
    payments = await db.payments.find(query, {'_id': 0}).to_list(10000)
    
    # Create CSV
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=['payment_id', 'user_id', 'amount', 'payment_date', 'payment_method', 'payment_status'])
    writer.writeheader()
    
    for payment in payments:
        writer.writerow({
            'payment_id': payment.get('payment_id', ''),
            'user_id': payment.get('user_id', ''),
            'amount': payment.get('amount', 0),
            'payment_date': payment.get('payment_date', ''),
            'payment_method': payment.get('payment_method', ''),
            'payment_status': payment.get('payment_status', '')
        })
    
    output.seek(0)
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=payments_report_{datetime.now().strftime('%Y%m%d')}.csv"}
    )

@api_router.get("/admin/attendance/export")
async def export_attendance(request: Request, authorization: Optional[str] = Header(None), start_date: Optional[str] = None, end_date: Optional[str] = None, format: str = 'pdf'):
    await require_admin(request, authorization)
    
    query = {}
    if start_date and end_date:
        query['date'] = {'$gte': start_date, '$lte': end_date}
    
    attendance_records = await db.attendance.find(query, {'_id': 0}).sort('date', -1).to_list(10000)
    
    # Get user details and payments
    users = await db.users.find({}, {'_id': 0}).to_list(1000)
    payments = await db.payments.find({}, {'_id': 0}).to_list(10000)
    
    user_map = {u['user_id']: u for u in users}
    
    # Prepare data
    data = []
    for record in attendance_records:
        user = user_map.get(record['user_id'], {})
        username = user.get('username', record['user_id'])
        date = record['date']
        att_type = record['attendance_type']
        
        # Check if it's a work day
        is_work_day = att_type in ['fulltime', 'parttime']
        status = 'PRESENT' if att_type in ['present', 'fulltime', 'parttime'] else 'ABSENT'
        work_type = att_type.upper() if is_work_day else '-'
        
        # Calculate amount
        amount = 0
        if att_type == 'fulltime':
            amount = user.get('fulltime_salary', 0)
        elif att_type == 'parttime':
            amount = user.get('parttime_salary', 0)
        
        # Check if paid
        is_paid = any(p['user_id'] == record['user_id'] and p['payment_date'] == date and p['payment_status'] == 'success' for p in payments)
        paid_status = 'PAID' if is_paid and is_work_day else ('PENDING' if is_work_day else '-')
        
        data.append({
            'username': username,
            'date': date,
            'status': status,
            'type': work_type,
            'amount': f'₹{amount}' if is_work_day else '-',
            'paid': paid_status
        })
    
    if format == 'xlsx':
        # Excel export
        wb = Workbook()
        ws = wb.active
        ws.title = \"Attendance Report\"
        
        # Header
        headers = ['Employee', 'Date', 'Status', 'Type', 'Amount', 'Paid']
        ws.append(headers)
        
        # Style header
        header_fill = PatternFill(start_color=\"0F172A\", end_color=\"0F172A\", fill_type=\"solid\")
        header_font = Font(color=\"FFFFFF\", bold=True)
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center')
        
        # Add data
        for row in data:
            ws.append([row['username'], row['date'], row['status'], row['type'], row['amount'], row['paid']])
        
        # Auto-adjust column width
        for column in ws.columns:
            max_length = 0
            column = [cell for cell in column]
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(cell.value)
                except:
                    pass
            adjusted_width = (max_length + 2)
            ws.column_dimensions[column[0].column_letter].width = adjusted_width
        
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        
        return StreamingResponse(
            io.BytesIO(output.getvalue()),
            media_type=\"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet\",
            headers={\"Content-Disposition\": f\"attachment; filename=attendance_report_{datetime.now().strftime('%Y%m%d')}.xlsx\"}
        )
    
    elif format == 'docx':
        # Word export
        doc = Document()
        doc.add_heading('Attendance Report', 0)
        
        if start_date and end_date:
            doc.add_paragraph(f'Period: {start_date} to {end_date}')
        
        # Add table
        table = doc.add_table(rows=1, cols=6)
        table.style = 'Light Grid Accent 1'
        
        # Header row
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = 'Employee'
        hdr_cells[1].text = 'Date'
        hdr_cells[2].text = 'Status'
        hdr_cells[3].text = 'Type'
        hdr_cells[4].text = 'Amount'
        hdr_cells[5].text = 'Paid'
        
        # Add data rows
        for row_data in data:
            row_cells = table.add_row().cells
            row_cells[0].text = row_data['username']
            row_cells[1].text = row_data['date']
            row_cells[2].text = row_data['status']
            row_cells[3].text = row_data['type']
            row_cells[4].text = row_data['amount']
            row_cells[5].text = row_data['paid']
        
        output = io.BytesIO()
        doc.save(output)
        output.seek(0)
        
        return StreamingResponse(
            io.BytesIO(output.getvalue()),
            media_type=\"application/vnd.openxmlformats-officedocument.wordprocessingml.document\",
            headers={\"Content-Disposition\": f\"attachment; filename=attendance_report_{datetime.now().strftime('%Y%m%d')}.docx\"}
        )
    
    else:  # PDF export
        output = io.BytesIO()
        doc = SimpleDocTemplate(output, pagesize=A4)
        elements = []
        
        # Styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(\n            'CustomTitle',\n            parent=styles['Heading1'],\n            fontSize=24,\n            textColor=colors.HexColor('#0F172A'),\n            spaceAfter=30,\n            alignment=1\n        )
        
        # Title
        title = Paragraph(\"Attendance Report\", title_style)
        elements.append(title)
        
        if start_date and end_date:
            period = Paragraph(f\"Period: {start_date} to {end_date}\", styles['Normal'])
            elements.append(period)
            elements.append(Spacer(1, 0.3*inch))
        
        # Table data
        table_data = [['Employee', 'Date', 'Status', 'Type', 'Amount', 'Paid']]
        for row in data:
            table_data.append([row['username'], row['date'], row['status'], row['type'], row['amount'], row['paid']])
        
        # Create table
        t = Table(table_data, colWidths=[1.5*inch, 1.2*inch, 1*inch, 1*inch, 1*inch, 1*inch])
        t.setStyle(TableStyle([\n            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F172A')),\n            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),\n            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),\n            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),\n            ('FONTSIZE', (0, 0), (-1, 0), 12),\n            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),\n            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),\n            ('GRID', (0, 0), (-1, -1), 1, colors.black),\n            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),\n            ('FONTSIZE', (0, 1), (-1, -1), 10),\n            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])\n        ]))
        
        elements.append(t)
        doc.build(elements)
        output.seek(0)
        
        return StreamingResponse(
            io.BytesIO(output.getvalue()),
            media_type=\"application/pdf\",
            headers={\"Content-Disposition\": f\"attachment; filename=attendance_report_{datetime.now().strftime('%Y%m%d')}.pdf\"}
        )

# ==================== ROOT ROUTE ====================

@api_router.get("/")
async def root():
    return {"message": "Employee Management System API"}

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()